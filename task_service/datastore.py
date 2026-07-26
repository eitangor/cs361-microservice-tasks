from __future__ import annotations

import json
from pathlib import Path
from threading import Lock
from typing import Any


_LOCK = Lock()
_DATASTORE_PATH = Path("data/tasks.json")


def configure(path: str | Path) -> None:
    global _DATASTORE_PATH
    _DATASTORE_PATH = Path(path)


def _read_unlocked() -> list[dict[str, Any]]:
    if not _DATASTORE_PATH.exists():
        return []
    with _DATASTORE_PATH.open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise RuntimeError("Task datastore must contain a JSON array.")
    return data


def _write_unlocked(tasks: list[dict[str, Any]]) -> None:
    _DATASTORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = _DATASTORE_PATH.with_suffix(_DATASTORE_PATH.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as file:
        json.dump(tasks, file, indent=2, ensure_ascii=False)
    temporary.replace(_DATASTORE_PATH)


def list_tasks() -> list[dict[str, Any]]:
    with _LOCK:
        return _read_unlocked()


def add_task(task: dict[str, Any]) -> dict[str, Any]:
    with _LOCK:
        tasks = _read_unlocked()
        tasks.append(task)
        _write_unlocked(tasks)
        return task


def get_task(task_id: str) -> dict[str, Any] | None:
    with _LOCK:
        return next((task for task in _read_unlocked() if task.get("task_id") == task_id), None)


def replace_task(task_id: str, replacement: dict[str, Any]) -> dict[str, Any] | None:
    """Replace one task atomically; provided for Stephen's PATCH endpoint."""
    with _LOCK:
        tasks = _read_unlocked()
        for index, task in enumerate(tasks):
            if task.get("task_id") == task_id:
                tasks[index] = replacement
                _write_unlocked(tasks)
                return replacement
    return None
