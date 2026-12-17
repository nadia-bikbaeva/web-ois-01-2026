"""Гонка за аудиторию: три одновременных запроса создают мероприятия
в одной аудитории на одно и то же время. Запуск из контейнера api:

    docker compose exec api python scripts/race_rooms.py
"""

import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import httpx

BASE = "http://localhost:8000"
TOMSK = timezone(timedelta(hours=7))
RUNS = 5
ROOM_ID = 1  # Ауд. 214


def race(run: int) -> list[tuple[int, int, str, int | None]]:
    start = datetime(2026, 12, 20, 18, 0, tzinfo=TOMSK) + timedelta(days=run)
    end = start + timedelta(hours=2)
    barrier = threading.Barrier(3)

    def attempt(n: int) -> tuple[int, int, str, int | None]:
        payload = {
            "title": f"Гонка {run}: заявка {n}",
            "club_id": 1,
            "room_id": ROOM_ID,
            "starts_at": start.isoformat(),
            "ends_at": end.isoformat(),
            "capacity": 10,
        }
        with httpx.Client(base_url=BASE, timeout=30) as client:
            barrier.wait()
            r = client.post("/api/events", json=payload)
        body = r.json()
        return n, r.status_code, body.get("detail", ""), body.get("id")

    with ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(attempt, range(1, 4)))


def main() -> None:
    codes: Counter = Counter()
    texts: Counter = Counter()
    for run in range(1, RUNS + 1):
        results = race(run)
        print(f"\nПрогон {run}:")
        for n, code, detail, event_id in results:
            print(f"  заявка {n}: {code} {detail}")
            codes[code] += 1
            if code == 409:
                texts[detail.split(":")[0]] += 1
        for n, code, _, event_id in results:
            if code == 201:
                httpx.delete(f"{BASE}/api/events/{event_id}", timeout=30)

    print("\nИтого по кодам:", dict(codes))
    print("Тексты 409:")
    for text, count in texts.items():
        print(f"  {count}x {text}")


if __name__ == "__main__":
    main()
