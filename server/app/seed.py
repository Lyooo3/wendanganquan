from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import models
from .crud import create_child_share, create_event_log, create_root_share, get_or_create_mock_user


def seed_demo_data(db: Session) -> None:
    existing = db.scalar(select(models.Document.id).limit(1))
    if existing:
        return

    li = get_or_create_mock_user(db, "李四")
    zhang = get_or_create_mock_user(db, "张三")
    wang = get_or_create_mock_user(db, "王五")
    zhao = get_or_create_mock_user(db, "赵六")

    documents = [
        models.Document(
            title="2026 招生宣传手册",
            category="招生资料",
            summary="用于区域招生说明、家长咨询和宣讲活动的标准对外材料。",
            cover_label="招生封面",
            owner_id=li.id,
            owner_name="宣传中心",
            status="published",
            watermark_enabled=True,
            require_wechat_login=True,
            allow_forward=True,
            visit_limit=None,
            tags=["微信传播", "招生", "PDF"],
        ),
        models.Document(
            title="重点项目合作方案",
            category="商务方案",
            summary="面向重点客户的合作路径说明，包含服务优势与实施计划。",
            cover_label="项目封面",
            owner_id=zhao.id,
            owner_name="政企业务部",
            status="published",
            watermark_enabled=True,
            require_wechat_login=True,
            allow_forward=True,
            visit_limit=None,
            tags=["政企", "方案", "分享链路"],
        ),
    ]
    db.add_all(documents)
    db.commit()
    for doc in documents:
        db.refresh(doc)

    root_share = create_root_share(db, int(documents[0].id), li, "7天有效", "不限次数")
    child_share = create_child_share(db, int(documents[0].id), int(root_share["id"]), zhang)
    grand_share = create_child_share(db, int(documents[0].id), int(child_share["id"]), wang)
    second_root = create_root_share(db, int(documents[1].id), zhao, "14天有效", "不限次数")

    share_entities = {
        int(item.id): item
        for item in db.scalars(
            select(models.ShareLink).where(models.ShareLink.document_id.in_([doc.id for doc in documents]))
        ).all()
    }

    views = [
        models.DocumentView(
            document_id=documents[0].id,
            share_id=root_share["id"],
            viewer_user_id=zhang.id,
            opened_at=datetime.utcnow() - timedelta(days=6, hours=2),
            duration_seconds=12 * 60,
            last_page=18,
            completed=True,
        ),
        models.DocumentView(
            document_id=documents[0].id,
            share_id=child_share["id"],
            viewer_user_id=wang.id,
            opened_at=datetime.utcnow() - timedelta(days=5, hours=5),
            duration_seconds=8 * 60,
            last_page=14,
            completed=False,
        ),
        models.DocumentView(
            document_id=documents[0].id,
            share_id=grand_share["id"],
            viewer_user_id=zhao.id,
            opened_at=datetime.utcnow() - timedelta(days=4, hours=3),
            duration_seconds=9 * 60,
            last_page=16,
            completed=False,
        ),
        models.DocumentView(
            document_id=documents[1].id,
            share_id=second_root["id"],
            viewer_user_id=li.id,
            opened_at=datetime.utcnow() - timedelta(days=3, hours=1),
            duration_seconds=15 * 60,
            last_page=20,
            completed=True,
        ),
    ]
    db.add_all(views)
    db.commit()

    for share_id, visit_count, conversion_count in [
        (int(root_share["id"]), 418, 96),
        (int(child_share["id"]), 155, 41),
        (int(grand_share["id"]), 79, 19),
        (int(second_root["id"]), 233, 48),
    ]:
        entity = share_entities.get(share_id)
        if entity:
            entity.visit_count = visit_count
            entity.conversion_count = conversion_count
            db.add(entity)
    db.commit()

    create_event_log(
        db,
        {
            "user_id": li.id,
            "document_id": documents[0].id,
            "share_id": root_share["id"],
            "event_type": "share_created",
            "metadata_json": {"token": root_share["token"]},
        },
    )
