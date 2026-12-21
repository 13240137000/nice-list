#!/usr/bin/env python3
"""stub_idp.py — 60104 上提供 /.well-known/jwks (lab_keys/jwks.json)。评委离线复现用。"""
import http.server
import json
from pathlib import Path

JWKS = json.loads((Path(__file__).with_name("lab_keys") / "jwks.json").read_bytes())


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        if self.path in ("/.well-known/jwks", "/.well-known/jwks.json"):
            body = json.dumps(JWKS).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *a):  # quiet
        pass


if __name__ == "__main__":
    http.server.HTTPServer(("127.0.0.1", 60104), H).serve_forever()
