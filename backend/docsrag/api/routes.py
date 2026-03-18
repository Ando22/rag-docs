from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from docsrag.api.schemas import AskRequest, IngestRequest, ResetResponse
from docsrag.core.models import AppStatus, AskResponse, IngestResult
from docsrag.core.docs_service import DocsService
from docsrag.dependencies import get_docs_service, get_ingest_service, get_status_service
from docsrag.services.ingest import IngestService, IngestionError
from docsrag.services.status import StatusService

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/status", response_model=AppStatus)
def status(service: StatusService = Depends(get_status_service)) -> AppStatus:
    return service.get_status()


@router.post("/ingest", response_model=IngestResult)
def ingest(payload: IngestRequest, service: IngestService = Depends(get_ingest_service)) -> IngestResult:
    try:
        return service.ingest(str(payload.url))
    except IngestionError as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "message": exc.message,
                "logs": [entry.model_dump(mode="json") for entry in exc.logs],
            },
        ) from exc


@router.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest, service: DocsService = Depends(get_docs_service)) -> AskResponse:
    return service.ask_docs(
        docset=payload.docset,
        question=payload.question,
        mode=payload.mode,
        language=payload.language,
        top_k=payload.top_k,
        strict_mode=payload.strict_mode,
        debug=payload.debug,
    )


@router.post("/ask/stream")
def ask_stream(payload: AskRequest, service: DocsService = Depends(get_docs_service)) -> StreamingResponse:
    def event_stream():
        for event in service.stream_ask_docs(
            docset=payload.docset,
            question=payload.question,
            mode=payload.mode,
            language=payload.language,
            top_k=payload.top_k,
            strict_mode=payload.strict_mode,
            debug=payload.debug,
        ):
            yield json.dumps(event) + "\n"

    return StreamingResponse(event_stream(), media_type="application/x-ndjson")


@router.post("/reset", response_model=ResetResponse)
def reset(service: StatusService = Depends(get_status_service)) -> ResetResponse:
    service.reset()
    return ResetResponse()
