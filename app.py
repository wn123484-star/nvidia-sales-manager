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
import urllib.request
from contextlib import contextmanager
from email.message import EmailMessage
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parent
CATALOG_PRICES = {
    'headphones': 590000, 'keyboard': 890000, 'mouse': 249000, 'speaker': 450000,
    'bag': 320000, 'watch': 1290000, 'bottle': 189000, 'shoe': 650000,
    'headphones-2': 790000, 'keyboard-2': 590000, 'mouse-2': 399000,
    'speaker-2': 290000, 'bag-2': 450000, 'watch-2': 890000,
    'bottle-2': 159000, 'shoe-2': 720000, 'headphones-3': 1090000,
    'headphones-4': 690000, 'headphones-5': 199000, 'headphones-6': 490000,
    'headphones-7': 850000, 'keyboard-3': 1090000, 'keyboard-4': 349000,
    'keyboard-5': 690000, 'keyboard-6': 790000, 'keyboard-7': 1290000,
    'mouse-3': 590000, 'mouse-4': 299000, 'mouse-5': 499000, 'mouse-6': 390000,
    'mouse-7': 179000, 'speaker-3': 790000, 'speaker-4': 550000,
    'speaker-5': 320000, 'speaker-6': 1190000, 'speaker-7': 690000,
    'bag-3': 590000, 'bag-4': 690000, 'bag-5': 290000, 'bag-6': 790000,
    'bag-7': 420000, 'watch-3': 1790000, 'watch-4': 1490000,
    'watch-5': 990000, 'watch-6': 1890000, 'watch-7': 890000,
    'bottle-3': 290000, 'bottle-4': 220000, 'bottle-5': 249000,
    'bottle-6': 320000, 'bottle-7': 169000, 'shoe-3': 890000,
    'shoe-4': 590000, 'shoe-5': 750000, 'shoe-6': 690000, 'shoe-7': 820000,
}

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
                CREATE TABLE IF NOT EXISTS carts (
                    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                    items TEXT NOT NULL DEFAULT '[]');
                CREATE TABLE IF NOT EXISTS favorites (
                    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                    items TEXT NOT NULL DEFAULT '[]');
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                    items TEXT NOT NULL, total INTEGER NOT NULL, payment_method TEXT NOT NULL,
                    status TEXT NOT NULL, created_at REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS balance_adjustments (
                    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                    amount INTEGER NOT NULL, reason TEXT NOT NULL, created_at REAL NOT NULL);
            ''')
            columns = {column['name'] for column in db.execute('PRAGMA table_info(users)')}
            if 'balance' not in columns:
                db.execute('ALTER TABLE users ADD COLUMN balance INTEGER NOT NULL DEFAULT 0')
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

    def send_code(self, email, code, purpose='xác minh tài khoản'):
        try:
            self.send(email, code, purpose)
        except TypeError:
            self.send(email, code)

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
            self.send_code(email, code)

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
            self.send_code(user['email'], code)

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

    def request_password_reset(self, email):
        email = email.strip().lower()
        if not re.fullmatch(r'[a-z0-9][a-z0-9._+\-]*@gmail\.com', email) or len(email) > 254:
            raise ValueError('Vui lòng nhập địa chỉ Gmail hợp lệ.')
        with self.db() as db:
            user = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
            if not user:
                raise ValueError('Gmail chưa được đăng ký trong hệ thống.')
            if not user['verified']:
                raise ValueError('Bạn cần xác minh Gmail trước khi đặt lại mật khẩu.')
            code = f'{secrets.randbelow(1000000):06}'
            db.execute('UPDATE users SET code=?,code_expires=?,sent_at=?,attempts=0 WHERE id=?',
                       (digest(code), time.time()+600, time.time(), user['id']))
            self.send_code(email, code, 'đặt lại mật khẩu')

    def reset_password(self, email, code, password):
        email = email.strip().lower()
        code = code.strip()
        if not re.fullmatch(r'[a-z0-9][a-z0-9._+\-]*@gmail\.com', email) or len(email) > 254:
            raise ValueError('Vui lòng nhập địa chỉ Gmail hợp lệ.')
        if not isinstance(password, str):
            raise ValueError('Mật khẩu mới không hợp lệ.')
        if not 8 <= len(password) <= 128:
            raise ValueError('Mật khẩu phải từ 8 đến 128 ký tự.')
        if not (re.search(r'[A-Z]', password) and re.search(r'[a-z]', password)
                and re.search(r'[0-9]', password) and any(character in string.punctuation for character in password)):
            raise ValueError('Mật khẩu phải có chữ hoa, chữ thường, số và ký tự đặc biệt (ví dụ: !, @, #).')
        with self.db() as db:
            user = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
            if not user:
                raise ValueError('Tài khoản không tồn tại.')
            if not user['verified']:
                raise ValueError('Bạn cần xác minh Gmail trước khi đặt lại mật khẩu.')
            if not user['code'] or user['code_expires'] is None or user['code_expires'] < time.time() or user['attempts'] >= 5:
                raise ValueError('Mã đặt lại mật khẩu không hợp lệ hoặc hết hạn. Hãy gửi lại mã mới.')
            if not hmac.compare_digest(user['code'], digest(code)):
                db.execute('UPDATE users SET attempts=attempts+1 WHERE id=?', (user['id'],))
                raise ValueError('Mã đặt lại mật khẩu không đúng.')
            salt = secrets.token_hex(16)
            hashed = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
            db.execute('UPDATE users SET password=?, salt=?, code=NULL, code_expires=NULL, attempts=0 WHERE id=?',
                       (hashed, salt, user['id']))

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
            user = db.execute('SELECT u.name,u.email,u.username,u.balance FROM users u JOIN sessions s ON u.id=s.user_id WHERE s.token=? AND s.expires>?',
                              (digest(token), time.time())).fetchone()
            return dict(user) if user else None

    def admin_users(self):
        with self.db() as db:
            return [dict(user) for user in db.execute(
                'SELECT id,name,email,username,balance FROM users ORDER BY id DESC')]

    def adjust_balance(self, identifier, amount, reason):
        if (not isinstance(identifier, str) or not identifier.strip()
                or not isinstance(amount, int) or isinstance(amount, bool)
                or amount == 0 or abs(amount) > 1000000000):
            raise ValueError('Thông tin điều chỉnh số dư không hợp lệ.')
        reason = reason.strip() if isinstance(reason, str) else ''
        if not 1 <= len(reason) <= 200:
            raise ValueError('Lý do điều chỉnh cần từ 1 đến 200 ký tự.')
        with self.db() as db:
            user = db.execute('SELECT id,balance FROM users WHERE email=? OR username=? COLLATE NOCASE',
                              (identifier.strip().lower(), identifier.strip())).fetchone()
            if not user:
                raise ValueError('Không tìm thấy tài khoản.')
            balance = user['balance'] + amount
            if balance < 0:
                raise ValueError('Số dư không thể nhỏ hơn 0.')
            db.execute('UPDATE users SET balance=? WHERE id=?', (balance, user['id']))
            db.execute('INSERT INTO balance_adjustments(user_id,amount,reason,created_at) VALUES(?,?,?,?)',
                       (user['id'], amount, reason, time.time()))
            return balance

    def checkout(self, token, method):
        statuses = {'wallet': 'paid', 'bank_transfer': 'pending_transfer',
                    'qr': 'pending_transfer', 'cod': 'pending_cod'}
        if method not in statuses:
            raise ValueError('Phương thức thanh toán không hợp lệ.')
        with self.db() as db:
            session = db.execute('SELECT user_id FROM sessions WHERE token=? AND expires>?',
                                 (digest(token), time.time())).fetchone()
            if not session:
                return None
            user_id = session['user_id']
            cart_row = db.execute('SELECT items FROM carts WHERE user_id=?', (user_id,)).fetchone()
            items = json.loads(cart_row['items']) if cart_row else []
            if not items:
                raise ValueError('Giỏ hàng đang trống.')
            total = 0
            for item in items:
                price = CATALOG_PRICES.get(item.get('key'))
                if price is None or not isinstance(item.get('quantity'), int):
                    raise ValueError('Sản phẩm trong giỏ hàng không còn hợp lệ.')
                if re.sub(r'\D', '', item.get('price', '')) != str(price):
                    raise ValueError('Giá sản phẩm đã thay đổi. Hãy tải lại trang và cập nhật giỏ hàng.')
                total += price * item['quantity']
                if total > 1000000000000:
                    raise ValueError('Tổng đơn hàng vượt giới hạn cho phép.')
            user = db.execute('SELECT balance FROM users WHERE id=?', (user_id,)).fetchone()
            if method == 'wallet' and user['balance'] < total:
                raise ValueError(f'Số dư ví không đủ. Cần nạp thêm {total-user["balance"]:,} đ.')
            if method == 'wallet':
                db.execute('UPDATE users SET balance=balance-? WHERE id=?', (total, user_id))
            cursor = db.execute(
                'INSERT INTO orders(user_id,items,total,payment_method,status,created_at) VALUES(?,?,?,?,?,?)',
                (user_id, json.dumps(items, ensure_ascii=False), total, method, statuses[method], time.time()))
            db.execute('DELETE FROM carts WHERE user_id=?', (user_id,))
            order = {'order_id': cursor.lastrowid, 'total': total,
                     'balance': user['balance'] - total if method == 'wallet' else user['balance'],
                     'payment_method': method, 'status': statuses[method]}
            if method in ('bank_transfer', 'qr'):
                bank_id = os.environ.get('NVIDIA_BANK_ID', '').strip()
                bank_account = os.environ.get('NVIDIA_BANK_ACCOUNT', '').strip()
                if bank_id and bank_account:
                    transfer_note = f'NVIDIA {cursor.lastrowid}'
                    order['payment'] = {
                        'bank_id': bank_id, 'account': bank_account,
                        'bank_name': os.environ.get('NVIDIA_BANK_NAME', '').strip(),
                        'transfer_note': transfer_note,
                        'qr_url': f'https://img.vietqr.io/image/{quote(bank_id)}-{quote(bank_account)}-compact2.png?amount={total}&addInfo={quote(transfer_note)}',
                    }
            return order

    def get_orders(self, token):
        with self.db() as db:
            session = db.execute('SELECT user_id FROM sessions WHERE token=? AND expires>? ',
                                 (digest(token), time.time())).fetchone()
            if not session:
                return None
            return [dict(order) for order in db.execute(
                'SELECT id,items,total,payment_method,status,created_at FROM orders WHERE user_id=? ORDER BY id DESC',
                (session['user_id'],))]

    def logout(self, token):
        with self.db() as db:
            db.execute('DELETE FROM sessions WHERE token=?', (digest(token),))

    def get_cart(self, token):
        with self.db() as db:
            row = db.execute('''SELECT c.items FROM sessions s
                LEFT JOIN carts c ON c.user_id=s.user_id
                WHERE s.token=? AND s.expires>?''', (digest(token), time.time())).fetchone()
            if not row:
                return None
            items = json.loads(row['items']) if row['items'] else []
            if not isinstance(items, list):
                raise ValueError('Dữ liệu giỏ hàng không hợp lệ.')
            return items

    def save_cart(self, token, items):
        if not isinstance(items, list) or len(items) > 100:
            raise ValueError('Giỏ hàng không hợp lệ.')
        keys = set()
        for item in items:
            if (not isinstance(item, dict)
                    or not isinstance(item.get('key'), str) or not 1 <= len(item['key']) <= 80
                    or not isinstance(item.get('name'), str) or not 1 <= len(item['name']) <= 200
                    or not isinstance(item.get('price'), str) or not 1 <= len(item['price']) <= 40
                    or not isinstance(item.get('quantity'), int) or isinstance(item['quantity'], bool)
                    or not 1 <= item['quantity'] <= 9007199254740991
                    or item['key'] in keys):
                raise ValueError('Dữ liệu sản phẩm trong giỏ hàng không hợp lệ.')
            keys.add(item['key'])
        with self.db() as db:
            session = db.execute('SELECT user_id FROM sessions WHERE token=? AND expires>?',
                                 (digest(token), time.time())).fetchone()
            if not session:
                return False
            db.execute('''INSERT INTO carts(user_id,items) VALUES(?,?)
                ON CONFLICT(user_id) DO UPDATE SET items=excluded.items''',
                       (session['user_id'], json.dumps(items, ensure_ascii=False)))
            return True

    def get_favorites(self, token):
        with self.db() as db:
            row = db.execute('''SELECT f.items FROM sessions s
                LEFT JOIN favorites f ON f.user_id=s.user_id
                WHERE s.token=? AND s.expires>?''', (digest(token), time.time())).fetchone()
            if not row:
                return None
            items = json.loads(row['items']) if row['items'] else []
            if not isinstance(items, list):
                raise ValueError('Dữ liệu yêu thích không hợp lệ.')
            return items

    def save_favorites(self, token, items):
        if not isinstance(items, list) or len(items) > 100:
            raise ValueError('Danh sách yêu thích không hợp lệ.')
        keys = set()
        for item in items:
            if (not isinstance(item, dict) or set(item) != {'key', 'name', 'price'}
                    or not isinstance(item['key'], str) or not 1 <= len(item['key']) <= 80
                    or not isinstance(item['name'], str) or not 1 <= len(item['name']) <= 200
                    or not isinstance(item['price'], str) or not 1 <= len(item['price']) <= 40
                    or item['key'] in keys):
                raise ValueError('Sản phẩm trong danh sách yêu thích không hợp lệ.')
            keys.add(item['key'])
        with self.db() as db:
            session = db.execute('SELECT user_id FROM sessions WHERE token=? AND expires>?',
                                 (digest(token), time.time())).fetchone()
            if not session:
                return False
            db.execute('''INSERT INTO favorites(user_id,items) VALUES(?,?)
                ON CONFLICT(user_id) DO UPDATE SET items=excluded.items''',
                       (session['user_id'], json.dumps(items, ensure_ascii=False)))
            return True

def load_config():
    path = ROOT / 'config.json'
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}


def get_openai_settings():
    config = load_config()
    api_key = (os.environ.get('OPENAI_API_KEY') or config.get('openai_api_key') or '').strip()
    base_url = (os.environ.get('OPENAI_BASE_URL') or config.get('openai_base_url') or 'https://api.openai.com/v1').rstrip('/')
    model = (os.environ.get('OPENAI_MODEL') or config.get('openai_model') or 'gpt-4o-mini').strip()
    return api_key, base_url, model


def call_openai(question):
    api_key, base_url, model = get_openai_settings()
    if not api_key:
        raise ValueError('Chưa cấu hình OpenAI API key.')

    payload = {
        'model': model,
        'messages': [
            {'role': 'system', 'content': 'Bạn là trợ lý hỗ trợ khách hàng của Nvidia. Trả lời ngắn gọn, rõ ràng và chuyên nghiệp bằng tiếng Việt.'},
            {'role': 'user', 'content': question},
        ],
        'temperature': 0.5,
        'max_tokens': 300,
    }
    request = urllib.request.Request(
        f'{base_url}/chat/completions',
        data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            result = json.loads(response.read().decode('utf-8'))
    except Exception as exc:
        raise RuntimeError(f'Không thể gọi OpenAI: {exc}') from exc

    choices = result.get('choices') or []
    if not choices:
        raise ValueError('OpenAI không trả về nội dung hợp lệ.')
    message = choices[0].get('message') or {}
    content = message.get('content') or ''
    if not isinstance(content, str) or not content.strip():
        raise ValueError('OpenAI trả về nội dung rỗng.')
    return content.strip()


def chatbot_reply(message):
    if not isinstance(message, str):
        raise ValueError('Tin nhắn không hợp lệ.')
    text = ' '.join(message.strip().split())
    if not text:
        raise ValueError('Vui lòng nhập câu hỏi của bạn.')

    api_key, _, _ = get_openai_settings()
    if api_key:
        try:
            return call_openai(text)
        except Exception:
            pass

    lowered = text.lower()
    if any(keyword in lowered for keyword in ('giao hàng', 'ship', 'vận chuyển', 'nhận hàng', 'thời gian giao')):
        return 'Thời gian giao hàng thường từ 2–5 ngày làm việc tùy khu vực. Nếu đơn hàng trên 10 sản phẩm hoặc cần giao gấp, vui lòng liên hệ bộ phận hỗ trợ để được ưu tiên.'
    if any(keyword in lowered for keyword in ('đổi trả', 'hoàn trả', 'bảo hành', 'chính sách', 'trả hàng')):
        return 'Chúng tôi hỗ trợ đổi trả/hoàn trả trong 7 ngày nếu sản phẩm còn nguyên tem, hộp và không bị hỏng do người dùng. Bảo hành theo chính sách của từng sản phẩm, bạn có thể xem thêm trong mục Chính sách.'
    if any(keyword in lowered for keyword in ('đăng nhập', 'tài khoản', 'mật khẩu', 'quên mật khẩu', 'không login')):
        return 'Nếu không đăng nhập được, hãy kiểm tra lại username/Gmail và mật khẩu, hoặc gửi lại mã xác minh tài khoản. Nếu vẫn lỗi, hãy nhắn lại cho tôi để chúng tôi hướng dẫn từng bước.'
    if any(keyword in lowered for keyword in ('mua', 'đặt hàng', 'giá', 'sản phẩm', 'product', 'đặt mua')):
        return 'Bạn có thể chọn sản phẩm, kiểm tra giá và thêm vào giỏ hàng ngay trên website. Nếu cần, tôi có thể gợi ý theo nhu cầu như gaming, đồ họa, máy trạm hoặc workstation.'
    if any(keyword in lowered for keyword in ('thanh toán', 'momo', 'zalopay', 'visa', 'cod', 'pay')):
        return 'Các phương thức thanh toán hỗ trợ gồm MoMo, ZaloPay, Visa/MasterCard, COD và chuyển khoản. Vui lòng chọn phương thức phù hợp ở bước thanh toán.'
    if any(keyword in lowered for keyword in ('liên hệ', 'hotline', 'số điện thoại', 'email', 'hỗ trợ')):
        return 'Bạn có thể liên hệ hotline 1900 xxxx hoặc email hotro@nvidia.example để được hỗ trợ trực tiếp.'
    return 'Mình là trợ lý hỗ trợ khách hàng của Nvidia. Tôi có thể giúp bạn về sản phẩm, giá, thanh toán, giao hàng, đổi trả hoặc tài khoản. Hãy cho tôi biết câu hỏi cụ thể để tôi hỗ trợ nhanh hơn.'


def send_email(email, code, purpose='xác minh tài khoản'):
    config = load_config()
    sender = os.environ.get('SMTP_USER') or config.get('gmail', '')
    password = os.environ.get('SMTP_PASSWORD') or config.get('app_password', '')
    if not sender or not password:
        raise ValueError('Chưa cấu hình Gmail gửi thư. Xem hướng dẫn trong README.md.')
    message = EmailMessage()
    label = 'xác minh tài khoản' if purpose == 'xác minh tài khoản' else 'đặt lại mật khẩu'
    message['Subject'] = f'Nvidia – Mã {label}'
    message['From'], message['To'] = sender, email
    message.set_content(f'Mã {label} của bạn: {code}\nMã có hiệu lực trong 10 phút.\nNếu bạn không yêu cầu thao tác này, hãy bỏ qua email này.')
    smtp = None
    try:
        try:
            smtp = smtplib.SMTP_SSL('smtp.gmail.com', 465, local_hostname='localhost',
                                    context=ssl.create_default_context(), timeout=20)
            print('SMTP: connected on port 465', flush=True)
            smtp.login(sender, password.replace(' ', ''))
        except (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, OSError, ssl.SSLError):
            if smtp is not None:
                smtp.close()
            print('SMTP: port 465 unavailable; trying STARTTLS on port 587', flush=True)
            smtp = smtplib.SMTP('smtp.gmail.com', 587, local_hostname='localhost', timeout=20)
            smtp.ehlo()
            smtp.starttls(context=ssl.create_default_context())
            smtp.ehlo()
            smtp.login(sender, password.replace(' ', ''))
        print('SMTP: authenticated', flush=True)
        smtp.send_message(message)
        print('SMTP: email accepted', flush=True)
    finally:
        if smtp is not None:
            try:
                smtp.quit()
            except (OSError, smtplib.SMTPException):
                smtp.close()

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
        self.send_header('X-App-Version', 'auth-tunnel-12')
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
        if path == '/api/orders':
            orders = self.server.auth.get_orders(self.token())
            if orders is None:
                return self.respond(401, {'error': 'Vui lòng đăng nhập để xem đơn hàng.'})
            return self.respond(200, {'orders': orders})
        if path == '/api/cart':
            cart = self.server.auth.get_cart(self.token())
            if cart is None:
                return self.respond(401, {'error': 'Vui lòng đăng nhập để xem giỏ hàng.'})
            return self.respond(200, {'cart': cart})
        if path == '/api/favorites':
            favorites = self.server.auth.get_favorites(self.token())
            if favorites is None:
                return self.respond(401, {'error': 'Vui lòng đăng nhập để xem sản phẩm yêu thích.'})
            return self.respond(200, {'favorites': favorites})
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
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' https://img.vietqr.io; frame-ancestors 'none'; form-action 'self'")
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
            max_length = 32768 if self.path in ('/api/favorites', '/api/admin/users') else 4096
            if not 0 < length <= max_length:
                raise ValueError('Yêu cầu không hợp lệ.')
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError('Thông tin không hợp lệ.')
            if self.path in ('/api/cart', '/api/favorites'):
                field = 'cart' if self.path == '/api/cart' else 'favorites'
                if set(data) != {field} or not isinstance(data[field], list):
                    raise ValueError('Dữ liệu không hợp lệ.')
            elif self.path == '/api/checkout':
                if set(data) != {'method'} or not isinstance(data['method'], str):
                    raise ValueError('Thông tin thanh toán không hợp lệ.')
            elif self.path == '/api/admin/users':
                if set(data) != {'admin_key'} or not isinstance(data['admin_key'], str):
                    raise ValueError('Thông tin quản trị không hợp lệ.')
            elif self.path == '/api/admin/adjust':
                if (set(data) != {'admin_key', 'identifier', 'amount', 'reason'}
                        or not isinstance(data['admin_key'], str)
                        or not isinstance(data['identifier'], str)
                        or not isinstance(data['amount'], int) or isinstance(data['amount'], bool)
                        or not isinstance(data['reason'], str)):
                    raise ValueError('Thông tin điều chỉnh không hợp lệ.')
            elif self.path == '/api/chatbot':
                if set(data) != {'message'} or not isinstance(data['message'], str):
                    raise ValueError('Tin nhắn không hợp lệ.')
            elif self.path not in ('/api/admin/users', '/api/admin/adjust') and any(not isinstance(v, str) for v in data.values()):
                raise ValueError('Thông tin không hợp lệ.')
            now = time.time()
            if self.path not in ('/api/cart', '/api/favorites'):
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
            elif self.path == '/api/forgot-password':
                auth.request_password_reset(data.get('email',''))
                message = 'Mã đặt lại mật khẩu đã được gửi đến Gmail.'
            elif self.path == '/api/reset-password':
                auth.reset_password(data.get('email',''), data.get('code',''), data.get('password',''))
                message = 'Mật khẩu đã được đặt lại thành công.'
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
            elif self.path == '/api/cart':
                if not auth.save_cart(self.token(), data['cart']):
                    return self.respond(401, {'error': 'Vui lòng đăng nhập để lưu giỏ hàng.'})
                message = 'Giỏ hàng đã được lưu.'
            elif self.path == '/api/checkout':
                order = auth.checkout(self.token(), data['method'])
                if order is None:
                    return self.respond(401, {'error': 'Vui lòng đăng nhập để thanh toán.'})
                return self.respond(200, {'message': 'Đã tạo đơn hàng.', 'order': order})
            elif self.path in ('/api/admin/users', '/api/admin/adjust'):
                admin_key = os.environ.get('NVIDIA_ADMIN_KEY', '')
                provided_key = data['admin_key']
                if not admin_key or not hmac.compare_digest(provided_key, admin_key):
                    return self.respond(403, {'error': 'Khóa quản trị không hợp lệ hoặc chưa được cấu hình.'})
                if self.path == '/api/admin/users':
                    return self.respond(200, {'users': auth.admin_users()})
                balance = auth.adjust_balance(data['identifier'], data['amount'], data['reason'])
                return self.respond(200, {'message': 'Đã cập nhật số dư.', 'balance': balance})
            elif self.path == '/api/favorites':
                if not auth.save_favorites(self.token(), data['favorites']):
                    return self.respond(401, {'error': 'Vui lòng đăng nhập để lưu sản phẩm yêu thích.'})
                message = 'Danh sách yêu thích đã được lưu.'
            elif self.path == '/api/chatbot':
                if not auth.current(self.token()):
                    return self.respond(401, {'error': 'Vui lòng đăng nhập.'})
                message = chatbot_reply(data['message'])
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
