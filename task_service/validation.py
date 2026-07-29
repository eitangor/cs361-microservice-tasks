from __future__ import annotations

from datetime import datetime
from typing import Any


ALLOWED_STATUSES = {"not_started", "in_progress", "completed"}
ALLOWED_PRIORITIES = {"low", "medium", "high"}
CLIENT_FIELDS = {"title", "description", "due_date", "assignee", "status", "priority"}
PROTECTED_FIELDS = {"task_id", "created_at", "updated_at"}


def parse_iso_8601(value: str) -> datetime:
    candidate = value[:-1] + "+00:00" if value.endswith("Z") else value
    return datetime.fromisoformat(candidate)


def is_iso_8601(value: str) -> bool:
    try:
        parse_iso_8601(value)
        return True
    except (TypeError, ValueError):
        return False


def validate_create(payload: Any) -> list[dict[str, str]]:
    if not isinstance(payload, dict):
        return [{"field": "body", "message": "The request body must be a JSON object."}]
    errors=[]
    for field in sorted(set(payload)-CLIENT_FIELDS):
        errors.append({"field": field, "message": f"Field '{field}' is not allowed."})
    title=payload.get("title")
    if title is None:
        errors.append({"field":"title","message":"The 'title' field is required."})
    elif not isinstance(title,str) or not title.strip():
        errors.append({"field":"title","message":"The 'title' field must be a non-empty string."})
    if "description" in payload and not isinstance(payload["description"],str):
        errors.append({"field":"description","message":"The 'description' field must be a string."})
    if "assignee" in payload and payload["assignee"] is not None and not isinstance(payload["assignee"],str):
        errors.append({"field":"assignee","message":"The 'assignee' field must be a string or null."})
    due=payload.get("due_date")
    if due is not None and not is_iso_8601(due):
        errors.append({"field":"due_date","message":"The 'due_date' field must use ISO 8601 format."})
    status=payload.get("status")
    if status is not None and status not in ALLOWED_STATUSES:
        errors.append({"field":"status","message":"The 'status' field is invalid."})
    priority=payload.get("priority")
    if priority is not None and priority not in ALLOWED_PRIORITIES:
        errors.append({"field":"priority","message":"The 'priority' field is invalid."})
    return errors


def validate_update(payload: Any) -> list[dict[str, str]]:
    if not isinstance(payload, dict):
        return [{"field": "body", "message": "The request body must be a JSON object"}]
    if not payload:
        return [{"field": "body", "message": "At least one field must be provided"}]

    errors=[]
    for field in sorted(set(payload) & PROTECTED_FIELDS):
        errors.append({"field":field,"message":f"Field '{field}' cannot be updated"})
    for field in sorted(set(payload) - CLIENT_FIELDS - PROTECTED_FIELDS):
        errors.append({"field":field,"message":f"Field '{field}' is not allowed"})

    if "title" in payload:
        title=payload["title"]
        if not isinstance(title,str) or not title.strip():
            errors.append({"field":"title","message":"The 'title' field must be a non-empty string"})
    if "description" in payload and not isinstance(payload["description"],str):
        errors.append({"field":"description","message":"The 'description' field must be a string."})
    if "assignee" in payload and payload["assignee"] is not None and not isinstance(payload["assignee"],str):
        errors.append({"field":"assignee","message":"The 'assignee' field must be a string or null"})
    if "due_date" in payload:
        due=payload["due_date"]
        if due is not None and not is_iso_8601(due):
            errors.append({"field":"due_date","message":"The 'due_date' field must use ISO 8601 format"})
    if "status" in payload and payload["status"] not in ALLOWED_STATUSES:
        errors.append({"field":"status","message":"The 'status' field is invalid"})
    if "priority" in payload and payload["priority"] not in ALLOWED_PRIORITIES:
        errors.append({"field":"priority","message":"The 'priority' field is invalid"})
    return errors


def validate_filters(filters: dict[str,str]) -> list[dict[str,str]]:
    errors=[]
    supported={"status","assignee","priority","due_before","due_after"}
    for field in sorted(set(filters)-supported):
        errors.append({"field":field,"message":f"Filter '{field}' is not supported"})
    if "status" in filters and filters["status"] not in ALLOWED_STATUSES:
        errors.append({"field":"status","message":"The 'status' filter is invalid"})
    if "priority" in filters and filters["priority"] not in ALLOWED_PRIORITIES:
        errors.append({"field":"priority","message":"The 'priority' filter is invalid"})
    for field in ("due_before","due_after"):
        if field in filters and not is_iso_8601(filters[field]):
            errors.append({"field":field,"message":f"The '{field}' filter must use ISO 8601 format"})
    return errors
