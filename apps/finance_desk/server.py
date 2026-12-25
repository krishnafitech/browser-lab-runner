"""A small web service around desk.py. Standard library only.

python server.py            starts on http://127.0.0.1:8000
curl -d '{"question": "When is a taxi paid?"}' http://127.0.0.1:8000/ask
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(os.environ.get("DESK_DATA", HERE.parents[1] / "data"))   # desk.py opens company/...

import desk  # noqa: E402

LARGEST = 10_000   # bytes in a request


class Printer(list):
    """The log: one line of JSON for each request."""

    def append(self, entry):
        print(json.dumps(entry), flush=True)


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, out):
        body = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply(200, {"status": "up"}) if self.path == "/health" else self.reply(404, {"error": "Not found."})

    def do_POST(self):
        if self.path != "/ask":
            return self.reply(404, {"error": "Not found."})
        size = self.headers.get("Content-Length", "")
        if not size.isdigit() or int(size) > LARGEST:
            self.close_connection = True
            return self.reply(413, {"error": "The request is too large."})
        self.reply(*desk.handle(self.rfile.read(int(size)), Printer()))

    def log_message(self, *args):
        pass   # the log line of desk.handle is enough


def serve(host="127.0.0.1", port=8000):
    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    server = serve(os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8000")))
    print("Listening on", server.server_address, flush=True)
    server.serve_forever()
