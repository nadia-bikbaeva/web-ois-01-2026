from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import OutboxMessage
from app.outbox import MAX_ATTEMPTS, cleanup_delivered
from tests.conftest import in_days


def outbox(session) -> list[OutboxMessage]:
    return list(session.scalars(select(OutboxMessage).order_by(OutboxMessage.id)))


def seats_exhausted(session) -> list[OutboxMessage]:
    return [m for m in outbox(session) if m.kind == "seats_exhausted"]


def test_last_seat_notifies_organizer(client_for, session, world, make_event):
    event = make_event(capacity=1)
    assert client_for(world["anna"]).post(f"/api/events/{event.id}/registrations").status_code == 201
    messages = seats_exhausted(session)
    assert [m.recipient for m in messages] == ["irina@test.local"]


def test_no_seats_goes_only_to_own_club_organizers(client_for, session, world, make_event):
    event = make_event(capacity=1)  # клуб IT, организатор — Ирина; Глеб — организатор шахматного клуба
    assert client_for(world["anna"]).post(f"/api/events/{event.id}/registrations").status_code == 201
    recipients = [m.recipient for m in seats_exhausted(session)]
    assert recipients == ["irina@test.local"]


def test_no_seats_not_sent_when_seats_remain(client_for, session, world, make_event):
    event = make_event(capacity=2)
    assert client_for(world["anna"]).post(f"/api/events/{event.id}/registrations").status_code == 201
    assert seats_exhausted(session) == []


def test_no_seats_sent_once_even_after_refill(client_for, session, world, make_event):
    event = make_event(capacity=1)
    assert client_for(world["anna"]).post(f"/api/events/{event.id}/registrations").status_code == 201
    assert client_for(world["anna"]).delete(f"/api/events/{event.id}/registrations/me").status_code == 204
    assert client_for(world["vera"]).post(f"/api/events/{event.id}/registrations").status_code == 201
    assert len(seats_exhausted(session)) == 1


def test_outbox_stats_requires_admin(client_for, world):
    assert client_for(world["irina"]).get("/api/admin/outbox-stats").status_code == 403
    assert client_for(world["admin"]).get("/api/admin/outbox-stats").status_code == 200


def test_outbox_stats_counts(client_for, session, world):
    now = datetime.now(timezone.utc)
    session.add_all([
        OutboxMessage(kind="pending", recipient="a@t", subject="s", body="b", attempts=0),
        OutboxMessage(kind="exhausted", recipient="a@t", subject="s", body="b",
                      attempts=MAX_ATTEMPTS, last_error="канал недоступен"),
        OutboxMessage(kind="delivered", recipient="a@t", subject="s", body="b",
                      attempts=1, sent_at=now),
    ])
    session.flush()

    response = client_for(world["admin"]).get("/api/admin/outbox-stats")
    assert response.status_code == 200
    data = response.json()
    assert data["pending"] == 1
    assert data["exhausted"] == 1
    assert data["oldest_undelivered_age_seconds"] is not None


def test_cleanup_deletes_only_old_delivered(session):
    now = datetime.now(timezone.utc)
    session.add_all([
        OutboxMessage(kind="old", recipient="a@t", subject="s", body="b",
                      sent_at=now - timedelta(days=31)),
        OutboxMessage(kind="recent", recipient="a@t", subject="s", body="b",
                      sent_at=now - timedelta(days=1)),
        OutboxMessage(kind="undelivered", recipient="a@t", subject="s", body="b"),
    ])
    session.flush()

    assert cleanup_delivered(session) == 1

    kinds = {m.kind for m in outbox(session)}
    assert "old" not in kinds
    assert "recent" in kinds
    assert "undelivered" in kinds
