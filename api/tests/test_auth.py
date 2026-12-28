import logging


def test_wrong_password_and_unknown_email_same_response(client_for, world):
    client = client_for()
    wrong_password = client.post(
        "/api/auth/login", json={"email": "anna@test.local", "password": "not-the-password-1"}
    )
    unknown_email = client.post(
        "/api/auth/login", json={"email": "nobody@test.local", "password": "not-the-password-1"}
    )
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_logout_invalidates_session(client_for, world):
    client = client_for(world["anna"])
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_failed_login_is_logged_with_email(client_for, world, caplog):
    client = client_for()
    with caplog.at_level(logging.WARNING, logger="app.auth"):
        response = client.post(
            "/api/auth/login", json={"email": "anna@test.local", "password": "wrong-password-000"}
        )
    assert response.status_code == 401

    records = [r for r in caplog.records if getattr(r, "action", None) == "login_failed"]
    assert records
    assert getattr(records[0], "email", None) == "anna@test.local"
