"""Small helpers for language detection and module naming."""
import os

# Extensions we index. Python is parsed fully; JS/TS are detected only.
LANGUAGE_BY_EXT = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".md": "Markdown",
    ".json": "JSON",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".toml": "TOML",
    ".cfg": "Config",
    ".txt": "Text",
}

IGNORED_DIR_PARTS = {
    ".git",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build",
    ".next",
    ".mypy_cache",
    ".pytest_cache",
}

MAX_FILE_SIZE = 200_000  # ~200 KB, skip anything larger


def detect_language(path: str) -> str | None:
    _, ext = os.path.splitext(path)
    return LANGUAGE_BY_EXT.get(ext.lower())


def module_name(path: str) -> str:
    """Return a module-style name for a file path.

    src/auth/service.py -> src.auth.service
    """
    base, _ = os.path.splitext(path.replace("\\", "/"))
    parts = [p for p in base.split("/") if p and p != "."]
    return ".".join(parts) if parts else base


def should_ignore(path: str) -> bool:
    parts = set(path.replace("\\", "/").split("/"))
    return bool(parts & IGNORED_DIR_PARTS)
