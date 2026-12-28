from datetime import timedelta
from types import SimpleNamespace

import pytest

from app.errors import Conflict, Forbidden, NotFound
from app.models import Club, Event, Room
from app.services.events import EventService
from app.services.registrations import RegistrationService
from app.uow import UnitOfWork
from tests.conftest import in_days
from tests.fakes import FakeCatalogRepository, FakeEventRepository


@pytest.fixture
def uow(session):
    return UnitOfWork(session)


def fields(world, **changes) -> dict:
    return {
        "club_id": world["it"].id, "room_id": world["small"].id, "title": "Семинар", "description": "",
        "starts_at": in_days(2, 18), "ends_at": in_days(2, 20), "capacity": 2,
    } | changes


def test_room_capacity(uow, world):
    with pytest.raises(Conflict, match="вмещает 2 человек"):
        EventService(uow).check_rules(fields(world, capacity=3))


def test_room_overlap(uow, world, make_event):
    make_event(title="Занято", starts_at=in_days(2, 19), ends_at=in_days(2, 21))
    with pytest.raises(Conflict, match="занята: Занято"):
        EventService(uow).check_rules(fields(world))


def test_event_does_not_overlap_itself(uow, world, make_event):
    event = make_event(starts_at=in_days(2, 18), ends_at=in_days(2, 20))
    EventService(uow).check_rules(fields(world), event_id=event.id)  # без ошибки


def test_foreign_club_is_forbidden(uow, world):
    with pytest.raises(Forbidden, match="не организатор клуба «IT»"):
        EventService(uow).create(world["gleb"], fields(world))


def test_hidden_event_is_not_found(uow, world, make_event):
    event = make_event(status="pending")
    with pytest.raises(NotFound):
        EventService(uow).get_visible(world["anna"], event.id)
    assert EventService(uow).get_visible(world["irina"], event.id).id == event.id


def test_register_twice(uow, world, make_event):
    event = make_event()
    service = RegistrationService(uow)
    service.register(world["anna"], event.id)
    with pytest.raises(Conflict, match="уже записаны"):
        service.register(world["anna"], event.id)


def test_constraint_becomes_conflict(uow, world, make_event):
    make_event(starts_at=in_days(2, 19), ends_at=in_days(2, 21))
    uow.events.add(Event(**fields(world), author=world["irina"]))  # мимо check_rules
    with pytest.raises(Conflict, match="только что заняли"):
        uow.commit()


# --- Часть 1. Модерация через сервис ---

def test_moderate_publish_pending(uow, world, make_event):
    event = make_event(status="pending")
    EventService(uow).moderate(event.id, "published")
    assert event.status == "published"


def test_moderate_reject_pending(uow, world, make_event):
    event = make_event(status="pending")
    EventService(uow).moderate(event.id, "rejected")
    assert event.status == "rejected"


def test_moderate_unknown_status_is_conflict(uow, world, make_event):
    event = make_event(status="pending")
    with pytest.raises(Conflict, match="Недопустимый статус"):
        EventService(uow).moderate(event.id, "cancelled")


def test_moderate_already_moderated_is_conflict(uow, world, make_event):
    event = make_event(status="published")
    with pytest.raises(Conflict, match="на модерации"):
        EventService(uow).moderate(event.id, "published")


def test_moderate_missing_event_is_not_found(uow):
    with pytest.raises(NotFound):
        EventService(uow).moderate(999_999, "published")


def test_moderate_cannot_publish_started_event(uow, world, make_event):
    event = make_event(status="pending", starts_at=in_days(-1, 10), ends_at=in_days(-1, 12))
    with pytest.raises(Conflict, match="уже началось"):
        EventService(uow).moderate(event.id, "published")


# --- Часть 2. Часы как зависимость ---

def test_register_br4_boundaries(uow, world, make_event):
    starts = in_days(1, 18)
    event = make_event(starts_at=starts, ends_at=in_days(1, 20))

    RegistrationService(uow, now=lambda: starts - timedelta(minutes=1)).register(world["anna"], event.id)

    with pytest.raises(Conflict, match="уже началось"):
        RegistrationService(uow, now=lambda: starts).register(world["boris"], event.id)
    with pytest.raises(Conflict, match="уже началось"):
        RegistrationService(uow, now=lambda: starts + timedelta(minutes=1)).register(world["boris"], event.id)


@pytest.mark.parametrize(("delta_minutes", "can_cancel"), [(-1, True), (0, False), (1, False)])
def test_cancel_br5_boundaries(uow, world, make_event, delta_minutes, can_cancel):
    starts = in_days(1, 18)
    event = make_event(starts_at=starts, ends_at=in_days(1, 20))
    RegistrationService(uow).register(world["anna"], event.id)

    service = RegistrationService(uow, now=lambda: starts + timedelta(minutes=delta_minutes))
    if can_cancel:
        service.cancel(world["anna"], event.id)
        assert uow.registrations.find_active(event.id, world["anna"].id) is None
    else:
        with pytest.raises(Conflict, match="отменить"):
            service.cancel(world["anna"], event.id)


@pytest.mark.parametrize(("delta_minutes", "can_publish"), [(-1, True), (0, False), (1, False)])
def test_moderate_br11_boundaries(uow, world, make_event, delta_minutes, can_publish):
    starts = in_days(1, 18)
    event = make_event(status="pending", starts_at=starts, ends_at=in_days(1, 20))

    service = EventService(uow, now=lambda: starts + timedelta(minutes=delta_minutes))
    if can_publish:
        service.moderate(event.id, "published")
        assert event.status == "published"
    else:
        with pytest.raises(Conflict, match="уже началось"):
            service.moderate(event.id, "published")


# --- Часть 3. Поддельные репозитории (без базы) ---

def _service_with_fakes(club, room, events=()):
    uow = SimpleNamespace(
        catalog=FakeCatalogRepository(clubs=[club], rooms=[room]),
        events=FakeEventRepository(events=list(events)),
    )
    return EventService(uow)


def test_check_rules_capacity_with_fake():
    club = Club(id=1, name="IT", slug="it")
    room = Room(id=1, name="Малая", building="А", capacity=2)
    service = _service_with_fakes(club, room)
    data = {"club_id": 1, "room_id": 1, "starts_at": in_days(2, 18), "ends_at": in_days(2, 20), "capacity": 3}
    with pytest.raises(Conflict, match="вмещает 2 человек"):
        service.check_rules(data)


def test_check_rules_overlap_with_fake():
    club = Club(id=1, name="IT", slug="it")
    room = Room(id=1, name="Малая", building="А", capacity=2)
    busy = Event(id=2, title="Занято", room_id=1, status="published",
                 starts_at=in_days(2, 18), ends_at=in_days(2, 20))
    service = _service_with_fakes(club, room, events=[busy])
    data = {"club_id": 1, "room_id": 1, "starts_at": in_days(2, 19), "ends_at": in_days(2, 21), "capacity": 2}
    with pytest.raises(Conflict, match="занята: Занято"):
        service.check_rules(data)


def test_check_rules_ok_with_fake():
    club = Club(id=1, name="IT", slug="it")
    room = Room(id=1, name="Малая", building="А", capacity=2)
    service = _service_with_fakes(club, room)
    data = {"club_id": 1, "room_id": 1, "starts_at": in_days(2, 18), "ends_at": in_days(2, 20), "capacity": 2}
    assert service.check_rules(data) is club
