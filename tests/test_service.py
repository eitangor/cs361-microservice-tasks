import tempfile
import unittest
from pathlib import Path

from task_service import datastore
from task_service.service import create_task, retrieve_tasks, update_task


class TaskServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        datastore.configure(Path(self.temp.name)/"tasks.json")

    def tearDown(self):
        self.temp.cleanup()

    def create(self, **changes):
        payload={"title":"Default","due_date":"2026-07-25T17:00:00Z","assignee":"Cao","status":"in_progress","priority":"high"}
        payload.update(changes)
        status,task=create_task(payload)
        self.assertEqual(status,201)
        return task

    def test_create_minimal_task(self):
        status,task=create_task({"title":"Read chapter"})
        self.assertEqual(status,201)
        self.assertEqual(task["status"],"not_started")
        self.assertEqual(task["priority"],"medium")
        self.assertTrue(task["task_id"])

    def test_invalid_create_does_not_store_task(self):
        status,error=create_task({"status":"in_progress"})
        self.assertEqual(status,400)
        self.assertEqual(error["field"],"title")
        self.assertEqual(retrieve_tasks({})[1]["count"],0)

    def test_retrieve_and_filter(self):
        self.create(title="Match")
        self.create(title="Wrong status",status="completed")
        self.create(title="Wrong assignee",assignee="Gor")
        status,data=retrieve_tasks({"status":"in_progress","assignee":"Cao","priority":"high"})
        self.assertEqual(status,200)
        self.assertEqual(data["count"],1)
        self.assertEqual(data["tasks"][0]["title"],"Match")

    def test_empty_result(self):
        self.create(status="completed")
        status,data=retrieve_tasks({"status":"not_started"})
        self.assertEqual(status,200)
        self.assertEqual(data,{"tasks":[],"count":0})

    def test_date_filters(self):
        self.create(title="Earlier",due_date="2026-07-20T17:00:00Z")
        self.create(title="Later",due_date="2026-08-01T17:00:00Z")
        before=retrieve_tasks({"due_before":"2026-07-31T23:59:59Z"})[1]
        after=retrieve_tasks({"due_after":"2026-07-31T23:59:59Z"})[1]
        self.assertEqual(before["tasks"][0]["title"],"Earlier")
        self.assertEqual(after["tasks"][0]["title"],"Later")

    def test_invalid_filters(self):
        status,error=retrieve_tasks({"course":"CS361"})
        self.assertEqual(status,400)
        self.assertEqual(error["field"],"course")

    def test_update_task_preserves_omitted_fields(self):
        original=self.create(title="Original",description="Keep me")

        status,updated=update_task(
            original["task_id"],
            {"title":"  Revised  ","status":"completed"},
        )

        self.assertEqual(status,200)
        self.assertEqual(updated["title"],"Revised")
        self.assertEqual(updated["status"],"completed")
        self.assertEqual(updated["description"],"Keep me")
        self.assertEqual(updated["created_at"],original["created_at"])
        self.assertNotEqual(updated["updated_at"],original["updated_at"])
        self.assertEqual(datastore.get_task(original["task_id"]),updated)

    def test_update_task_can_clear_nullable_fields(self):
        original=self.create()

        status,updated=update_task(
            original["task_id"],
            {"due_date":None,"assignee":None},
        )

        self.assertEqual(status,200)
        self.assertIsNone(updated["due_date"])
        self.assertIsNone(updated["assignee"])

    def test_invalid_update_is_atomic(self):
        original=self.create()

        status,error=update_task(
            original["task_id"],
            {"status":"done","priority":"urgent"},
        )

        self.assertEqual(status,400)
        self.assertEqual(error["error"],"validation_error")
        self.assertEqual(len(error["details"]),2)
        self.assertEqual(datastore.get_task(original["task_id"]),original)

    def test_update_rejects_protected_and_unknown_fields(self):
        original=self.create()

        status,error=update_task(
            original["task_id"],
            {"task_id":"replacement","course":"CS361"},
        )

        self.assertEqual(status,400)
        self.assertEqual(
            {detail["field"] for detail in error["details"]},
            {"task_id","course"},
        )
        self.assertEqual(datastore.get_task(original["task_id"]),original)

    def test_update_rejects_empty_body(self):
        original=self.create()
        status,error=update_task(original["task_id"],{})
        self.assertEqual(status,400)
        self.assertEqual(error["field"],"body")

    def test_update_unknown_task(self):
        status,error=update_task("missing-task",{"status":"completed"})
        self.assertEqual(status,404)
        self.assertEqual(error["error"],"not_found")


if __name__ == "__main__":
    unittest.main()
