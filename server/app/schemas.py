from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UserSummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nickname: str
    phone_masked: str | None = None
    department: str | None = None
    avatar_color: str | None = None


class DocumentBaseSchema(BaseModel):
    title: str
    category: str
    summary: str | None = None
    cover_label: str | None = None
    owner_name: str | None = None
    watermark_enabled: bool = True
    require_wechat_login: bool = True
    allow_forward: bool = True
    access_start_at: datetime | None = None
    access_end_at: datetime | None = None
    visit_limit: int | None = None
    tags: list[str] = Field(default_factory=list)


class DocumentCreateSchema(DocumentBaseSchema):
    status: str = "draft"
    file_key: str | None = None


class DocumentUpdateSchema(BaseModel):
    title: str | None = None
    category: str | None = None
    summary: str | None = None
    cover_label: str | None = None
    owner_name: str | None = None
    status: str | None = None
    file_key: str | None = None
    watermark_enabled: bool | None = None
    require_wechat_login: bool | None = None
    allow_forward: bool | None = None
    access_start_at: datetime | None = None
    access_end_at: datetime | None = None
    visit_limit: int | None = None
    tags: list[str] | None = None


class DocumentSummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    status: str
    created_at: datetime
    visits: int
    shares: int
    progress_rate: int
    watermark_enabled: bool


class DocumentDetailSchema(DocumentSummarySchema):
    summary: str | None = None
    cover_label: str | None = None
    owner_name: str | None = None
    require_wechat_login: bool
    allow_forward: bool
    access_start_at: datetime | None = None
    access_end_at: datetime | None = None
    visit_limit: int | None = None
    tags: list[str] = Field(default_factory=list)


class ShareCreateSchema(BaseModel):
    expiry_label: str
    visit_limit_label: str


class ShareLinkSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    creator_user_id: int | None
    creator_name: str
    token: str
    share_type: str
    parent_share_id: int | None
    root_share_id: int | None
    created_at: datetime
    expiry_label: str
    visit_limit_label: str
    visit_count: int
    conversion_count: int
    viewer_url: str


class ShareVisitRecordSchema(BaseModel):
    id: int
    share_id: int | None
    viewer_user_id: int | None
    viewer_name: str
    source_name: str
    opened_at: datetime
    duration_minutes: int
    last_page: int


class AuthLoginSchema(BaseModel):
    token: str


class AuthResponseSchema(BaseModel):
    user: UserSummarySchema
    session_token: str


class MetricCardSchema(BaseModel):
    id: str
    label: str
    value: str
    trend: str


class TrendPointSchema(BaseModel):
    label: str
    visits: int
    shares: int
    conversions: int


class PropagationNodeSchema(BaseModel):
    id: int | str
    user_id: int | str | None = None
    name: str
    label: str
    shares: int
    visits: int
    conversion_rate: float
    opened_at: datetime | str
    children: list["PropagationNodeSchema"] = Field(default_factory=list)


class TopUserSchema(BaseModel):
    name: str
    department: str | None = None
    shares: int
    visits: int
    score: str


class TopDocumentSchema(BaseModel):
    id: int
    title: str
    visits: int
    shares: int
    depth: str


class AnalyticsFiltersSchema(BaseModel):
    date_range: str = "7天"
    document_id: int | None = None


class EventLogCreateSchema(BaseModel):
    user_id: int | None = None
    document_id: int | None = None
    share_id: int | None = None
    event_type: str
    metadata_json: dict[str, Any] | None = None


PropagationNodeSchema.model_rebuild()
