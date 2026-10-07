import hashlib
import hmac
import json
import os
import re
import secrets
import smtplib
import sqlite3
import ssl
import string
import time
from contextlib import contextmanager
from email.message import EmailMessage
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

class Auth:
    def __init__(self, path, send):
        self.path, self.send = path, send
        with self.db() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL, salt TEXT NOT NULL, verified INTEGER DEFAULT 0,
                    code TEXT, code_expires REAL, sent_at REAL, attempts INTEGER DEFAULT 0);
                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY, user_id INTEGER REFERENCES users(id), expires REAL);
            ''')
            columns = {column['name'] for column in db.execute('PRAGMA table_info(users)')}
            if 'username' not in columns:
                db.execute('ALTER TABLE users ADD COLUMN username TEXT COLLATE NOCASE')
            db.execute('CREATE UNIQUE INDEX IF NOT EXISTS users_username_unique ON users(username COLLATE NOCASE)')

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=20)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def register(self, name, email, password, username):
        name, email = name.strip(), email.strip().lower()
        username = username.strip().lower()
        if not 1 <= len(name) <= 80:
            raise ValueError('Họ tên phải từ 1 đến 80 ký tự.')
        if not re.fullmatch(r'[a-z0-9][a-z0-9._+\-]*@gmail\.com', email) or len(email) > 254:
            raise ValueError('Vui lòng sử dụng địa chỉ @gmail.com hợp lệ.')
        if not 8 <= len(password) <= 128:
            raise ValueError('Mật khẩu phải từ 8 đến 128 ký tự.')
        if not (re.search(r'[A-Z]', password) and re.search(r'[a-z]', password)
                and re.search(r'[0-9]', password) and any(character in string.punctuation for character in password)):
            raise ValueError('Mật khẩu phải có chữ hoa, chữ thường, số và ký tự đặc biệt (ví dụ: !, @, #).')
        if not re.fullmatch(r'[a-z0-9][a-z0-9._]{2,29}', username):
            raise ValueError('Username cần 3–30 ký tự: chữ không dấu, số, dấu chấm hoặc gạch dưới; bắt đầu bằng chữ hoặc số.')
        with self.db() as db:
            if db.execute('SELECT id FROM users WHERE email=?', (email,)).fetchone():
                raise ValueError('Gmail đã được đăng ký. Hãy đăng nhập hoặc gửi lại mã xác minh.')
            if db.execute('SELECT id FROM users WHERE username=? COLLATE NOCASE', (username,)).fetchone():
                raise ValueError('Username đã được sử dụng. Hãy chọn tên khác.')
            salt = secrets.token_hex(16)
            hashed = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
            code = f'{secrets.randbelow(1000000):06}'
            try:
                db.execute('INSERT INTO users(name,email,password,salt,code,code_expires,sent_at,username) VALUES(?,?,?,?,?,?,?,?)',
                           (name, email, hashed, salt, digest(code), time.time()+600, time.time(), username))
            except sqlite3.IntegrityError as exc:
                raise ValueError('Gmail hoặc username đã được đăng ký.') from exc
            self.send(email, code)

    def resend(self, email):
        with self.db() as db:
            user = db.execute('SELECT * FROM users WHERE email=?', (email.strip().lower(),)).fetchone()
            if not user or user['verified']:
                raise ValueError('Tài khoản không chờ xác minh.')
            if time.time()-user['sent_at'] < 60:
                raise ValueError('Vui lòng chờ 60 giây trước khi gửi lại mã.')
            code = f'{secrets.randbelow(1000000):06}'
            db.execute('UPDATE users SET code=?,code_expires=?,sent_at=?,attempts=0 WHERE id=?',
                       (digest(code), time.time()+600, time.time(), user['id']))
            self.send(user['email'], code)

    def verify(self, email, code):
        error = None
        with self.db() as db:
            user = db.execute('SELECT * FROM users WHERE email=?', (email.strip().lower(),)).fetchone()
            if not user or user['verified'] or user['code_expires'] < time.time() or user['attempts'] >= 5:
                error = 'Mã không hợp lệ hoặc hết hạn. Hãy yêu cầu mã mới.'
            elif not hmac.compare_digest(user['code'], digest(code.strip())):
                db.execute('UPDATE users SET attempts=attempts+1 WHERE id=?', (user['id'],))
                error = 'Mã xác minh không đúng.'
            else:
                db.execute('UPDATE users SET verified=1,code=NULL WHERE id=?', (user['id'],))
        if error:
            raise ValueError(error)

    def login(self, identifier, password):
        identifier = identifier.strip().lower()
        with self.db() as db:
            if '@' in identifier:
                user = db.execute('SELECT * FROM users WHERE email=?', (identifier,)).fetchone()
            else:
                user = db.execute('SELECT * FROM users WHERE username=? COLLATE NOCASE', (identifier,)).fetchone()
            salt = bytes.fromhex(user['salt']) if user else bytes(16)
            hashed = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1).hex()
            if not user or not hmac.compare_digest(user['password'], hashed):
                raise ValueError('Username/Gmail hoặc mật khẩu không đúng.')
            if not user['verified']:
                raise ValueError('Bạn cần xác minh Gmail trước khi đăng nhập.')
            token = secrets.token_urlsafe(32)
            db.execute('DELETE FROM sessions WHERE expires<?', (time.time(),))
            db.execute('INSERT INTO sessions VALUES(?,?,?)', (digest(token), user['id'], time.time()+30*86400))
            return token

    def current(self, token):
        with self.db() as db:
            user = db.execute('SELECT u.name,u.email,u.username FROM users u JOIN sessions s ON u.id=s.user_id WHERE s.token=? AND s.expires>?',
                              (digest(token), time.time())).fetchone()
            return dict(user) if user else None

    def logout(self, token):
        with self.db() as db:
            db.execute('DELETE FROM sessions WHERE token=?', (digest(token),))

def load_config():
    path = ROOT / 'config.json'
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}

def send_email(email, code):
    config = load_config()
    sender = os.environ.get('SMTP_USER') or config.get('gmail', '')
    password = os.environ.get('SMTP_PASSWORD') or config.get('app_password', '')
    if not sender or not password:
        raise ValueError('Chưa cấu hình Gmail gửi thư. Xem hướng dẫn trong README.md.')
    message = EmailMessage()
    message['Subject'] = 'Nvidia – Mã xác minh tài khoản'
    message['From'], message['To'] = sender, email
    message.set_content(f'Mã xác minh của bạn: {code}\nMã có hiệu lực trong 10 phút.\nNếu bạn không đăng ký, hãy bỏ qua email này.')
    with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=ssl.create_default_context(), timeout=20) as smtp:
        print('SMTP: connected', flush=True)
        smtp.login(sender, password.replace(' ', ''))
        print('SMTP: authenticated', flush=True)
        smtp.send_message(message)
        print('SMTP: email accepted', flush=True)

def mail_error(exc):
    if isinstance(exc, PermissionError):
        return 'Tiến trình máy chủ bị chặn kết nối mạng. Hãy chạy start.ps1 từ PowerShell trên máy của bạn.'
    if isinstance(exc, smtplib.SMTPAuthenticationError):
        return 'Gmail từ chối đăng nhập. Kiểm tra địa chỉ Gmail gửi thư và mật khẩu ứng dụng của đúng tài khoản đó.'
    if isinstance(exc, smtplib.SMTPServerDisconnected):
        return 'Máy chủ Gmail ngắt kết nối khi gửi thư. Kiểm tra Gmail gửi thư, mật khẩu ứng dụng; thử tắt VPN hoặc đổi mạng rồi đăng ký lại.'
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return 'Kết nối Gmail bị gián đoạn hoặc quá thời gian. Kiểm tra mạng và thử lại.'
    if isinstance(exc, ssl.SSLError):
        return 'Không thiết lập được kết nối TLS đến Gmail. Kiểm tra ngày giờ máy tính và phần mềm kiểm tra HTTPS.'
    return 'Không gửi được email. Kiểm tra cấu hình Gmail và kết nối mạng.'

class Handler(BaseHTTPRequestHandler):
    def tunnel_request(self):
        host = self.headers.get('Host', '').lower()
        return (self.client_address[0] == '127.0.0.1'
                and self.headers.get('X-Forwarded-Proto', '').lower() == 'https'
                and re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*\.trycloudflare\.com', host) is not None)

    def allowed_origin(self):
        origin = self.headers.get('Origin')
        local = {self.server.origin, f'http://127.0.0.1:{self.server.server_port}',
                 'http://127.0.0.1:5500', 'http://localhost:5500'}
        if not origin or origin in local:
            return True
        return self.tunnel_request() and origin == 'https://' + self.headers['Host'].lower()

    def respond(self, status, data, cookie=None):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-App-Version', 'auth-tunnel-11')
        self.send_header('X-Content-Type-Options', 'nosniff')
        if cookie:
            self.send_header('Set-Cookie', cookie)
        self.end_headers()
        self.wfile.write(body)

    def token(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get('Cookie', ''))
            return cookie['session'].value if 'session' in cookie else ''
        except Exception:
            return ''

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/api/me':
            return self.respond(200, {'user': self.server.auth.current(self.token())})
        files = {'/': ('index.html', 'text/html'),
                 '/index.html': ('index.html', 'text/html'),
                 '/login.html': ('login.html', 'text/html'),
                 '/register.html': ('register.html', 'text/html'),
                 '/account.html': ('account.html', 'text/html'),
                 '/product-detail.html': ('product-detail.html', 'text/html'),
                 '/components/header.html': ('components/header.html', 'text/html'),
                 '/components/footer.html': ('components/footer.html', 'text/html'),
                 '/css/global.css': ('css/global.css', 'text/css'),
                 '/css/home.css': ('css/home.css', 'text/css'),
                 '/css/auth.css': ('css/auth.css', 'text/css'),
                 '/css/product.css': ('css/product.css', 'text/css'),
                 '/js/main.js': ('js/main.js', 'text/javascript'),
                 '/js/home.js': ('js/home.js', 'text/javascript'),
                 '/js/auth.js': ('js/auth.js', 'text/javascript'),
                 '/js/product-detail.js': ('js/product-detail.js', 'text/javascript'),
                 '/assets/catalog.png': ('assets/catalog.png', 'image/png'),
                 '/assets/reference.png': ('assets/reference.png', 'image/png')}
        if path not in files:
            return self.respond(404, {'error': 'Không tìm thấy trang.'})
        filename, mime = files[path]
        body = (ROOT / 'public' / filename).read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', mime if mime.startswith('image/') else mime+'; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if not self.allowed_origin():
            # Consume a small declared body before closing, avoiding Windows TCP resets.
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if 0 < length <= 4096:
                    self.connection.settimeout(2)
                    self.rfile.read(length)
            except (ValueError, OSError):
                pass
            return self.respond(403, {'error': 'Nguồn yêu cầu không hợp lệ.'})
        if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            return self.respond(415, {'error': 'Yêu cầu phải là JSON.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 4096:
                raise ValueError('Yêu cầu không hợp lệ.')
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict) or any(not isinstance(v, str) for v in data.values()):
                raise ValueError('Thông tin không hợp lệ.')
            now = time.time()
            key = self.client_address[0]
            recent = [t for t in self.server.limits.get(key, []) if t > now-60]
            self.server.limits[key] = recent
            if len(recent) >= 15:
                return self.respond(429, {'error': 'Quá nhiều yêu cầu. Vui lòng thử lại sau một phút.'})
            recent.append(now)
            auth = self.server.auth
            cookie = None
            if self.path == '/api/register':
                auth.register(data.get('name',''), data.get('email',''), data.get('password',''), data.get('username',''))
                message = 'Mã xác minh đã được gửi đến Gmail. Kiểm tra cả thư rác.'
            elif self.path == '/api/verify':
                auth.verify(data.get('email',''), data.get('code',''))
                message = 'Xác minh thành công. Bạn có thể đăng nhập.'
            elif self.path == '/api/resend':
                auth.resend(data.get('email',''))
                message = 'Đã gửi lại mã xác minh.'
            elif self.path == '/api/login':
                token = auth.login(data.get('identifier', data.get('email','')), data.get('password',''))
                cookie = f'session={token}; HttpOnly; SameSite=Lax; Path=/; Max-Age=2592000'
                if self.server.origin.startswith('https://') or self.tunnel_request():
                    cookie += '; Secure'
                message = 'Đăng nhập thành công.'
            elif self.path == '/api/logout':
                auth.logout(self.token())
                cookie = 'session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0'
                if self.tunnel_request():
                    cookie += '; Secure'
                message = 'Đã đăng xuất.'
            else:
                return self.respond(404, {'error': 'Không tìm thấy chức năng.'})
            self.respond(200, {'message': message}, cookie)
        except (ValueError, KeyError) as exc:
            self.respond(400, {'error': str(exc)})
        except (OSError, smtplib.SMTPException) as exc:
            print(f'SMTP failure: {type(exc).__name__}; smtp_code={getattr(exc, "smtp_code", None)}; errno={getattr(exc, "errno", None)}', flush=True)
            self.respond(503, {'error': mail_error(exc)})

class LocalServer(ThreadingHTTPServer):
    allow_reuse_address = False

def make_server(port=8000, auth=None):
    server = LocalServer(('127.0.0.1', port), Handler)
    server.auth = auth or Auth(ROOT / 'data' / 'accounts.sqlite3', send_email)
    server.origin = f'http://localhost:{server.server_port}'
    server.limits = {}
    return server

if __name__ == '__main__':
    (ROOT / 'data').mkdir(exist_ok=True)
    server = make_server(int(os.environ.get('PORT', '8000')))
    print(f'Website: {server.origin}', flush=True)
    server.serve_forever()
