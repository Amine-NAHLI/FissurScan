"""F12 outbox must keep an observation appended during replay."""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from threading import Event

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.planning.outbox import append_event, replay, status


def test_append_during_replay_is_not_lost(tmp_path: Path) -> None:
    path = tmp_path / "outbox.jsonl"
    append_event({"observation": {"ouvrage_id": "M3"}}, path)
    replay_started = Event()
    append_started = Event()
    continue_replay = Event()

    def persist(_observation: dict) -> dict:
        replay_started.set()
        assert continue_replay.wait(timeout=5)
        return {"ok": True}

    def append_second() -> None:
        append_started.set()
        append_event({"observation": {"ouvrage_id": "T6"}}, path)

    with ThreadPoolExecutor(max_workers=2) as pool:
        replay_future = pool.submit(replay, path, persist)
        assert replay_started.wait(timeout=5)
        append_future = pool.submit(append_second)
        assert append_started.wait(timeout=5)
        continue_replay.set()
        assert replay_future.result(timeout=10) == {"replayed": 1, "remaining": 0}
        append_future.result(timeout=10)

    assert status(path) == {"pending": 1, "invalid": 0, "ouvrage_ids": ["T6"]}


def test_legacy_event_gets_stable_id_before_database_write(tmp_path: Path) -> None:
    path = tmp_path / "outbox.jsonl"
    path.write_text('{"observation":{"ouvrage_id":"M3"}}\n', encoding="utf-8")
    seen = []

    def persist(observation: dict) -> dict:
        on_disk = json.loads(path.read_text(encoding="utf-8"))
        assert on_disk["observation"]["outbox_event_id"] == observation["outbox_event_id"]
        seen.append(observation["outbox_event_id"])
        return {"ok": False}

    assert replay(path, persist) == {"replayed": 0, "remaining": 1}
    assert replay(path, persist) == {"replayed": 0, "remaining": 1}
    assert seen[0] == seen[1]
