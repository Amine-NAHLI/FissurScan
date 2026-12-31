"""Shared local JSONL outbox with a cross-process lock (F12)."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Callable
from uuid import UUID, uuid4

from filelock import FileLock


def _lock(path: Path) -> FileLock:
    path.parent.mkdir(parents=True, exist_ok=True)
    return FileLock(str(path) + ".lock", timeout=30)


def event_id(value: Any) -> str:
    try:
        return str(UUID(str(value)))
    except (TypeError, ValueError, AttributeError):
        return str(uuid4())


def _replace_lines(path: Path, lines: list[str]) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + ("\n" if lines else ""))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def append_event(event: dict[str, Any], path: Path) -> None:
    observation = event.get("observation")
    if isinstance(observation, dict):
        event = {
            **event,
            "observation": {
                **observation,
                "outbox_event_id": event_id(observation.get("outbox_event_id")),
            },
        }
    with _lock(path):
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")


def status(path: Path) -> dict[str, Any]:
    with _lock(path):
        if not path.is_file():
            return {"pending": 0, "invalid": 0, "ouvrage_ids": []}
        lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    invalid = 0
    ouvrage_ids: list[str] = []
    for line in lines:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            invalid += 1
            continue
        observation = event.get("observation") if isinstance(event, dict) else None
        if not isinstance(observation, dict):
            invalid += 1
        elif observation.get("ouvrage_id"):
            ouvrage_ids.append(str(observation["ouvrage_id"]))
    return {"pending": len(lines), "invalid": invalid, "ouvrage_ids": ouvrage_ids}


def replay(
    path: Path,
    persist: Callable[[dict[str, Any]], dict[str, Any]],
) -> dict[str, int]:
    """Keep the lock through persistence and replacement so appends cannot be lost."""
    with _lock(path):
        if not path.is_file():
            return {"replayed": 0, "remaining": 0}
        lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        prepared: list[str] = []
        for line in lines:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                prepared.append(line)
                continue
            observation = event.get("observation") if isinstance(event, dict) else None
            if not isinstance(observation, dict):
                prepared.append(line)
                continue
            stable_id = event_id(observation.get("outbox_event_id"))
            if stable_id == observation.get("outbox_event_id"):
                prepared.append(line)
            else:
                event["observation"] = {**observation, "outbox_event_id": stable_id}
                prepared.append(json.dumps(event, ensure_ascii=False))
        if prepared != lines:
            # Persist legacy event IDs before any database commit. A later retry
            # will then reuse the same ID even after a process crash.
            _replace_lines(path, prepared)
        remaining: list[str] = []
        replayed = 0
        for line in prepared:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                remaining.append(line)
                continue
            observation = event.get("observation") if isinstance(event, dict) else None
            if not isinstance(observation, dict):
                remaining.append(line)
                continue
            result = persist(observation)
            if result.get("ok"):
                replayed += 1
            else:
                remaining.append(line)

        _replace_lines(path, remaining)
        return {"replayed": replayed, "remaining": len(remaining)}
