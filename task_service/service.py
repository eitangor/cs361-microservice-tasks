from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from task_service import datastore
from task_service.validation import parse_iso_8601, validate_create, validate_filters


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def create_task(payload):
    errors=validate_create(payload)
    if errors:
        return 400, _error(errors)
    now=utc_now()
    task={
        "task_id": str(uuid4()),
        "title": payload["title"].strip(),
        "description": payload.get("description", ""),
        "due_date": payload.get("due_date"),
        "assignee": payload.get("assignee"),
        "status": payload.get("status", "not_started"),
        "priority": payload.get("priority", "medium"),
        "created_at": now,
        "updated_at": now,
    }
    datastore.add_task(task)
    return 201, task


def retrieve_tasks(filters):
    errors=validate_filters(filters)
    if errors:
        return 400, _error(errors)
    tasks=[task for task in datastore.list_tasks() if _matches(task,filters)]
    return 200, {"tasks":tasks,"count":len(tasks)}


def _matches(task, filters):
    for field in ("status","assignee","priority"):
        if field in filters and task.get(field)!=filters[field]:
            return False
    due=task.get("due_date")
    if "due_before" in filters:
        if due is None or parse_iso_8601(due)>=parse_iso_8601(filters["due_before"]): return False
    if "due_after" in filters:
        if due is None or parse_iso_8601(due)<=parse_iso_8601(filters["due_after"]): return False
    return True


def _error(errors):
    first=errors[0]
    return {"error":"validation_error","message":first["message"],"field":first["field"],"details":errors}
