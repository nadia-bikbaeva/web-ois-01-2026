"""Поддельные репозитории для тестов без базы.

Хранят объекты в списках и реализуют только те методы, которые нужны
`EventService.check_rules`: `catalog.club`, `catalog.room`, `events.find_overlapping`.
"""
from datetime import datetime

from app.models import Club, Event, Room

ACTIVE = ("pending", "published")


class FakeCatalogRepository:
    def __init__(self, clubs: list[Club] | None = None, rooms: list[Room] | None = None) -> None:
        self._clubs = list(clubs or [])
        self._rooms = list(rooms or [])

    def club(self, club_id: int) -> Club | None:
        return next((club for club in self._clubs if club.id == club_id), None)

    def room(self, room_id: int) -> Room | None:
        return next((room for room in self._rooms if room.id == room_id), None)


class FakeEventRepository:
    def __init__(self, events: list[Event] | None = None) -> None:
        self._events = list(events or [])

    def add(self, event: Event) -> None:
        self._events.append(event)

    def find_overlapping(
        self, room_id: int, starts_at: datetime, ends_at: datetime, exclude_id: int | None = None
    ) -> Event | None:
        for event in self._events:
            if exclude_id is not None and event.id == exclude_id:
                continue
            if event.room_id != room_id or event.status not in ACTIVE:
                continue
            if event.starts_at < ends_at and event.ends_at > starts_at:
                return event
        return None
