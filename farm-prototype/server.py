"""Run: python server.py --port 8015. Binds to this machine only."""
import argparse
import json
import re
import secrets
from http.cookies import SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from game import Farm, GameError

ROOT = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / 'public'), **kwargs)

    def account(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get('Cookie', ''))
        except Exception:
            pass
        account = cookie.get('farm_demo')
        value = account.value if account else ''
        if not re.fullmatch(r'[a-f0-9]{48}', value):
            value = secrets.token_hex(24)
        return value

    def reply(self, status, payload, account=None):
        data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        if account:
            self.send_header('Set-Cookie', f'farm_demo={account}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if urlparse(self.path).path == '/api/state':
            account = self.account()
            self.reply(200, self.server.farm.state(account), account)
        elif urlparse(self.path).path.startswith('/api/'):
            self.reply(404, {'error': 'Không có API này.'})
        else:
            super().do_GET()

    def do_POST(self):
        if self.path != '/api/action':
            return self.reply(404, {'error': 'Không có API này.'})
        account = self.account()
        try:
            origin = self.headers.get('Origin')
            if origin and origin != f'http://{self.headers.get("Host")}':
                return self.reply(403, {'error': 'Nguồn yêu cầu không hợp lệ.'})
            state = self.server.farm.state(account)
            if not secrets.compare_digest(self.headers.get('X-CSRF-Token', ''), state['csrf']):
                return self.reply(403, {'error': 'Phiên chơi đã thay đổi. Hãy tải lại trang.'})
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 8192:
                return self.reply(400, {'error': 'Yêu cầu không hợp lệ.'})
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                return self.reply(400, {'error': 'Yêu cầu không hợp lệ.'})
            action = body.pop('action', None)
            self.reply(200, self.server.farm.act(account, action, **body), account)
        except (GameError, ValueError, TypeError, UnicodeError) as error:
            self.reply(400, {'error': str(error) if isinstance(error, GameError) else 'Dữ liệu yêu cầu không hợp lệ.'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8015)
    parser.add_argument('--db', default=str(ROOT / 'data' / 'farm.db'))
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    server.farm = Farm(args.db)
    print(f'NVIDIA Farm demo: http://127.0.0.1:{args.port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
