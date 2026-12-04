"""
Turns failures into friendly JSON errors. These messages can be shown to a child,
so they never contain technical details (those go to the log).
"""
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.llm.base import LLMError
from app.pipeline.retry import GenerationFailed
from app.verification.schema_check import LessonInvalid

logger = logging.getLogger("lessons.api")


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(GenerationFailed)
    @app.exception_handler(LLMError)
    @app.exception_handler(LessonInvalid)
    async def lesson_failed(request: Request, error: Exception) -> JSONResponse:
        # Never log request body / topic — only the exception type and a short reason.
        logger.error("lesson could not be made: %s", type(error).__name__)
        return JSONResponse({"error": "The lesson could not be made. Please try again."}, status_code=502)

    @app.exception_handler(Exception)
    async def unexpected(request: Request, error: Exception) -> JSONResponse:
        # Do not interpolate the exception or request into the message (may hold topic text).
        logger.exception("unexpected error: %s", type(error).__name__)
        return JSONResponse({"error": "Something went wrong."}, status_code=500)
