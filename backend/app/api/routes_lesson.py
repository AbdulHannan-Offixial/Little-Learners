# NOTE: no "from __future__ import annotations" in this file on purpose: FastAPI reads the
# type hints of the route function at runtime.
import logging
import uuid

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.pipeline.runner import run_pipeline
from app.pipeline.stages import EmptyRequest
from app.schemas.api import LessonRequest, Refusal

router = APIRouter()
logger = logging.getLogger("lessons.api")


# Plain `def` (not `async def`): the work is blocking, so FastAPI runs it in a worker thread
# and the server stays responsive.
@router.post("/api/lesson")
def create_lesson(req: LessonRequest, request: Request) -> JSONResponse:
    request_id = uuid.uuid4().hex[:8]
    try:
        result = run_pipeline(req, request.app.state.deps, request_id)
    except EmptyRequest as error:
        return JSONResponse({"error": str(error)}, status_code=422)

    if isinstance(result, Refusal):
        # Refusals are HTTP 200: the frontend shows a friendly screen for them.
        return JSONResponse(result.model_dump(), status_code=200)
    # exclude_none: the frontend types treat missing fields as "absent", not null.
    return JSONResponse(result.model_dump(mode="json", exclude_none=True))
