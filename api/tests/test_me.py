from tests.conftest import in_days


def test_my_registrations_only_active_and_own(client_for, world, make_event):
    mine = make_event(title="Моё", starts_at=in_days(1, 10), ends_at=in_days(1, 12))
    cancelled = make_event(title="Отменённое", starts_at=in_days(1, 14), ends_at=in_days(1, 16))
    others = make_event(title="Чужое", starts_at=in_days(1, 18), ends_at=in_days(1, 20))

    anna = client_for(world["anna"])
    assert anna.post(f"/api/events/{mine.id}/registrations").status_code == 201
    assert anna.post(f"/api/events/{cancelled.id}/registrations").status_code == 201
    assert client_for(world["boris"]).post(f"/api/events/{others.id}/registrations").status_code == 201

    assert anna.delete(f"/api/events/{cancelled.id}/registrations/me").status_code == 204

    titles = [r["title"] for r in anna.get("/api/me/registrations").json()]
    assert titles == ["Моё"]


def test_my_registrations_ascending_by_time(client_for, world, make_event):
    late = make_event(title="Позднее", starts_at=in_days(1, 16), ends_at=in_days(1, 18))
    early = make_event(title="Раннее", starts_at=in_days(1, 10), ends_at=in_days(1, 12))

    anna = client_for(world["anna"])
    assert anna.post(f"/api/events/{late.id}/registrations").status_code == 201
    assert anna.post(f"/api/events/{early.id}/registrations").status_code == 201

    titles = [r["title"] for r in anna.get("/api/me/registrations").json()]
    assert titles == ["Раннее", "Позднее"]
