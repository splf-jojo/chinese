from __future__ import annotations

from fastapi import APIRouter

from ..models import SavedImageResponse
from ..services.upload_save import save_upload


router = APIRouter(prefix="/api/uploads", tags=["uploads"])


@router.post("/{upload_id}/save", response_model=SavedImageResponse)
async def save_pending_upload(upload_id: str) -> SavedImageResponse:
    return await save_upload(upload_id)
