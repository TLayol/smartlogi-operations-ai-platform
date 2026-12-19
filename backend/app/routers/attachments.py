from __future__ import annotations

import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import MAX_UPLOAD_BYTES, UPLOAD_DIR
from app.database import get_db
from app.models import Attachment, User
from app.security import get_current_user, require_roles
from app.services.audit import log_audit
from app.services.common import next_code

router = APIRouter(prefix="/api/v1/attachments", tags=["Attachments (NFR-07)"])


def _detect_magic_mime(content: bytes) -> Optional[str]:
    if content.startswith(b"%PDF-"):
        return "application/pdf"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


@router.post("/upload", status_code=201)
async def upload_attachment(
    file: UploadFile = File(...),
    entity_type: Optional[str] = Form(default=None),
    entity_id: Optional[int] = Form(default=None),
    user: User = Depends(require_roles("SAL", "DSP", "WHS", "FIN", "MGR", "ADM")),
    db: Session = Depends(get_db),
):
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error_code": "EMPTY_FILE", "message": "Tệp tải lên bị rỗng."},
        )
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={"error_code": "FILE_TOO_LARGE", "message": "Kích thước tệp vượt quá giới hạn tối đa 5 MB (NFR-07)."},
        )

    detected_mime = _detect_magic_mime(content)
    if not detected_mime:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail={"error_code": "INVALID_FILE_TYPE", "message": "Chỉ chấp nhận tệp PDF, JPG hoặc PNG hợp lệ (NFR-07)."},
        )

    ext = {"application/pdf": ".pdf", "image/jpeg": ".jpg", "image/png": ".png"}[detected_mime]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest: Path = UPLOAD_DIR / stored_name
    dest.write_bytes(content)

    att = Attachment(
        code=next_code(db, "ATT"),
        original_filename=Path(file.filename or f"evidence{ext}").name[:200],
        stored_filename=stored_name,
        mime_type=detected_mime,
        size_bytes=len(content),
        entity_type=entity_type,
        entity_id=entity_id,
        uploaded_by_id=user.id,
    )
    db.add(att)
    db.flush()
    log_audit(
        db,
        actor=user,
        entity_type="Attachment",
        entity_id=att.code,
        action="UPLOAD",
        after={"mime_type": detected_mime, "size_bytes": len(content), "entity_type": entity_type, "entity_id": entity_id},
    )
    db.commit()
    return {
        "id": att.id,
        "code": att.code,
        "original_filename": att.original_filename,
        "mime_type": att.mime_type,
        "size_bytes": att.size_bytes,
    }


@router.get("/{attachment_id}/download")
def download_attachment(
    attachment_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    att = db.get(Attachment, attachment_id)
    if not att:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy tệp đính kèm."})

    # Enforce role-based access for business files (NFR-07)
    allowed_map = {
        "QUOTE": {"SAL", "MGR"},
        "TRANSPORT": {"DSP", "SAL", "MGR"},
        "RENTAL": {"DSP", "SAL", "MGR"},
        "WAREHOUSE": {"WHS", "SAL", "MGR"},
        "PAYMENT": {"FIN", "SAL", "MGR"},
        "SURCHARGE": {"SAL", "DSP", "WHS", "FIN", "MGR"},
    }
    if att.entity_type and att.entity_type.upper() in allowed_map:
        if not set(user.roles).intersection(allowed_map[att.entity_type.upper()]):
            raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": "Bạn không có quyền tải tệp nghiệp vụ này."})
    else:
        # Fail-closed when entity_type is missing or unrecognized (NEG-21)
        if att.uploaded_by_id != user.id and "MGR" not in set(user.roles):
            raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": "Bạn không có quyền tải tệp đính kèm này."})

    upload_root = UPLOAD_DIR.resolve()
    file_path = (upload_root / att.stored_filename).resolve()
    if not file_path.is_relative_to(upload_root):
        raise HTTPException(status_code=403, detail={"error_code": "INVALID_PATH", "message": "Đường dẫn tệp không hợp lệ."})
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail={"error_code": "FILE_MISSING", "message": "Tệp không tồn tại trên hệ thống lưu trữ."})

    return FileResponse(path=str(file_path), media_type=att.mime_type, filename=att.original_filename)
