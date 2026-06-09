from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import FileResponse

from arc_bridge_agent.api.dependencies import get_agent_service
from arc_bridge_agent.api.routes._errors import handle_service_call
from arc_bridge_agent.api.schemas import DocumentCreateRequest
from arc_bridge_agent.services.agent_service import AgentService


router = APIRouter()


@router.post("/cases/{case_id}/documents", status_code=status.HTTP_201_CREATED)
def add_document(
    case_id: str,
    request: DocumentCreateRequest,
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(
        lambda: service.add_document(case_id=case_id, document=request.document)
    )


@router.post("/cases/{case_id}/document-files", status_code=status.HTTP_201_CREATED)
async def upload_document_file(
    case_id: str,
    document_type: str = Form(...),
    file: UploadFile = File(...),
    service: AgentService = Depends(get_agent_service),
):
    content = await file.read()
    return handle_service_call(
        lambda: service.upload_document_file(
            case_id=case_id,
            filename=file.filename or "",
            content=content,
            document_type=document_type,
        )
    )


@router.post("/cases/{case_id}/document-files/batch", status_code=status.HTTP_201_CREATED)
async def upload_document_files(
    case_id: str,
    document_types: list[str] = Form(...),
    files: list[UploadFile] = File(...),
    service: AgentService = Depends(get_agent_service),
):
    if len(files) != len(document_types):
        return handle_service_call(lambda: _raise_value_error("document_type_count_mismatch"))
    upload_inputs = []
    for upload_file, document_type in zip(files, document_types, strict=True):
        upload_inputs.append(
            {
                "filename": upload_file.filename or "",
                "content": await upload_file.read(),
                "document_type": document_type,
            }
        )
    return handle_service_call(
        lambda: service.upload_document_files(case_id=case_id, files=upload_inputs)
    )


@router.get("/cases/{case_id}/documents")
def list_documents(
    case_id: str,
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(lambda: service.list_documents(case_id=case_id))


@router.get("/cases/{case_id}/documents/{document_id}/download")
def download_document(
    case_id: str,
    document_id: str,
    service: AgentService = Depends(get_agent_service),
):
    return handle_service_call(
        lambda: _download_document_response(
            case_id=case_id,
            document_id=document_id,
            service=service,
        )
    )


def _raise_value_error(message: str):
    raise ValueError(message)


def _download_document_response(
    *,
    case_id: str,
    document_id: str,
    service: AgentService,
) -> FileResponse:
    download = service.download_document(case_id=case_id, document_id=document_id)
    return FileResponse(
        download.path,
        media_type=_media_type_for(download.path),
        filename=download.filename,
    )


def _media_type_for(path: Path) -> str:
    match path.suffix.lower():
        case ".pdf":
            return "application/pdf"
        case ".png":
            return "image/png"
        case ".jpg" | ".jpeg":
            return "image/jpeg"
        case _:
            return "application/octet-stream"
