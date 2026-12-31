"""The legacy telecom comparison endpoint has been retired in V4."""
import json
from http.server import BaseHTTPRequestHandler

from _fastapi_proxy import proxy_if_configured


class handler(BaseHTTPRequestHandler):
    def _retired(self):
        body = json.dumps({"status": "retired", "error": "Use /api/intelligence with a documented V4 task."}).encode("utf-8")
        self.send_response(410)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not proxy_if_configured(self):
            self._retired()

    def do_POST(self):
        if not proxy_if_configured(self):
            self._retired()
