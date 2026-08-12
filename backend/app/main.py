from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, organizations, repositories, ai
from app.core.config import get_settings

import app.models  # noqa: F401 — ensure all models are registered with SQLAlchemy


settings = get_settings()

app = FastAPI(
    title="CodeMesh AI API",
    version="0.2.0",
    description="AI-powered developer onboarding platform — connects to GitHub, analyzes code, visualizes dependencies and answers questions about your codebase.",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# API Routers
app.include_router(auth.router, prefix="/api")
app.include_router(organizations.router, prefix="/api")
app.include_router(repositories.router, prefix="/api")
app.include_router(ai.router, prefix="/api")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

