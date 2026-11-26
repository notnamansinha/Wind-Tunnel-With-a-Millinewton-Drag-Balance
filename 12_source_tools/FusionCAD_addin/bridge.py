"""Loopback transport. This module must never call Fusion APIs."""
import hmac
import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class BridgeServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, token, wake_main_thread, timeout=60):
        super().__init__(("127.0.0.1", 0), Handler)
        self.token = token
        self.wake = wake_main_thread
        self.timeout = timeout
        self.jobs = {}
        self.lock = threading.Lock()

    def execute(self, job_id, dispatch):
        # Called only by Fusion's main-thread custom event handler.
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or job["cancelled"]:
                return
            if time.monotonic() > job["deadline"]:
                job["result"] = {"error": "Request expired before execution. No change was made."}
                job["done"].set()
                return
            job["started"] = True
        try:
            result = dispatch(job["method"], job["args"])
        except Exception as exc:
            result = {"error": str(exc)}
        with self.lock:
            job["result"] = result
            job["done"].set()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def reply(self, status, data):
        payload = json.dumps(data, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        if self.path != "/call":
            return self.reply(404, {"error": "Unknown path"})
        # Disallow browser callers and alternate Host names as defense in depth.
        if self.headers.get("Origin") or self.headers.get("Host") != "127.0.0.1:%d" % self.server.server_port:
            return self.reply(403, {"error": "Only local non-browser clients are supported"})
        if not hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + self.server.token):
            return self.reply(401, {"error": "Invalid bridge token. Restart the FusionCAD add-in."})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                raise ValueError("Request must be 1 to 16384 bytes")
            request = json.loads(self.rfile.read(size))
            if not isinstance(request, dict) or not isinstance(request.get("method"), str) or not isinstance(request.get("args"), dict):
                raise ValueError("Expected method string and args object")
        except (ValueError, TimeoutError) as exc:
            return self.reply(400, {"error": str(exc)})
        job_id = uuid.uuid4().hex
        job = {"method": request["method"], "args": request["args"], "done": threading.Event(),
               "started": False, "cancelled": False, "deadline": time.monotonic() + self.server.timeout}
        with self.server.lock:
            if len(self.server.jobs) >= 16:
                return self.reply(429, {"error": "Fusion bridge is busy"})
            self.server.jobs[job_id] = job
        try:
            self.server.wake(job_id)
            finished = job["done"].wait(self.server.timeout)
            with self.server.lock:
                if not finished:
                    job["cancelled"] = True
                    message = ("Operation started but its result is unknown. Inspect the design before retrying."
                               if job["started"] else "Fusion was busy; request cancelled before execution. No change was made.")
                    result, status = {"error": message}, 504
                else:
                    result = job["result"]
                    status = 400 if "error" in result else 200
            return self.reply(status, result)
        except Exception as exc:
            return self.reply(500, {"error": str(exc)})
        finally:
            with self.server.lock:
                self.server.jobs.pop(job_id, None)
