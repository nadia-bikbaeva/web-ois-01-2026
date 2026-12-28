import io
import json
import logging

from fastapi.testclient import TestClient

from app.logs import JsonFormatter, RequestIdFilter, request_id_var
from app.main import app


def test_unhandled_exception_is_logged_and_masked(caplog):
    def boom():
        raise RuntimeError("secret-traceback-detail")

    app.add_api_route("/_test/boom", boom, methods=["GET"])

    with caplog.at_level(logging.ERROR):
        client = TestClient(app, raise_server_exceptions=False)
        response = client.get("/_test/boom")

    assert response.status_code == 500
    assert "secret-traceback-detail" not in response.text
    assert "Traceback" not in response.text
    assert response.headers.get("x-request-id")

    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert errors
    assert any(
        r.exc_info is not None
        and r.exc_info[2] is not None
        and "secret-traceback-detail" in str(r.exc_info[1])
        for r in errors
    )


def test_json_log_lines_are_valid_json():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.addFilter(RequestIdFilter())
    handler.setFormatter(JsonFormatter())

    logger = logging.getLogger("test.json-format")
    logger.handlers = [handler]
    logger.propagate = False
    logger.setLevel(logging.INFO)

    token = request_id_var.set("req-abc-123")
    try:
        logger.warning("нет мест", extra={"reason": "no_seats", "event_id": 1})
        logger.error("сбой", extra={"event_id": 2})
    finally:
        request_id_var.reset(token)

    lines = [line for line in stream.getvalue().splitlines() if line.strip()]
    assert len(lines) == 2
    for line in lines:
        data = json.loads(line)
        assert {"level", "request_id", "message"} <= data.keys()

    first = json.loads(lines[0])
    assert first["level"] == "WARNING"
    assert first["request_id"] == "req-abc-123"
    assert first["message"] == "нет мест"
    assert first["reason"] == "no_seats"
    assert first["event_id"] == 1
