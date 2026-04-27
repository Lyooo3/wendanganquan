from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..crud import (
    get_overview_metrics,
    get_propagation_tree,
    get_top_documents,
    get_top_users,
    get_trend_series,
)
from ..db import get_db
from ..schemas import MetricCardSchema, PropagationNodeSchema, TopDocumentSchema, TopUserSchema, TrendPointSchema

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview", response_model=list[MetricCardSchema])
def overview_metrics(
    document_id: int | None = Query(default=None), db: Session = Depends(get_db)
) -> list[MetricCardSchema]:
    return [MetricCardSchema.model_validate(item) for item in get_overview_metrics(db, document_id)]


@router.get("/trends", response_model=list[TrendPointSchema])
def trend_series(
    date_range: str = Query(default="7天"),
    document_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[TrendPointSchema]:
    return [TrendPointSchema.model_validate(item) for item in get_trend_series(db, date_range, document_id)]


@router.get("/propagation-tree", response_model=PropagationNodeSchema)
def propagation_tree(
    document_id: int | None = Query(default=None), db: Session = Depends(get_db)
) -> PropagationNodeSchema:
    return PropagationNodeSchema.model_validate(get_propagation_tree(db, document_id))


@router.get("/top-users", response_model=list[TopUserSchema])
def top_users(
    document_id: int | None = Query(default=None), db: Session = Depends(get_db)
) -> list[TopUserSchema]:
    return [TopUserSchema.model_validate(item) for item in get_top_users(db, document_id)]


@router.get("/top-documents", response_model=list[TopDocumentSchema])
def top_documents(db: Session = Depends(get_db)) -> list[TopDocumentSchema]:
    return [TopDocumentSchema.model_validate(item) for item in get_top_documents(db)]
