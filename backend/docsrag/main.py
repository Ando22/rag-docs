from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from docsrag.api.routes import router
from docsrag.config.settings import get_settings
from docsrag.dependencies import get_db_engine


def create_app() -> FastAPI:
    settings = get_settings()
    cors_origins = [item.strip() for item in settings.api_cors_origins.split(",") if item.strip()]
    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)

    @app.on_event("startup")
    def startup() -> None:
        get_db_engine()

    return app


app = create_app()
