from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..crud import (
    create_child_share,
    create_root_share,
    get_or_create_mock_user,
    get_share_by_token,
    list_share_visits,
    list_shares_by_document,
)
from ..db import get_db
from ..schemas import ShareCreateSchema, ShareLinkSchema, ShareVisitRecordSchema

router = APIRouter(prefix="/api/shares", tags=["Shares"])


@router.get("", response_model=list[ShareLinkSchema])
def get_document_shares(document_id: int, db: Session = Depends(get_db)) -> list[ShareLinkSchema]:
    data = list_shares_by_document(db, document_id)
    return [ShareLinkSchema.model_validate(item) for item in data]


@router.post("/root/{document_id}", response_model=ShareLinkSchema)
def create_root_share_api(
    document_id: int, payload: ShareCreateSchema, db: Session = Depends(get_db)
) -> ShareLinkSchema:
    user = get_or_create_mock_user(db, "李四")
    share = create_root_share(db, document_id, user, payload.expiry_label, payload.visit_limit_label)
    return ShareLinkSchema.model_validate(share)


@router.post("/child/{document_id}/{parent_share_id}", response_model=ShareLinkSchema)
def create_child_share_api(
    document_id: int, parent_share_id: int, db: Session = Depends(get_db)
) -> ShareLinkSchema:
    user = get_or_create_mock_user(db, "张三")
    share = create_child_share(db, document_id, parent_share_id, user)
    return ShareLinkSchema.model_validate(share)


@router.get("/token/{token}", response_model=ShareLinkSchema)
def get_share_by_token_api(token: str, db: Session = Depends(get_db)) -> ShareLinkSchema:
    data = get_share_by_token(db, token)
    if not data:
        raise HTTPException(status_code=404, detail="分享链接不存在")
    return ShareLinkSchema.model_validate(data)


@router.get("/{share_id}/visits", response_model=list[ShareVisitRecordSchema])
def get_share_visits(share_id: int, db: Session = Depends(get_db)) -> list[ShareVisitRecordSchema]:
    data = list_share_visits(db, share_id)
    return [ShareVisitRecordSchema.model_validate(item) for item in data]
