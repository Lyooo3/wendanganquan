from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..crud import create_event_log
from ..db import get_db
from ..schemas import EventLogCreateSchema

router = APIRouter(prefix="/api/events", tags=["Events"])


@router.post("")
def create_event(payload: EventLogCreateSchema, db: Session = Depends(get_db)) -> dict:
    event = create_event_log(db, payload.model_dump())
    return {"id": event.id, "message": "事件记录成功"}
