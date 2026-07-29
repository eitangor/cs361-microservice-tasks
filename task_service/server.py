from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from task_service.service import create_task, retrieve_tasks, update_task


class TaskRequestHandler(BaseHTTPRequestHandler):
    server_version = "TaskMicroservice/1.0"

    def do_GET(self):
        parsed=urlparse(self.path)
        if parsed.path=="/health":
            self._send(200,{"status":"ok"})
            return
        if parsed.path=="/tasks":
            filters={key: values[-1] for key,values in parse_qs(parsed.query,keep_blank_values=True).items()}
            status,body=retrieve_tasks(filters)
            self._send(status,body)
            return
        self._send(404,{"error":"not_found","message":"Endpoint not found."})

    def do_POST(self):
        parsed=urlparse(self.path)
        if parsed.path!="/tasks":
            self._send(404,{"error":"not_found","message":"Endpoint not found."})
            return
        payload=self._read_json()
        status,body=create_task(payload)
        self._send(status,body)

    def do_PATCH(self):
        parsed=urlparse(self.path)
        prefix="/tasks/"
        if not parsed.path.startswith(prefix):
            self._send(404,{"error":"not_found","message":"Endpoint not found."})
            return
        task_id=parsed.path[len(prefix):]
        if not task_id or "/" in task_id:
            self._send(404,{"error":"not_found","message":"Endpoint not found."})
            return
        payload=self._read_json()
        status,body=update_task(task_id,payload)
        self._send(status,body)

    def _read_json(self):
        try:
            length=int(self.headers.get("Content-Length","0"))
            raw=self.rfile.read(length)
            return json.loads(raw.decode("utf-8"))
        except (ValueError,UnicodeDecodeError,json.JSONDecodeError):
            return None

    def _send(self,status,body):
        encoded=json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        return


def make_server(host="127.0.0.1",port=8003):
    return ThreadingHTTPServer((host,port),TaskRequestHandler)


def run(host="127.0.0.1",port=8003):
    server=make_server(host,port)
    print(f"Task Microservice running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
