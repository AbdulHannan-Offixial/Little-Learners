from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/health")
def health(request: Request) -> dict:
    deps = request.app.state.deps
    s = deps.settings
    knn = getattr(deps.safety, "_secondary", None)
    knn_ready = bool(getattr(knn, "ready", False)) if knn is not None else False
    return {
        "status": "ok",
        "llm_mode": s.llm_mode,
        "safety_mode": s.safety_mode,
        "retriever_mode": s.retriever_mode,
        "retriever_ready": bool(getattr(deps.retriever, "ready", False)),
        "safety_knn_ready": knn_ready,
    }
