import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from task_service import datastore
from task_service.server import make_server


class HttpTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        datastore.configure(Path(self.temp.name)/"tasks.json")
        self.server=make_server("127.0.0.1",0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.base=f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(); self.temp.cleanup()

    def request(self,method,path,payload=None):
        data=None if payload is None else json.dumps(payload).encode()
        req=Request(self.base+path,data=data,method=method,headers={"Content-Type":"application/json"})
        try:
            with urlopen(req) as response:
                return response.status,json.loads(response.read())
        except HTTPError as error:
            with error:
                return error.code,json.loads(error.read())

    def test_post_then_get(self):
        status,task=self.request("POST","/tasks",{"title":"Homework","status":"in_progress"})
        self.assertEqual(status,201)
        self.assertIn("task_id",task)
        status,data=self.request("GET","/tasks?status=in_progress")
        self.assertEqual(status,200)
        self.assertEqual(data["count"],1)

    def test_bad_request_is_json(self):
        status,error=self.request("POST","/tasks",{"priority":"high"})
        self.assertEqual(status,400)
        self.assertEqual(error["error"],"validation_error")

    def test_patch_task(self):
        _,task=self.request("POST","/tasks",{"title":"Homework","priority":"low"})

        status,updated=self.request(
            "PATCH",
            f"/tasks/{task['task_id']}",
            {"status":"completed"},
        )

        self.assertEqual(status,200)
        self.assertEqual(updated["status"],"completed")
        self.assertEqual(updated["title"],"Homework")
        self.assertEqual(updated["priority"],"low")

        _,data=self.request("GET","/tasks?status=completed")
        self.assertEqual(data["tasks"],[updated])

    def test_patch_rejects_invalid_update(self):
        _,task=self.request("POST","/tasks",{"title":"Homework"})

        status,error=self.request(
            "PATCH",
            f"/tasks/{task['task_id']}",
            {"created_at":"2000-01-01T00:00:00Z"},
        )

        self.assertEqual(status,400)
        self.assertEqual(error["field"],"created_at")

    def test_patch_unknown_task(self):
        status,error=self.request(
            "PATCH",
            "/tasks/missing-task",
            {"status":"completed"},
        )
        self.assertEqual(status,404)
        self.assertEqual(error["error"],"not_found")


if __name__ == "__main__":
    unittest.main()
