import json
import secrets
import threading
import webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from server.routes import handle

ROOT = Path(__file__).resolve().parents[1]
TOKEN = secrets.token_urlsafe(32)

class Handler(BaseHTTPRequestHandler):

    def log_message(self, *args):
        pass

    def send(self, body, typ, status=200):
        self.send_response(status)
        self.send_header('Content-Type', typ)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def valid(self):
        return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'

    def do_GET(self):
        if not self.valid():
            return self.send(b'Forbidden', 'text/plain', 403)
        files = {'/': ('index.html', 'text/html; charset=utf-8'), '/style.css': ('css/style.css', 'text/css'), '/themes.css': ('css/themes.css', 'text/css'), '/app.js': ('js/app.js', 'application/javascript'), '/theme.js': ('js/theme.js', 'application/javascript'), '/profiles.js': ('js/profiles.js', 'application/javascript'), '/detection.js': ('js/detection.js', 'application/javascript'), '/conversion.js': ('js/conversion.js', 'application/javascript')}
        if self.path not in files:
            return self.send(b'Not found', 'text/plain', 404)
        name, typ = files[self.path]
        raw = (ROOT / 'static' / name).read_bytes().replace(b'__TOKEN__', TOKEN.encode())
        self.send(raw, typ)

    def do_POST(self):
        if not self.valid() or self.path != '/api' or self.headers.get('X-DataMask-Token') != TOKEN or (self.headers.get('Origin') != f'http://127.0.0.1:{self.server.server_port}'):
            return self.send(b'Forbidden', 'text/plain', 403)
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if not 0 < n < 60 * 1024 * 1024:
                raise ValueError('Pyyntö liian suuri.')
            result = handle(json.loads(self.rfile.read(n)))
            status = 200
        except Exception as e:
            result = {'error': str(e) if isinstance(e, ValueError) else 'Tiedoston käsittely epäonnistui.'}
            status = 400
        self.send(json.dumps(result, ensure_ascii=False).encode(), 'application/json; charset=utf-8', status)


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    url = f'http://127.0.0.1:{server.server_port}/'
    print('DataMask:', url, '\nSulje palvelin Ctrl+C.')
    threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
