from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import cards, images, uploads
from .dependencies import settings
from .request_logging import log_requests


def create_app() -> FastAPI:
    application = FastAPI(title="Chinese Photo Tutor API", version="0.1.0")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.middleware("http")(log_requests)
    application.include_router(images.router)
    application.include_router(uploads.router)
    application.include_router(cards.router)

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return application


app = create_app()
