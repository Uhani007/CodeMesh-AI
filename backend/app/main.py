from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, organizations, repositories, ai
from app.core.config import get_settings
from app.core.database import Base, engine

import app.models  # noqa: F401


settings = get_settings()

app = FastAPI(
    title="CodeMesh P0 API",
    version="0.1.0",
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


@app.on_event("startup")
def create_tables() -> None:
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
