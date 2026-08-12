"""AI Q&A endpoint — repository-aware chat.

The endpoint:
1. Verifies the user has access to the repository.
2. Searches the knowledge base (DB) for files relevant to the question.
3. Builds a context string from file paths, summaries, functions, classes.
4. Sends context + question to the configured LLM (Ollama / OpenAI-compatible).
5. Returns the answer and which files were used as context.
"""
import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Repository, User
from app.schemas.ai import ChatRequest, ChatResponse, ContextFile
from app.services.auth import get_current_user
from app.services.membership import require_permission
from app.core.roles import Permission
from app.services import repository as repo_svc
from app.models.ai_analysis import FileSummary

router = APIRouter(prefix="/ai", tags=["AI"])


# ---------------------------------------------------------------------------
# Context builder
# ---------------------------------------------------------------------------

def _build_context(db: Session, repository_id: int, question: str) -> tuple[str, list[ContextFile]]:
    """Search the knowledge base and build a LLM-ready context block.

    Returns (context_text, list_of_context_files).
    """
    # Keyword search across paths, modules, function names.
    relevant_files = repo_svc.search_knowledge(db, repository_id, question, limit=8)

    if not relevant_files:
        return "No indexed files found for this repository.", []

    context_parts: list[str] = ["=== Repository Knowledge Base ===\n"]
    context_file_refs: list[ContextFile] = []

    for f in relevant_files:
        # Fetch pre-generated summary if available.
        summary_row = db.query(FileSummary).filter_by(file_id=f.id).first()
        summary_text = summary_row.summary if summary_row else None

        # Collect function/class names for this file.
        funcs = repo_svc.get_repo_functions(db, repository_id, file_id=f.id)
        classes = repo_svc.get_repo_classes(db, repository_id, file_id=f.id)

        block_lines = [f"--- File: {f.path} ({f.language or 'unknown'}) ---"]
        if summary_text:
            block_lines.append(f"Summary: {summary_text}")
        if classes:
            block_lines.append(f"Classes: {', '.join(c.name for c in classes)}")
        if funcs:
            block_lines.append(f"Functions: {', '.join(fn.name for fn in funcs[:20])}")

        context_parts.append("\n".join(block_lines))
        context_file_refs.append(
            ContextFile(
                path=f.path,
                language=f.language,
                relevance_reason=f"Matched '{question[:30]}' in path/module/function names",
            )
        )

    # Repo-level summary as closing context.
    repo_summary = repo_svc.get_repo_summary(db, repository_id)
    if repo_summary:
        context_parts.append(f"\n=== Repository Summary ===\n{repo_summary.summary}")

    context_text = "\n\n".join(context_parts)
    return context_text, context_file_refs


# ---------------------------------------------------------------------------
# LLM call
# ---------------------------------------------------------------------------

async def _call_llm(context: str, question: str) -> tuple[str, str]:
    """Call the configured LLM and return (answer_text, provider_name).

    Falls back to a deterministic heuristic answer if no LLM is reachable.
    """
    settings = get_settings()

    # Try OpenAI-compatible API first (if key is configured).
    if settings.ai_api_key:
        prompt = (
            "You are an expert software engineer helping a developer understand a codebase.\n"
            "Use the repository knowledge base below to answer the question accurately.\n"
            "Be specific: mention file names and function names when relevant.\n\n"
            f"{context}\n\n"
            f"Developer question: {question}"
        )
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(
                    f"{settings.ai_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {settings.ai_api_key}"},
                    json={
                        "model": settings.ai_model,
                        "messages": [
                            {"role": "system", "content": "You summarize and explain code repositories concisely."},
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.3,
                        "max_tokens": 512,
                    },
                )
            resp.raise_for_status()
            answer = resp.json()["choices"][0]["message"]["content"].strip()
            return answer, "openai"
        except Exception:
            pass  # Fall through to Ollama.

    # Try local Ollama (qwen2.5-coder or whatever model is running).
    ollama_url = "http://127.0.0.1:11434/api/chat"
    prompt = (
        "You are an expert software engineer. Use the following repository context "
        "to answer the developer's question. Be specific and mention file/function names.\n\n"
        f"{context}\n\nQuestion: {question}"
    )
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                ollama_url,
                json={
                    "model": "qwen2.5-coder:7b",
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                },
            )
        resp.raise_for_status()
        answer = resp.json()["message"]["content"].strip()
        return answer, "ollama"
    except Exception:
        pass

    # Final fallback: heuristic answer from context.
    lines = context.split("\n")
    file_lines = [l for l in lines if l.startswith("--- File:")]
    if file_lines:
        file_list = "\n".join(f"  • {l.replace('--- File: ', '').replace(' ---', '')}" for l in file_lines[:5])
        return (
            f"Based on the indexed knowledge base, the most relevant files for your question are:\n\n"
            f"{file_list}\n\n"
            f"(No AI model is configured or reachable. Set AI_API_KEY in .env to enable full AI answers.)"
        ), "heuristic"

    return "No relevant code was found in the knowledge base for this question.", "heuristic"


# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------

@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Repository-aware AI Q&A.

    Searches the analyzed knowledge base for context relevant to the
    developer's question, then asks the configured LLM to answer using
    that context. Returns the answer and which files were used.

    Requires VIEW_REPOS permission on the target repository.
    """
    # Verify access.
    repo = db.get(Repository, request.repository_id)
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    require_permission(db, repo.organization_id, user.id, Permission.VIEW_REPOS)

    # Build context from DB.
    context, context_files = _build_context(db, request.repository_id, request.message)

    # Call LLM.
    answer, provider = await _call_llm(context, request.message)

    return ChatResponse(
        answer=answer,
        context_files=context_files,
        provider=provider,
    )

