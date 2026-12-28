from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta, timezone
from typing import TYPE_CHECKING, Any

from sqlalchemy import select

from app.domain_events import EventCancelled, EventRescheduled, SeatsChanged
from app.live import notify_seats
from app.models import FREE_SEATS, Event

if TYPE_CHECKING:
    from app.uow import UnitOfWork

TOMSK = timezone(timedelta(hours=7))

def publish_seats(event: SeatsChanged, uow: UnitOfWork) -> None:
    notify_seats(uow.session, event.event_id)

def notify_participants_about_new_time(event: EventRescheduled, uow: UnitOfWork) -> None:
    meeting = uow.events.get(event.event_id)
    start, end = event.starts_at.astimezone(TOMSK), event.ends_at.astimezone(TOMSK)
    for _, user in uow.registrations.participants(event.event_id):
        uow.outbox.add(
            kind="event_rescheduled",
            recipient=user.email,
            subject=f"Мероприятие перенесено: {meeting.title}",
            body=(
                f"{user.full_name}, мероприятие «{meeting.title}» пройдёт {start:%d.%m %H:%M}–{end:%H:%M}, "
                f"аудитория «{meeting.room.name}». Если не получается прийти — отмените запись, "
                "место достанется другому."
            ),
        )

def notify_participants_about_cancellation(event: EventCancelled, uow: UnitOfWork) -> None:
    meeting = uow.events.get(event.event_id)
    if meeting is None:
        return
    start = meeting.starts_at.astimezone(TOMSK)
    for _, user in uow.registrations.participants(event.event_id):
        uow.outbox.add(
            kind="event_cancelled",
            event_id=event.event_id,
            recipient=user.email,
            subject=f"Мероприятие отменено: {meeting.title}",
            body=(
                f"{user.full_name}, мероприятие «{meeting.title}» {start:%d.%m %H:%M} "
                "отменено организатором. Запись аннулирована."
            ),
        )

def notify_organizers_no_seats(event: SeatsChanged, uow: UnitOfWork) -> None:
    meeting = uow.events.get(event.event_id)
    if meeting is None or meeting.status != "published":
        return
    free = uow.session.scalar(select(FREE_SEATS).where(Event.id == event.event_id))
    if free != 0:
        return
    if uow.outbox.has_event_message("seats_exhausted", event.event_id):
        return
    start = meeting.starts_at.astimezone(TOMSK)
    for organizer in meeting.club.organizers:
        uow.outbox.add(
            kind="seats_exhausted",
            event_id=event.event_id,
            recipient=organizer.email,
            subject=f"Мест не осталось: {meeting.title}",
            body=(
                f"{organizer.full_name}, на мероприятие «{meeting.title}» {start:%d.%m %H:%M} "
                "закончились свободные места."
            ),
        )

HANDLERS: dict[type, list[Callable[[Any, UnitOfWork], None]]] = {
    SeatsChanged: [publish_seats, notify_organizers_no_seats],
    EventRescheduled: [notify_participants_about_new_time],
    EventCancelled: [notify_participants_about_cancellation],
}