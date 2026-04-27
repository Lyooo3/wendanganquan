from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import get_settings
from ..crud import create_document, get_document_detail, list_documents, update_document
from ..db import get_db
from ..schemas import (
    DocumentCreateSchema,
    DocumentDetailSchema,
    DocumentSummarySchema,
    DocumentUpdateSchema,
)

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.get("", response_model=list[DocumentSummarySchema])
def get_documents(db: Session = Depends(get_db)) -> list[DocumentSummarySchema]:
    data = list_documents(db)
    return [DocumentSummarySchema.model_validate(item) for item in data]


@router.get("/{document_id}", response_model=DocumentDetailSchema)
def get_document(document_id: int, db: Session = Depends(get_db)) -> DocumentDetailSchema:
    data = get_document_detail(db, document_id)
    if not data:
        raise HTTPException(status_code=404, detail="文档不存在")
    return DocumentDetailSchema.model_validate(data)


@router.post("", response_model=DocumentDetailSchema)
def create_document_api(payload: DocumentCreateSchema, db: Session = Depends(get_db)) -> DocumentDetailSchema:
    data = create_document(db, payload)
    return DocumentDetailSchema.model_validate(data)


@router.post("/upload", response_model=DocumentDetailSchema)
async def upload_document_api(
    file: UploadFile = File(...),
    cover_image: UploadFile | None = File(default=None),
    title: str = Form(default=""),
    category: str = Form(default="未分类"),
    summary: str = Form(default=""),
    cover_label: str = Form(default=""),
    owner_name: str = Form(default=""),
    watermark_enabled: bool = Form(default=True),
    require_wechat_login: bool = Form(default=True),
    allow_forward: bool = Form(default=True),
    db: Session = Depends(get_db),
) -> DocumentDetailSchema:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix != ".pdf":
        raise HTTPException(status_code=400, detail="当前只支持上传 PDF 文件")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="上传文件不能为空")

    settings = get_settings()
    settings.storage_directory.mkdir(parents=True, exist_ok=True)
    file_name = f"{uuid4().hex}.pdf"
    file_path = settings.storage_directory / file_name
    file_path.write_bytes(content)
    resolved_cover_label = cover_label.strip()

    if cover_image and cover_image.filename:
        cover_suffix = Path(cover_image.filename).suffix.lower()
        if cover_suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise HTTPException(status_code=400, detail="封面图仅支持 PNG、JPG、JPEG、WEBP")
        cover_bytes = await cover_image.read()
        if not cover_bytes:
            raise HTTPException(status_code=400, detail="封面图不能为空")
        cover_directory = settings.storage_directory.parent / "covers"
        cover_directory.mkdir(parents=True, exist_ok=True)
        cover_file_name = f"{uuid4().hex}{cover_suffix}"
        cover_file_path = cover_directory / cover_file_name
        cover_file_path.write_bytes(cover_bytes)
        resolved_cover_label = str(Path("storage/covers") / cover_file_name).replace("\\", "/")

    payload = DocumentCreateSchema(
        title=title.strip() or Path(file.filename or "未命名文档.pdf").stem,
        category=category,
        summary=summary,
        cover_label=resolved_cover_label,
        owner_name=owner_name,
        watermark_enabled=watermark_enabled,
        require_wechat_login=require_wechat_login,
        allow_forward=allow_forward,
        tags=[category, "PDF上传"],
        status="draft",
        file_key=str(Path(settings.storage_dir) / file_name).replace("\\", "/"),
    )
    data = create_document(db, payload)
    return DocumentDetailSchema.model_validate(data)


@router.put("/{document_id}", response_model=DocumentDetailSchema)
def update_document_api(
    document_id: int, payload: DocumentUpdateSchema, db: Session = Depends(get_db)
) -> DocumentDetailSchema:
    data = update_document(db, document_id, payload)
    if not data:
        raise HTTPException(status_code=404, detail="文档不存在")
    return DocumentDetailSchema.model_validate(data)
