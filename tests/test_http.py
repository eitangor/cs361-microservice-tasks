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


if __name__ == "__main__":
    unittest.main()
