"""Fixture server for the bench: serves pages, records what the page reports.

GET /p/<page>.html  the fixture
GET /log?p=<page>&e=<token>  the page appends a token to that page's state
GET /state  JSON of everything reported so far
GET /reset?p=<page>  clears one page's state
"""
import json
import pathlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PAGES = pathlib.Path(__file__).with_name('pages')
STATE: dict[str, list[str]] = {}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype='application/json'):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header('content-type', ctype)
        self.send_header('content-length', str(len(b)))
        self.send_header('cache-control', 'no-store')
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == '/log':
            page = q.get('p', [''])[0]
            ev = q.get('e', [''])[0]
            STATE.setdefault(page, []).append(ev)
            return self._send(200, '{}')
        if u.path == '/reset':
            STATE.pop(q.get('p', [''])[0], None)
            return self._send(200, '{}')
        if u.path == '/state':
            return self._send(200, json.dumps(STATE))
        if u.path.startswith('/p/'):
            f = PAGES / u.path[3:]
            if f.is_file() and f.suffix == '.html':
                return self._send(200, f.read_bytes(), 'text/html; charset=utf-8')
        self._send(404, '{"error":"not found"}')


if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', 8798), H).serve_forever()
