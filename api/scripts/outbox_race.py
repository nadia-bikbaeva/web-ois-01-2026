"""Эксперимент к практике 11, часть 4: два цикла доставки одновременно.

Два потока одновременно разбирают очередь из N сообщений. Считаем, сколько раз
доставлено каждое сообщение, и замеряем время. Затем повторяем без ``skip_locked``.

Запуск (из каталога ``api``, внутри контейнера):
    python -m scripts.outbox_race                 # skip_locked=True (как в проде)
    python -m scripts.outbox_race --no-skip-locked
    python -m scripts.outbox_race --count 100
"""
import argparse
import threading
import time
from collections import Counter
from datetime import datetime, timezone

from sqlalchemy import delete, select

from app.db import SessionLocal
from app.models import OutboxMessage
from app.outbox import BATCH, MAX_ATTEMPTS
from app.repositories import OutboxRepository


def seed(count: int) -> None:
    with SessionLocal() as session:
        session.add_all([
            OutboxMessage(kind="race", recipient=f"user{i}@test.local", subject="Тема", body="Текст")
            for i in range(count)
        ])
        session.commit()


def clear() -> None:
    with SessionLocal() as session:
        session.execute(delete(OutboxMessage).where(OutboxMessage.kind == "race"))
        session.commit()


class CountingNotifier:
    def __init__(self, delay: float = 0.0) -> None:
        self.lock = threading.Lock()
        self.delay = delay
        self.deliveries: Counter[int] = Counter()

    def send(self, message_id: int, recipient: str, subject: str, body: str) -> None:
        if self.delay:
            time.sleep(self.delay)  # имитируем «медленный» канал доставки
        with self.lock:
            self.deliveries[message_id] += 1


def deliver_pending(session, notifier: CountingNotifier, skip_locked: bool) -> int:
    delivered = 0
    for message in OutboxRepository(session).take_pending(BATCH, MAX_ATTEMPTS, skip_locked=skip_locked):
        message.attempts += 1
        try:
            notifier.send(message.id, message.recipient, message.subject, message.body)
        except Exception as exc:
            message.last_error = f"{type(exc).__name__}: {exc}"[:500]
        else:
            message.sent_at = datetime.now(timezone.utc)
            delivered += 1
    session.commit()
    return delivered


def run(skip_locked: bool, count: int, delay: float) -> None:
    seed(count)
    notifier = CountingNotifier(delay=delay)
    barrier = threading.Barrier(2)
    totals: list[int] = []

    def worker() -> None:
        barrier.wait()
        delivered = 0
        while True:
            with SessionLocal() as session:
                done = deliver_pending(session, notifier, skip_locked)
            if done == 0:
                break
            delivered += done
        totals.append(delivered)

    started = time.perf_counter()
    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    elapsed = time.perf_counter() - started

    duplicated = {mid: times for mid, times in notifier.deliveries.items() if times != 1}
    print(f"skip_locked={skip_locked}")
    print(f"  доставлено всего: {sum(notifier.deliveries.values())}")
    print(f"  уникальных сообщений: {len(notifier.deliveries)}")
    print(f"  доставлено более одного раза: {duplicated}")
    print(f"  по потокам: {totals}")
    print(f"  время: {elapsed:.2f} с")

    clear()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-skip-locked", action="store_true", help="убрать skip_locked")
    parser.add_argument("--count", type=int, default=100, help="сообщений в очереди")
    parser.add_argument("--delay", type=float, default=0.005, help="задержка доставки одного письма, с")
    args = parser.parse_args()
    run(not args.no_skip_locked, args.count, args.delay)


if __name__ == "__main__":
    main()
