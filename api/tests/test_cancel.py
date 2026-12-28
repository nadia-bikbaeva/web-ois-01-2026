from sqlalchemy import select

from app.models import OutboxMessage, Registration
from tests.conftest import in_days


def outbox(session) -> list[OutboxMessage]:
    return list(session.scalars(select(OutboxMessage).order_by(OutboxMessage.id)))


def test_cancel_forbidden_for_student_and_other_organizer(client_for, world, make_event):
    event = make_event()
    assert client_for(world["anna"]).post(f"/api/events/{event.id}/cancel").status_code == 403
    assert client_for(world["gleb"]).post(f"/api/events/{event.id}/cancel").status_code == 403


def test_organizer_cancels_own_event(client_for, world, make_event):
    event = make_event()
    response = client_for(world["irina"]).post(f"/api/events/{event.id}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_admin_cancels_event(client_for, world, make_event):
    event = make_event()
    assert client_for(world["admin"]).post(f"/api/events/{event.id}/cancel").status_code == 200


def test_cancel_pending_event(client_for, world, make_event):
    event = make_event(status="pending")
    assert client_for(world["irina"]).post(f"/api/events/{event.id}/cancel").status_code == 200


def test_cancel_already_cancelled_conflict(client_for, world, make_event):
    event = make_event(status="cancelled")
    response = client_for(world["irina"]).post(f"/api/events/{event.id}/cancel")
    assert response.status_code == 409


def test_cancel_started_event_conflict(client_for, world, make_event):
    event = make_event(starts_at=in_days(-1, 10), ends_at=in_days(-1, 12))
    response = client_for(world["irina"]).post(f"/api/events/{event.id}/cancel")
    assert response.status_code == 409


def test_cancel_emails_only_active_participants(client_for, session, world, make_event):
    event = make_event(capacity=3)
    session.add_all([
        Registration(event_id=event.id, user_id=world["anna"].id),
        Registration(event_id=event.id, user_id=world["boris"].id, status="cancelled"),
    ])
    session.flush()

    response = client_for(world["irina"]).post(f"/api/events/{event.id}/cancel")
    assert response.status_code == 200

    messages = [m for m in outbox(session) if m.kind == "event_cancelled"]
    assert len(messages) == 1
    assert messages[0].recipient == "anna@test.local"


def test_cancel_frees_room(client_for, world, make_event):
    event = make_event(starts_at=in_days(2, 18), ends_at=in_days(2, 20))
    assert client_for(world["irina"]).post(f"/api/events/{event.id}/cancel").status_code == 200

    body = {
        "title": "Новое в освобождённой аудитории",
        "club_id": world["it"].id,
        "room_id": world["small"].id,
        "starts_at": in_days(2, 18).isoformat(),
        "ends_at": in_days(2, 20).isoformat(),
        "capacity": 2,
    }
    assert client_for(world["irina"]).post("/api/events", json=body).status_code == 201
