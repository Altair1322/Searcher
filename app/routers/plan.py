from dataclasses import asdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.queue_logic import list_queue, to_watch_unit
from app.scheduler import plan_session, queue_summary
from app.schemas import PlanIn, PlanOut, SummaryOut

router = APIRouter(prefix="/api/plan", tags=["plan"])


def _units(db: Session, user_id: int):
    return [to_watch_unit(item) for item in list_queue(db, user_id)]


@router.get("/summary", response_model=SummaryOut)
def summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = queue_summary(_units(db, user.id))
    return SummaryOut.model_validate(asdict(data))


@router.post("/session", response_model=PlanOut)
def session(body: PlanIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = plan_session(_units(db, user.id), body.available_minutes)
    return PlanOut.model_validate(asdict(data))
