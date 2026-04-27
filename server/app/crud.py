from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from . import models
from .schemas import DocumentCreateSchema, DocumentUpdateSchema
from .utils import (
    build_viewer_url,
    generate_share_token,
    humanize_expiry,
    humanize_visit_limit,
    parse_expiry_label,
    parse_visit_limit_label,
    safe_progress_rate,
)


def get_or_create_mock_user(db: Session, nickname: str = "李四") -> models.User:
    stmt = select(models.User).where(models.User.nickname == nickname)
    user = db.scalar(stmt)
    if user:
        return user

    user = models.User(
        openid=f"mock-openid-{nickname}",
        unionid=f"mock-unionid-{nickname}",
        nickname=nickname,
        phone_masked="138****5678",
        department="渠道管理组",
        avatar_color="#4f86c6",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _document_stats(db: Session) -> tuple[dict[int, tuple[int, int]], dict[int, int]]:
    visit_rows = db.execute(
        select(
            models.DocumentView.document_id,
            func.count(models.DocumentView.id),
            func.sum(case((models.DocumentView.completed.is_(True), 1), else_=0)),
        ).group_by(models.DocumentView.document_id)
    ).all()
    visit_stats = {
        int(document_id): (int(visits or 0), int(completed or 0))
        for document_id, visits, completed in visit_rows
    }

    share_rows = db.execute(
        select(models.ShareLink.document_id, func.count(models.ShareLink.id)).group_by(
            models.ShareLink.document_id
        )
    ).all()
    share_stats = {int(document_id): int(total or 0) for document_id, total in share_rows}
    return visit_stats, share_stats


def list_documents(db: Session) -> list[dict]:
    visit_stats, share_stats = _document_stats(db)
    documents = db.scalars(select(models.Document).order_by(models.Document.created_at.desc())).all()
    result: list[dict] = []
    for item in documents:
        visits, completed = visit_stats.get(int(item.id), (0, 0))
        result.append(
            {
                "id": item.id,
                "title": item.title,
                "category": item.category,
                "status": item.status,
                "created_at": item.created_at,
                "visits": visits,
                "shares": share_stats.get(int(item.id), 0),
                "progress_rate": safe_progress_rate(completed, visits),
                "watermark_enabled": item.watermark_enabled,
            }
        )
    return result


def get_document_detail(db: Session, document_id: int) -> dict | None:
    item = db.get(models.Document, document_id)
    if not item:
        return None
    all_docs = {doc["id"]: doc for doc in list_documents(db)}
    summary = all_docs.get(document_id, {})
    return {
        **summary,
        "summary": item.summary,
        "cover_label": item.cover_label,
        "owner_name": item.owner_name,
        "require_wechat_login": item.require_wechat_login,
        "allow_forward": item.allow_forward,
        "access_start_at": item.access_start_at,
        "access_end_at": item.access_end_at,
        "visit_limit": item.visit_limit,
        "tags": item.tags or [],
    }


def create_document(db: Session, payload: DocumentCreateSchema) -> dict:
    document = models.Document(
        title=payload.title,
        category=payload.category,
        summary=payload.summary,
        cover_label=payload.cover_label,
        owner_name=payload.owner_name,
        file_key=payload.file_key,
        status=payload.status,
        watermark_enabled=payload.watermark_enabled,
        require_wechat_login=payload.require_wechat_login,
        allow_forward=payload.allow_forward,
        access_start_at=payload.access_start_at,
        access_end_at=payload.access_end_at,
        visit_limit=payload.visit_limit,
        tags=payload.tags,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return get_document_detail(db, int(document.id))  # type: ignore[return-value]


def update_document(db: Session, document_id: int, payload: DocumentUpdateSchema) -> dict | None:
    document = db.get(models.Document, document_id)
    if not document:
        return None
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(document, key, value)
    db.add(document)
    db.commit()
    db.refresh(document)
    return get_document_detail(db, document_id)


def serialize_share_link(share: models.ShareLink, creator_name: str) -> dict:
    return {
        "id": share.id,
        "document_id": share.document_id,
        "creator_user_id": share.creator_user_id,
        "creator_name": creator_name,
        "token": share.token,
        "share_type": share.share_type,
        "parent_share_id": share.parent_share_id,
        "root_share_id": share.root_share_id,
        "created_at": share.created_at,
        "expiry_label": humanize_expiry(share.expiry_at),
        "visit_limit_label": humanize_visit_limit(share.visit_limit),
        "visit_count": share.visit_count,
        "conversion_count": share.conversion_count,
        "viewer_url": build_viewer_url(share.token, int(share.document_id), creator_name),
    }


def list_shares_by_document(db: Session, document_id: int) -> list[dict]:
    shares = db.scalars(
        select(models.ShareLink)
        .where(models.ShareLink.document_id == document_id)
        .order_by(models.ShareLink.created_at.desc())
    ).all()
    return [
        serialize_share_link(share, share.creator.nickname if share.creator else "系统分发")
        for share in shares
    ]


def create_root_share(
    db: Session,
    document_id: int,
    creator: models.User,
    expiry_label: str,
    visit_limit_label: str,
) -> dict:
    share = models.ShareLink(
        document_id=document_id,
        creator_user_id=creator.id,
        token=generate_share_token(document_id, creator.nickname),
        share_type="root",
        expiry_at=parse_expiry_label(expiry_label),
        visit_limit=parse_visit_limit_label(visit_limit_label),
    )
    db.add(share)
    db.flush()
    share.root_share_id = share.id
    db.commit()
    db.refresh(share)
    return serialize_share_link(share, creator.nickname)


def create_child_share(db: Session, document_id: int, parent_share_id: int, creator: models.User) -> dict:
    parent = db.get(models.ShareLink, parent_share_id)
    share = models.ShareLink(
        document_id=document_id,
        creator_user_id=creator.id,
        token=generate_share_token(document_id, creator.nickname),
        share_type="child",
        parent_share_id=parent_share_id,
        root_share_id=parent.root_share_id if parent else parent_share_id,
        expiry_at=parse_expiry_label("72小时有效"),
        visit_limit=parse_visit_limit_label("最多100次"),
    )
    db.add(share)
    db.commit()
    db.refresh(share)
    return serialize_share_link(share, creator.nickname)


def get_share_by_token(db: Session, token: str) -> dict | None:
    share = db.scalar(select(models.ShareLink).where(models.ShareLink.token == token))
    if not share:
        return None
    creator_name = share.creator.nickname if share.creator else "系统分发"
    return serialize_share_link(share, creator_name)


def list_share_visits(db: Session, share_id: int) -> list[dict]:
    stmt = (
        select(models.DocumentView, models.User, models.ShareLink)
        .outerjoin(models.User, models.User.id == models.DocumentView.viewer_user_id)
        .outerjoin(models.ShareLink, models.ShareLink.id == models.DocumentView.share_id)
        .where(models.DocumentView.share_id == share_id)
        .order_by(models.DocumentView.opened_at.desc())
    )
    rows = db.execute(stmt).all()
    result = []
    for view, user, share in rows:
        source_name = "系统分发"
        if share and share.parent_share and share.parent_share.creator:
            source_name = share.parent_share.creator.nickname
        elif share and share.creator:
            source_name = share.creator.nickname
        result.append(
            {
                "id": view.id,
                "share_id": view.share_id,
                "viewer_user_id": view.viewer_user_id,
                "viewer_name": user.nickname if user else "匿名用户",
                "source_name": source_name,
                "opened_at": view.opened_at,
                "duration_minutes": max(1, int(view.duration_seconds or 0) // 60),
                "last_page": view.last_page,
            }
        )
    return result


def get_overview_metrics(db: Session, document_id: int | None) -> list[dict]:
    doc_filter = [models.DocumentView.document_id == document_id] if document_id else []
    share_filter = [models.ShareLink.document_id == document_id] if document_id else []

    total_visits = db.scalar(select(func.count(models.DocumentView.id)).where(*doc_filter)) or 0
    total_shares = db.scalar(select(func.count(models.ShareLink.id)).where(*share_filter)) or 0
    total_layers = _max_propagation_depth(db, document_id)
    total_completed = db.scalar(
        select(func.count(models.DocumentView.id)).where(models.DocumentView.completed.is_(True), *doc_filter)
    ) or 0
    conversion_rate = safe_progress_rate(int(total_completed), int(total_visits))

    return [
        {"id": "visitors", "label": "访问人数", "value": str(total_visits), "trend": "来自真实数据库聚合"},
        {"id": "shares", "label": "分享次数", "value": str(total_shares), "trend": "按分享链路实时统计"},
        {"id": "layers", "label": "传播层级", "value": f"{total_layers}层", "trend": "按父子分享关系计算"},
        {"id": "conversion", "label": "转化率", "value": f"{conversion_rate}%", "trend": "完成阅读 / 总访问"},
    ]


def get_trend_series(db: Session, date_range: str, document_id: int | None) -> list[dict]:
    days = 7 if date_range == "7天" else 30
    start_at = datetime.utcnow() - timedelta(days=days)
    view_stmt = (
        select(
            func.date(models.DocumentView.opened_at).label("day"),
            func.count(models.DocumentView.id).label("visits"),
        )
        .where(models.DocumentView.opened_at >= start_at)
        .group_by(func.date(models.DocumentView.opened_at))
    )
    share_stmt = (
        select(
            func.date(models.ShareLink.created_at).label("day"),
            func.count(models.ShareLink.id).label("shares"),
        )
        .where(models.ShareLink.created_at >= start_at)
        .group_by(func.date(models.ShareLink.created_at))
    )
    if document_id:
        view_stmt = view_stmt.where(models.DocumentView.document_id == document_id)
        share_stmt = share_stmt.where(models.ShareLink.document_id == document_id)

    view_map = {str(day): int(visits or 0) for day, visits in db.execute(view_stmt).all()}
    share_map = {str(day): int(shares or 0) for day, shares in db.execute(share_stmt).all()}

    items = []
    for offset in range(days - 1, -1, -1):
        day = (datetime.utcnow() - timedelta(days=offset)).date()
        key = str(day)
        visits = int(view_map.get(key, 0))
        shares = int(share_map.get(key, 0))
        conversions = max(0, min(visits, int(round(visits * 0.24))))
        items.append(
            {
                "label": day.strftime("%m-%d"),
                "visits": visits,
                "shares": shares,
                "conversions": conversions,
            }
        )
    return items


def get_propagation_tree(db: Session, document_id: int | None) -> dict:
    stmt = select(models.ShareLink).order_by(models.ShareLink.created_at.asc())
    if document_id:
        stmt = stmt.where(models.ShareLink.document_id == document_id)
    shares = db.scalars(stmt).all()
    if not shares:
        return {
            "id": "empty",
            "user_id": None,
            "name": "暂无数据",
            "label": "还没有分享链路",
            "shares": 0,
            "visits": 0,
            "conversion_rate": 0,
            "opened_at": datetime.utcnow().isoformat(),
            "children": [],
        }

    children_map: dict[int | None, list[models.ShareLink]] = defaultdict(list)
    for share in shares:
        children_map[share.parent_share_id].append(share)

    def build_node(share: models.ShareLink) -> dict:
        visits = int(share.visit_count or 0)
        conversions = int(share.conversion_count or 0)
        creator_name = share.creator.nickname if share.creator else "未知用户"
        return {
            "id": share.id,
            "user_id": share.creator_user_id,
            "name": creator_name,
            "label": "初始分发人" if share.share_type == "root" else "传播节点",
            "shares": len(children_map.get(share.id, [])),
            "visits": visits,
            "conversion_rate": round((conversions / visits) * 100, 1) if visits else 0,
            "opened_at": share.created_at,
            "children": [build_node(child) for child in children_map.get(share.id, [])],
        }

    root = next((share for share in shares if share.share_type == "root"), shares[0])
    return build_node(root)


def get_top_users(db: Session, document_id: int | None) -> list[dict]:
    stmt = (
        select(
            models.User.nickname,
            models.User.department,
            func.count(models.ShareLink.id).label("shares"),
            func.sum(models.ShareLink.visit_count).label("visits"),
        )
        .join(models.ShareLink, models.ShareLink.creator_user_id == models.User.id)
        .group_by(models.User.id)
        .order_by(func.sum(models.ShareLink.visit_count).desc(), func.count(models.ShareLink.id).desc())
    )
    if document_id:
        stmt = stmt.where(models.ShareLink.document_id == document_id)

    rows = db.execute(stmt).all()
    result = []
    for nickname, department, shares, visits in rows:
        total_visits = int(visits or 0)
        score = "A+" if total_visits >= 300 else "A" if total_visits >= 100 else "B"
        result.append(
            {
                "name": nickname,
                "department": department,
                "shares": int(shares or 0),
                "visits": total_visits,
                "score": score,
            }
        )
    return result


def get_top_documents(db: Session) -> list[dict]:
    docs = list_documents(db)
    docs.sort(key=lambda item: item["visits"], reverse=True)
    return [
        {
            "id": item["id"],
            "title": item["title"],
            "visits": item["visits"],
            "shares": item["shares"],
            "depth": f"{_max_propagation_depth(db, item['id'])}层",
        }
        for item in docs
    ]


def create_event_log(db: Session, payload: dict) -> models.EventLog:
    event = models.EventLog(**payload)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def _max_propagation_depth(db: Session, document_id: int | None) -> int:
    stmt = select(models.ShareLink.id, models.ShareLink.parent_share_id).order_by(models.ShareLink.created_at.asc())
    if document_id:
        stmt = stmt.where(models.ShareLink.document_id == document_id)
    links = db.execute(stmt).all()
    if not links:
        return 0
    parent_map = {int(link_id): parent_id for link_id, parent_id in links}

    def depth(link_id: int) -> int:
        parent_id = parent_map.get(link_id)
        if not parent_id:
            return 1
        return depth(int(parent_id)) + 1

    return max(depth(link_id) for link_id in parent_map)
