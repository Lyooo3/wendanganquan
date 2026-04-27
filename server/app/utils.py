from __future__ import annotations

import hashlib
from datetime import datetime, timedelta


def build_viewer_url(token: str, document_id: int, source_name: str) -> str:
    return f"http://localhost:5174/?share_token={token}&doc_id={document_id}&source={source_name}"


def generate_share_token(document_id: int, creator_name: str) -> str:
    raw = f"{document_id}-{creator_name}-{datetime.utcnow().isoformat()}"
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:8].upper()
    creator_part = creator_name.upper().replace(" ", "")
    return f"WL-DOC{document_id:03d}-{creator_part}-{digest}"


def parse_expiry_label(label: str) -> datetime | None:
    if label == "24小时有效":
        return datetime.utcnow() + timedelta(hours=24)
    if label == "72小时有效":
        return datetime.utcnow() + timedelta(hours=72)
    if label == "7天有效":
        return datetime.utcnow() + timedelta(days=7)
    if label == "14天有效":
        return datetime.utcnow() + timedelta(days=14)
    return None


def parse_visit_limit_label(label: str) -> int | None:
    if "不限" in label:
        return None
    digits = "".join(ch for ch in label if ch.isdigit())
    return int(digits) if digits else None


def humanize_expiry(expiry_at: datetime | None) -> str:
    if not expiry_at:
        return "不限时效"
    delta = expiry_at - datetime.utcnow()
    hours = max(1, int(delta.total_seconds() // 3600))
    if hours >= 24 and hours % 24 == 0:
        return f"{hours // 24}天有效"
    return f"{hours}小时有效"


def humanize_visit_limit(limit: int | None) -> str:
    return "不限次数" if limit is None else f"最多{limit}次"


def safe_progress_rate(completed: int, total: int) -> int:
    if total <= 0:
        return 0
    return int(round((completed / total) * 100))
