from datetime import datetime, timezone

from fastapi import APIRouter

from app.auth import AdminUser
from app.db import SessionDep
from app.outbox import MAX_ATTEMPTS
from app.repositories import OutboxRepository
from app.schemas import ErrorResponse, OutboxStats

router = APIRouter(prefix="/api/admin", tags=["Администрирование"])


@router.get(
    "/outbox-stats",
    response_model=OutboxStats,
    responses={
        401: {"model": ErrorResponse, "description": "Не выполнен вход"},
        403: {"model": ErrorResponse, "description": "Только для администратора"},
    },
    summary="Состояние очереди исходящих",
)
def outbox_stats(session: SessionDep, _: AdminUser):
    repo = OutboxRepository(session)
    oldest = repo.oldest_undelivered()
    age = (datetime.now(timezone.utc) - oldest).total_seconds() if oldest is not None else None
    return {
        "pending": repo.count_pending(MAX_ATTEMPTS),
        "exhausted": repo.count_exhausted(MAX_ATTEMPTS),
        "oldest_undelivered_age_seconds": age,
    }
