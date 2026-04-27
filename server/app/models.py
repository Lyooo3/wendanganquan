from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


document_status_enum = Enum("draft", "published", "offline", name="document_status")
share_type_enum = Enum("root", "child", name="share_type")
event_type_enum = Enum(
    "view_start",
    "page_change",
    "view_end",
    "share_created",
    "auth_success",
    "auth_failed",
    name="event_type",
)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    openid: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    unionid: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    nickname: Mapped[str] = mapped_column(String(100))
    phone_masked: Mapped[str | None] = mapped_column(String(32), nullable=True)
    department: Mapped[str | None] = mapped_column(String(100), nullable=True)
    avatar: Mapped[str | None] = mapped_column(String(255), nullable=True)
    avatar_color: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    documents: Mapped[list["Document"]] = relationship(back_populates="owner")
    shares: Mapped[list["ShareLink"]] = relationship(back_populates="creator")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    category: Mapped[str] = mapped_column(String(100))
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cover_label: Mapped[str | None] = mapped_column(String(100), nullable=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    owner_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(document_status_enum, default="draft")
    watermark_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    require_wechat_login: Mapped[bool] = mapped_column(Boolean, default=True)
    allow_forward: Mapped[bool] = mapped_column(Boolean, default=True)
    access_start_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    access_end_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    visit_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tags: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    owner: Mapped[User | None] = relationship(back_populates="documents")
    share_links: Mapped[list["ShareLink"]] = relationship(back_populates="document")
    views: Mapped[list["DocumentView"]] = relationship(back_populates="document")
    events: Mapped[list["EventLog"]] = relationship(back_populates="document")


class ShareLink(Base):
    __tablename__ = "share_links"
    __table_args__ = (UniqueConstraint("token", name="uq_share_links_token"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), index=True)
    creator_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    token: Mapped[str] = mapped_column(String(128), index=True)
    share_type: Mapped[str] = mapped_column(share_type_enum, default="root")
    parent_share_id: Mapped[int | None] = mapped_column(ForeignKey("share_links.id"), nullable=True)
    root_share_id: Mapped[int | None] = mapped_column(ForeignKey("share_links.id"), nullable=True)
    expiry_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    visit_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    visit_count: Mapped[int] = mapped_column(Integer, default=0)
    conversion_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    document: Mapped[Document] = relationship(back_populates="share_links", foreign_keys=[document_id])
    creator: Mapped[User | None] = relationship(back_populates="shares", foreign_keys=[creator_user_id])
    parent_share: Mapped["ShareLink | None"] = relationship(
        remote_side=[id], foreign_keys=[parent_share_id]
    )
    views: Mapped[list["DocumentView"]] = relationship(back_populates="share")
    events: Mapped[list["EventLog"]] = relationship(back_populates="share")


class DocumentView(Base):
    __tablename__ = "document_views"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), index=True)
    share_id: Mapped[int | None] = mapped_column(ForeignKey("share_links.id"), nullable=True)
    viewer_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    opened_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    last_page: Mapped[int] = mapped_column(Integer, default=1)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)

    document: Mapped[Document] = relationship(back_populates="views")
    share: Mapped[ShareLink | None] = relationship(back_populates="views")


class EventLog(Base):
    __tablename__ = "event_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"), nullable=True)
    share_id: Mapped[int | None] = mapped_column(ForeignKey("share_links.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(event_type_enum)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    document: Mapped[Document | None] = relationship(back_populates="events")
    share: Mapped[ShareLink | None] = relationship(back_populates="events")
