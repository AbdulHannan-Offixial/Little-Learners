"""
Start the server (from the backend/ folder):   uvicorn app.main:app --reload --port 8000
Interactive API page:                          http://localhost:8000/docs
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_health, routes_lesson
from app.api.errors import register_error_handlers
from app.config import Settings, get_settings
from app.dependencies import build_deps
from app.logging_setup import setup_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging(settings.log_level, settings.log_file)
    logger = logging.getLogger("lessons.main")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Built ONCE at startup and shared by every request.
        deps = build_deps(settings)
        app.state.deps = deps
        if settings.retriever_mode == "real":
            warm_up = getattr(deps.retriever, "warm_up", None)
            if warm_up:
                warm_up()  # load the embedding model now so the first child does not wait
        # Warm k-NN examples after the retriever so embed_documents can use the model.
        try:
            knn = getattr(deps.safety, "_secondary", None)
            knn_warm = getattr(knn, "warm_up", None) if knn is not None else None
            if callable(knn_warm):
                knn_warm()
        except Exception as error:  # noqa: BLE001 — never block server start
            logger.warning("knn safety warm_up failed: %s", error)
        logger.info(
            "ready: llm=%s safety=%s retriever=%s",
            settings.llm_mode, settings.safety_mode, settings.retriever_mode,
        )
        yield

    app = FastAPI(title="Little Learners API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.frontend_origin_list,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    app.include_router(routes_health.router)
    app.include_router(routes_lesson.router)
    register_error_handlers(app)
    return app


app = create_app()
