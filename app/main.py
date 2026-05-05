import os
import time
import json
import random
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

START_TIME = time.time()
MODE = os.environ.get("MODE", "stable")
VERSION = os.environ.get("APP_VERSION", "1.0.0")
PORT = int(os.environ.get("APP_PORT", "3000"))

chaos_config = {"mode": None}
chaos_lock = threading.Lock()

# Track error rate state across requests
request_counter = {"count": 0}


class Handler(BaseHTTPRequestHandler):
    def _apply_chaos_pre(self):
        """Apply chaos effects before handling. Returns True to continue, False to send 500."""
        with chaos_lock:
            cfg = dict(chaos_config)

        if cfg["mode"] == "slow":
            time.sleep(cfg.get("duration", 1))
        elif cfg["mode"] == "error":
            rate = cfg.get("rate", 0.5)
            if random.random() < rate:
                return False
        return True

    def do_GET(self):
        if self.path == "/healthz":
            self._handle_healthz()
            return

        if MODE == "canary" and not self._apply_chaos_pre():
            self._send_json(500, {"error": "Chaos-induced error", "code": 500})
            return

        if self.path == "/":
            self._handle_root()
        else:
            self._send_json(404, {"error": "Not found", "code": 404})

    def do_POST(self):
        if self.path == "/chaos":
            if MODE != "canary":
                self._send_json(403, {"error": "Chaos endpoint only available in canary mode", "code": 403})
                return
            self._handle_chaos()
        else:
            self._send_json(404, {"error": "Not found", "code": 404})

    def _handle_root(self):
        self._send_json(200, {
            "message": f"Welcome to SwiftDeploy! Running in {MODE} mode.",
            "mode": MODE,
            "version": VERSION,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })

    def _handle_healthz(self):
        self._send_json(200, {
            "status": "ok",
            "uptime": round(time.time() - START_TIME, 2),
        })

    def _handle_chaos(self):
        cl = self.headers.get("Content-Length")
        te = self.headers.get("Transfer-Encoding", "")

        if cl is not None:
            raw = self.rfile.read(int(cl))
        elif "chunked" in te.lower():
            # Manually decode chunked body (Python stdlib doesn't do this for us)
            chunks = []
            while True:
                size_line = self.rfile.readline().strip()
                if not size_line:
                    continue
                chunk_size = int(size_line, 16)
                if chunk_size == 0:
                    break
                chunks.append(self.rfile.read(chunk_size))
                self.rfile.read(2)  # consume trailing CRLF
            raw = b"".join(chunks)
        else:
            raw = b""

        body_str = raw.decode("utf-8", errors="replace").strip()
        if not body_str:
            self._send_json(400, {"error": "Request body is empty", "code": 400})
            return

        try:
            data = json.loads(body_str)
        except json.JSONDecodeError as exc:
            self._send_json(400, {"error": f"Invalid JSON: {exc}", "code": 400})
            return

        chaos_mode = data.get("mode")
        with chaos_lock:
            if chaos_mode == "recover":
                chaos_config.clear()
                chaos_config["mode"] = None
            else:
                chaos_config.clear()
                chaos_config.update(data)

        self._send_json(200, {"status": "chaos updated", "config": data})

    def _send_json(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if MODE == "canary":
            self.send_header("X-Mode", "canary")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass  # suppress default stderr logging


if __name__ == "__main__":
    print(f"Starting SwiftDeploy API on port {PORT} in {MODE} mode (v{VERSION})", flush=True)
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    server.serve_forever()