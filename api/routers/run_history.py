from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List

from api.dependencies import get_db, get_current_user
# Импортируем схему под уникальным именем
from api.schemas.run_history import RunHistorySchema
from db.__models import Users, Templates, RunHistory

router = APIRouter(prefix="/history", tags=["History"])

@router.get("", response_model=List[RunHistorySchema])
def get_run_history(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    query = db.query(
        RunHistory.id,
        RunHistory.template_id,
        Templates.name.label("template_name"),
        RunHistory.start_at,
        RunHistory.end_at,
        RunHistory.found,
        RunHistory.relevant,
        RunHistory.cost
    ).join(Templates, RunHistory.template_id == Templates.id)

    if current_user.role != 1:
        query = query.filter(Templates.user_id == current_user.id)

    return query.order_by(desc(RunHistory.start_at)).all()