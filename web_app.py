"""Browser interface for MiniC (local or hosted demo). Python standard library only."""
import argparse
import json
import os
import socket
import threading
import subprocess
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAX_SOURCE = 16000
MAX_BODY = 100000
# Bound the number of concurrent compiler workers on small cloud instances.
WORKER_SLOTS = threading.BoundedSemaphore(2)
FILES = {'/': ('index.html', 'text/html'),
         '/style.css': ('style.css', 'text/css'),
         '/app.js': ('app.js', 'text/javascript')}


def compile_request(source, execute):
    if not isinstance(source, str) or not source.strip():
        return {'ok': False, 'error': 'Enter MiniC source code.', 'phases': {}}
    if len(source) > MAX_SOURCE:
        return {'ok': False, 'error': 'Source exceeds 16,000 characters.', 'phases': {}}
    try:
        proc = subprocess.run([sys.executable, str(ROOT / 'web_worker.py')],
                              input=json.dumps({'source': source, 'execute': execute}),
                              text=True, encoding='utf-8', capture_output=True, timeout=5)
        return json.loads(proc.stdout) if proc.returncode == 0 else {
            'ok': False, 'error': 'Compiler worker stopped unexpectedly.', 'phases': {}}
    except subprocess.TimeoutExpired:
        return {'ok': False, 'error': 'Execution timed out (5 seconds).', 'phases': {}}
    except (OSError, ValueError):
        return {'ok': False, 'error': 'Compiler worker could not respond.', 'phases': {}}


class Handler(BaseHTTPRequestHandler):
    timeout = 10  # Socket idle timeout for slow or incomplete requests.

    def send_data(self, status, data, mime):
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def reply(self, status, data):
        self.send_data(status, json.dumps(data).encode('utf-8'), 'application/json')

    def do_GET(self):
        if self.path == '/healthz':
            self.reply(200, {'status': 'ok'})
        elif self.path in FILES:
            name, mime = FILES[self.path]
            self.send_data(200, (ROOT / 'web' / name).read_bytes(), mime)
        elif self.path == '/api/examples':
            names = ('demo', 'recursion', 'error', 'multiple_syntax_errors')
            self.reply(200, {n: (ROOT / 'examples' / (n + '.mc')).read_text(encoding='utf-8') for n in names})
        else:
            self.reply(404, {'error': 'Not found'})

    def do_POST(self):
        if self.path != '/api/compile':
            self.reply(404, {'error': 'Not found'})
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= MAX_BODY or self.headers.get_content_type() != 'application/json':
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or not isinstance(data.get('execute', True), bool):
                raise ValueError()
        except (ValueError, UnicodeError, socket.timeout):
            self.reply(400, {'ok': False, 'error': 'Invalid JSON request.', 'phases': {}})
            return
        if not WORKER_SLOTS.acquire(blocking=False):
            self.reply(503, {'ok': False, 'error': 'Compiler busy. Try again shortly.', 'phases': {}})
            return
        try:
            result = compile_request(data.get('source'), data.get('execute', True))
        finally:
            WORKER_SLOTS.release()
        self.reply(200, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=int(os.environ.get('PORT', '8000')))
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        url = 'http://' + args.host + ':' + str(server.server_port)
        print('MiniC Studio: ' + url, flush=True)
        print('Press Ctrl+C to stop.', flush=True)
        if not args.no_browser and args.host == '127.0.0.1':
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
