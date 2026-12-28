import asyncio
import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.notifier import Notifier
from app.repositories import OutboxRepository

logger = logging.getLogger("app.outbox")

BATCH = 20
MAX_ATTEMPTS = 5
INTERVAL = 2.0
CLEANUP_MAX_AGE = timedelta(days=30)
CLEANUP_INTERVAL = 3600.0  # раз в час

def deliver_pending(session: Session, notifier: Notifier) -> int:
    delivered = 0
    for message in OutboxRepository(session).take_pending(BATCH, MAX_ATTEMPTS):
        message.attempts += 1
        try:
            notifier.send(message.id, message.recipient, message.subject, message.body)
        except Exception as exc:
            message.last_error = f"{type(exc).__name__}: {exc}"[:500]
            logger.warning("Не доставлено сообщение %s (попытка %s): %s", message.id, message.attempts, exc,
                           extra={"action": "notify_failed", "message_id": message.id})
        else:
            message.sent_at = datetime.now(timezone.utc)
            delivered += 1
    session.commit()
    return delivered

def deliver_once(notifier: Notifier) -> int:
    with SessionLocal() as session:
        return deliver_pending(session, notifier)


def cleanup_delivered(session: Session, max_age: timedelta = CLEANUP_MAX_AGE) -> int:
    threshold = datetime.now(timezone.utc) - max_age
    deleted = OutboxRepository(session).delete_delivered_older_than(threshold)
    session.commit()
    if deleted:
        logger.info("Удалено доставленных сообщений старше %s: %s", max_age, deleted,
                    extra={"action": "outbox_cleanup", "deleted": deleted})
    return deleted


def cleanup_delivered_once() -> int:
    with SessionLocal() as session:
        return cleanup_delivered(session)


async def run_outbox(notifier: Notifier) -> None:
    last_cleanup = time.monotonic()
    while True:
        try:
            await asyncio.to_thread(deliver_once, notifier)
            if time.monotonic() - last_cleanup >= CLEANUP_INTERVAL:
                await asyncio.to_thread(cleanup_delivered_once)
                last_cleanup = time.monotonic()
        except Exception:
            logger.exception("Сбой цикла доставки, повтор через %s с", INTERVAL)
        await asyncio.sleep(INTERVAL)

