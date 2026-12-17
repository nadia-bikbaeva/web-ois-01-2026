from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.db import SessionDep, violated_constraint
from app.models import Event, Registration, User
from app.schemas import ErrorResponse, RegistrationRead

router = APIRouter(prefix="/api/events/{event_id}/registrations", tags=["Записи"])

NOT_FOUND_EVENT = {404: {"model": ErrorResponse, "description": "Мероприятие не найдено"}}
CONFLICT = {
    409: {"model": ErrorResponse, "description": "Нарушено бизнес-правило (BR-2, BR-3, BR-4)"}
}


@router.post(
    "/{user_id}",
    response_model=RegistrationRead,
    status_code=status.HTTP_201_CREATED,
    responses={**NOT_FOUND_EVENT, **CONFLICT},
    summary="Записаться на мероприятие",
)
def register(event_id: int, user_id: int, session: SessionDep):
    """Путь временный: когда появится вход, станет POST .../registrations/me.

    Блокируем строку мероприятия (FOR UPDATE), чтобы гонка за последнее место (BR-3)
    не пропустила лишних участников.
    """
    event = session.get(Event, event_id, with_for_update=True)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Мероприятие не найдено")
    if session.get(User, user_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Пользователя {user_id} нет")

    if event.status != "published":
        raise HTTPException(status.HTTP_409_CONFLICT, "Запись открыта только на опубликованные мероприятия")
    if event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_409_CONFLICT, "Мероприятие уже началось")

    active = select(func.count()).select_from(Registration).where(
        Registration.event_id == event_id, Registration.status == "active"
    )
    if session.scalar(active.where(Registration.user_id == user_id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Студент уже записан на это мероприятие")
    if session.scalar(active) >= event.capacity:
        raise HTTPException(status.HTTP_409_CONFLICT, "Свободных мест нет")

    registration = Registration(event_id=event_id, user_id=user_id)
    session.add(registration)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if violated_constraint(exc) == "registrations_one_active":
            raise HTTPException(
                status.HTTP_409_CONFLICT, "Студент уже записан на это мероприятие"
            ) from exc
        raise
    return registration


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        404: {"model": ErrorResponse, "description": "Активной записи нет"},
        409: {"model": ErrorResponse, "description": "Мероприятие уже началось (BR-5)"},
    },
    summary="Отменить запись студента",
)
def cancel_registration(event_id: int, user_id: int, session: SessionDep):
    """BR-5: отмена до начала мероприятия; место освобождается сразу.

    Путь временный: когда появится вход, станет DELETE .../registrations/me.
    Строка записи не удаляется — получает status='cancelled'.
    """
    registration = session.scalars(
        select(Registration).where(
            Registration.event_id == event_id,
            Registration.user_id == user_id,
            Registration.status == "active",
        )
    ).first()
    if registration is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Активной записи нет")
    if registration.event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Мероприятие уже началось — отменить запись нельзя"
        )
    registration.status = "cancelled"
    session.commit()
