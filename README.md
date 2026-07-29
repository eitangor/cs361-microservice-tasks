# Task Microservice

A generic REST microservice that creates, retrieves, filters, and tracks tasks for client applications. It uses only the Python standard library, so no package installation is required.

## Work split

**Eitan:** project structure, task model, datastore, validation, `POST /tasks`, `GET /tasks`, filtering, and tests.

**Stephen:** `PATCH /tasks/{task_id}`, update tests, and the demonstration video.

## Run

```bash
python app.py
```

The service runs at `http://127.0.0.1:8003`.

## Test

```bash
python -m unittest discover -s tests -v
```

## Task model

Client fields:

- `title` — required non-empty string
- `description` — optional string
- `due_date` — optional ISO 8601 date/time or `null`
- `assignee` — optional string or `null`
- `status` — `not_started`, `in_progress`, or `completed`
- `priority` — `low`, `medium`, or `high`

Generated fields:

- `task_id`
- `created_at`
- `updated_at`

## Endpoints implemented

### `POST /tasks`

Example request:

```json
{
  "title": "Complete math homework",
  "description": "Complete problems 1-20",
  "due_date": "2026-07-25T17:00:00Z",
  "assignee": "Cao",
  "status": "in_progress",
  "priority": "high"
}
```

Returns `201 Created` and the stored task. Invalid input returns `400 Bad Request` with structured JSON and does not create a task.

Example response:

```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Complete math homework",
  "description": "Complete problems 1-20",
  "due_date": "2026-07-25T17:00:00Z",
  "assignee": "Cao",
  "status": "in_progress",
  "priority": "high",
  "created_at": "2026-07-29T12:30:41Z",
  "updated_at": "2026-07-29T12:30:41Z"
}
```

### `GET /tasks`

Returns all tasks or filters by:

- `status`
- `assignee`
- `priority`
- `due_before`
- `due_after`

Multiple filters use AND behavior.

Example:

```text
GET /tasks?status=in_progress&assignee=Cao&priority=high
```

Response format:

```json
{
  "tasks": [],
  "count": 0
}
```

### `PATCH /tasks/{task_id}`

```text
PATCH /tasks/{task_id}
```

Updates one or more client fields on an existing task. Fields omitted from the
request remain unchanged.

Example request:

```json
{
  "status": "completed",
  "priority": "low"
}
```

Returns `200 OK` and the updated task. Invalid input, including attempts to
change `task_id`, `created_at`, or `updated_at`, returns `400 Bad Request`
without modifying the task. An unknown task ID returns `404 Not Found`.

Example response:

```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Complete math homework",
  "description": "Complete problems 1-20",
  "due_date": "2026-07-25T17:00:00Z",
  "assignee": "Cao",
  "status": "completed",
  "priority": "low",
  "created_at": "2026-07-29T12:30:41Z",
  "updated_at": "2026-07-29T13:10:52Z"
}
```

## UML Sequence Diagram

```mermaid
sequenceDiagram
    participant Client
    participant TaskService
    participant Datastore

    Client->>TaskService: POST /tasks (JSON)
    TaskService->>TaskService: Validate request
    TaskService->>Datastore: Store task
    Datastore-->>TaskService: Task stored
    TaskService-->>Client: 201 Created + Task JSON

    Client->>TaskService: GET /tasks?status=in_progress
    TaskService->>Datastore: Retrieve matching tasks
    Datastore-->>TaskService: Task list
    TaskService-->>Client: 200 OK + Tasks JSON

    Client->>TaskService: PATCH /tasks/{task_id}
    TaskService->>TaskService: Validate update
    TaskService->>Datastore: Replace task
    Datastore-->>TaskService: Updated task
    TaskService-->>Client: 200 OK + Updated Task JSON
```
