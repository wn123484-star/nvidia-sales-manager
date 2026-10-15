import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import app
import threading
import json
import urllib.request
import urllib.error
import http.cookiejar
import smtplib
import sqlite3
import hashlib
from contextlib import closing


class AuthTests(unittest.TestCase):
    def test_live_server_origins_preserve_verified_login_and_cookie_session(self):
        from http.client import HTTPConnection
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            for origin in ('http://127.0.0.1:5500', 'http://localhost:5500'):
                with self.subTest(origin=origin):
                    connection.request('POST', '/api/login',
                        json.dumps({'identifier': 'THEHUAN', 'password': 'Secure123!'}),
                        {'Content-Type': 'application/json', 'Origin': origin})
                    response = connection.getresponse()
                    result = json.loads(response.read())
                    self.assertEqual(response.status, 200, result)
                    cookie = response.getheader('Set-Cookie')
                    self.assertIn('HttpOnly', cookie)
                    self.assertIn('SameSite=Lax', cookie)
                    connection.request('GET', '/api/me', headers={'Cookie': cookie})
                    response = connection.getresponse()
                    self.assertEqual(json.loads(response.read())['user']['username'], 'thehuan')
                    connection.request('POST', '/api/logout', '{}',
                        {'Content-Type': 'application/json', 'Origin': origin, 'Cookie': cookie})
                    response = connection.getresponse()
                    response.read()
                    self.assertEqual(response.status, 200)
                    connection.request('GET', '/api/me', headers={'Cookie': cookie})
                    response = connection.getresponse()
                    self.assertIsNone(json.loads(response.read())['user'])
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_other_local_ports_and_lookalike_origins_cannot_log_out_session(self):
        from http.client import HTTPConnection
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        token = self.auth.login('thehuan', 'Secure123!')
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            # Repeated rejected POSTs must return JSON, without a Windows TCP reset.
            for attempt in range(10):
                for origin in ('http://127.0.0.1:5501', 'http://localhost.evil.example:5500',
                               'https://localhost:5500', 'https://evil.example', 'null'):
                    with self.subTest(attempt=attempt, origin=origin):
                        connection.request('POST', '/api/logout', '{}',
                            {'Content-Type': 'application/json', 'Origin': origin, 'Cookie': 'session=' + token})
                        response = connection.getresponse()
                        result = json.loads(response.read())
                        self.assertEqual(response.status, 403)
                        self.assertIn('Nguồn yêu cầu', result['error'])
                        self.assertIsNotNone(self.auth.current(token))
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_product_detail_query_links_are_public_without_exposing_private_paths(self):
        from http.client import HTTPConnection
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            for path, mime in (
                ('/product-detail.html', 'text/html'),
                ('/product-detail.html?id=headphones', 'text/html'),
                ('/product-detail.html?id=shoe', 'text/html'),
                ('/product-detail.html?id=unknown', 'text/html'),
                ('/js/product-detail.js', 'text/javascript'),
                ('/css/product.css', 'text/css'),
            ):
                with self.subTest(path=path):
                    connection.request('GET', path)
                    response = connection.getresponse()
                    body = response.read()
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.getheader('Content-Type'), mime + '; charset=utf-8')
                    self.assertEqual(response.getheader('X-Content-Type-Options'), 'nosniff')
                    self.assertTrue(body)
            for path in ('/config.json?id=headphones', '/data/accounts.sqlite3?id=shoe',
                         '/components/../config.json?id=headphones'):
                with self.subTest(private_path=path):
                    connection.request('GET', path)
                    response = connection.getresponse()
                    response.read()
                    self.assertEqual(response.status, 404)
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_separate_pages_and_shared_layout_are_public(self):
        from http.client import HTTPConnection
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        pages = {}
        try:
            for path in ('/index.html', '/login.html', '/register.html', '/account.html',
                         '/components/header.html', '/components/footer.html'):
                with self.subTest(path=path):
                    connection.request('GET', path)
                    response = connection.getresponse()
                    pages[path] = response.read().decode('utf-8')
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.getheader('Content-Type'), 'text/html; charset=utf-8')
                    self.assertEqual(response.getheader('Cache-Control'), 'no-store')
            self.assertIn('id="suggested-products"', pages['/index.html'])
            self.assertNotIn('id="login-form"', pages['/index.html'])
            self.assertIn('id="login-form"', pages['/login.html'])
            self.assertNotIn('id="register-form"', pages['/login.html'])
            self.assertIn('id="register-form"', pages['/register.html'])
            self.assertIn('id="verify-form"', pages['/register.html'])
            self.assertNotIn('id="login-form"', pages['/register.html'])
            for path in ('/index.html', '/login.html', '/register.html', '/account.html'):
                self.assertIn('id="site-header"', pages[path])
                self.assertIn('id="site-footer"', pages[path])
                self.assertNotIn('<header class="site-header">', pages[path])
                self.assertNotIn('<footer class="site-footer">', pages[path])
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_sprint_frontend_files_are_served_with_correct_content_types(self):
        from http.client import HTTPConnection
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            for folder, names, mime in (
                ('css', ('global', 'home', 'auth'), 'text/css'),
                ('js', ('main', 'home', 'auth'), 'text/javascript'),
            ):
                for name in names:
                    with self.subTest(file=f'{folder}/{name}.{folder}'):
                        connection.request('GET', f'/{folder}/{name}.{folder}')
                        response = connection.getresponse()
                        body = response.read()
                        self.assertEqual(response.status, 200)
                        self.assertEqual(response.getheader('Content-Type'), mime + '; charset=utf-8')
                        self.assertEqual(response.getheader('X-Content-Type-Options'), 'nosniff')
                        self.assertTrue(body)
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_public_images_are_served_without_exposing_private_files(self):
        from http.client import HTTPConnection
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            for path in ('/assets/catalog.png', '/assets/reference.png'):
                with self.subTest(path=path):
                    connection.request('GET', path)
                    response = connection.getresponse()
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.getheader('Content-Type'), 'image/png')
                    self.assertEqual(response.getheader('X-Content-Type-Options'), 'nosniff')
                    self.assertTrue(response.read().startswith(b'\x89PNG\r\n\x1a\n'))
            for path in ('/config.json', '/data/accounts.sqlite3', '/assets/../config.json', '/assets/%2e%2e/config.json'):
                with self.subTest(path=path):
                    connection.request('GET', path)
                    response = connection.getresponse()
                    self.assertEqual(response.status, 404)
                    response.read()
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_smtp_errors_explain_disconnect_and_auth_failure_without_secrets(self):
        self.assertIn('ngắt kết nối', app.mail_error(smtplib.SMTPServerDisconnected('secret')))
        self.assertIn('mật khẩu ứng dụng', app.mail_error(smtplib.SMTPAuthenticationError(535, b'secret')))
        self.assertNotIn('secret', app.mail_error(smtplib.SMTPAuthenticationError(535, b'secret')))

    def test_send_email_uses_valid_hostname_for_ssl(self):
        from unittest.mock import Mock
        smtp = Mock()
        with patch('app.load_config', return_value={'gmail': 'sender@gmail.com', 'app_password': 'app-password'}), \
                patch('app.smtplib.SMTP_SSL', return_value=smtp) as implicit_tls:
            app.send_email('recipient@gmail.com', '123456')

        self.assertEqual(implicit_tls.call_args.args, ('smtp.gmail.com', 465))
        self.assertEqual(implicit_tls.call_args.kwargs['local_hostname'], 'localhost')
        smtp.login.assert_called_once_with('sender@gmail.com', 'app-password')
        smtp.send_message.assert_called_once()

    def test_send_email_falls_back_to_starttls_when_ssl_connection_drops(self):
        from unittest.mock import call, Mock
        smtp = Mock()
        with patch('app.load_config', return_value={'gmail': 'sender@gmail.com', 'app_password': 'app-password'}), \
                patch('app.smtplib.SMTP_SSL', side_effect=smtplib.SMTPServerDisconnected('disconnected')), \
                patch('app.smtplib.SMTP', return_value=smtp) as starttls:
            app.send_email('recipient@gmail.com', '123456')

        starttls.assert_called_once_with('smtp.gmail.com', 587, local_hostname='localhost', timeout=20)
        smtp.ehlo.assert_has_calls([call(), call()])
        smtp.starttls.assert_called_once()
        smtp.login.assert_called_once_with('sender@gmail.com', 'app-password')
        smtp.send_message.assert_called_once()
        smtp.quit.assert_called_once()

    def test_blocked_network_error_is_distinguished_from_wrong_password(self):
        self.assertIn('chặn', app.mail_error(PermissionError(13, 'secret')))
        self.assertNotIn('secret', app.mail_error(PermissionError(13, 'secret')))

    def test_chatbot_handles_common_customer_questions(self):
        self.assertIn('giao hàng', app.chatbot_reply('Tôi muốn biết thời gian giao hàng').lower())
        self.assertIn('hoàn trả', app.chatbot_reply('Chính sách đổi trả như thế nào?').lower())
        self.assertIn('đăng nhập', app.chatbot_reply('Mình không đăng nhập được').lower())
        self.assertIn('để tôi hỗ trợ', app.chatbot_reply('abc xyz').lower())

    def test_chatbot_requires_login(self):
        from http.client import HTTPConnection
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            connection.request('POST', '/api/chatbot', json.dumps({'message': 'Tôi muốn biết thời gian giao hàng'}),
                              {'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:5500'})
            response = connection.getresponse()
            result = json.loads(response.read())
            self.assertEqual(response.status, 401)
            self.assertIn('Vui lòng đăng nhập', result['error'])
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_chatbot_uses_openai_when_key_is_configured(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key'}, clear=False):
            with patch('app.call_openai', return_value='Đây là phản hồi AI từ OpenAI.') as mock_call:
                result = app.chatbot_reply('Tôi muốn hỏi về thời gian giao hàng')
                self.assertIn('OpenAI', result)
                mock_call.assert_called_once()

    def test_second_server_cannot_reuse_running_port(self):
        first = app.make_server(0, self.auth)
        second = None
        try:
            with self.assertRaises(OSError):
                second = app.make_server(first.server_port, self.auth)
        finally:
            if second:
                second.server_close()
            first.server_close()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'test.db'
        self.sent = []
        self.auth = app.Auth(self.path, lambda email, code: self.sent.append((email, code)))

    def tearDown(self):
        self.tmp.cleanup()

    def register(self):
        self.auth.register('Huân', 'huan@gmail.com', 'Secure123!', 'thehuan')
        return self.sent[-1][1]

    def verified_token(self):
        self.auth.verify('huan@gmail.com', self.register())
        return self.auth.login('thehuan', 'Secure123!')

    def test_forgot_password_resets_password_with_email_code(self):
        self.register()
        self.auth.verify('huan@gmail.com', self.sent[-1][1])
        self.auth.request_password_reset('huan@gmail.com')
        reset_code = self.sent[-1][1]
        self.auth.reset_password('huan@gmail.com', reset_code, 'NewPass456!')
        self.assertTrue(self.auth.login('thehuan', 'NewPass456!'))
        with self.assertRaisesRegex(ValueError, 'Username/Gmail hoặc mật khẩu không đúng.'):
            self.auth.login('thehuan', 'Secure123!')

    def test_wallet_checkout_rejects_insufficient_funds_and_debits_once(self):
        token = self.verified_token()
        cart = [{'key':'mouse', 'name':'Chuột không dây', 'price':'249.000', 'quantity':1}]
        self.auth.save_cart(token, cart)
        with self.assertRaisesRegex(ValueError, 'không đủ'):
            self.auth.checkout(token, 'wallet')
        self.assertEqual(self.auth.current(token)['balance'], 0)
        self.assertEqual(self.auth.get_cart(token), cart)

        self.assertEqual(self.auth.adjust_balance('thehuan', 300000, 'Nạp ví'), 300000)
        order = self.auth.checkout(token, 'wallet')
        self.assertEqual(order['total'], 249000)
        self.assertEqual(order['balance'], 51000)
        self.assertEqual(order['status'], 'paid')
        self.assertEqual(self.auth.get_cart(token), [])
        with self.assertRaisesRegex(ValueError, 'trống'):
            self.auth.checkout(token, 'wallet')

    def test_external_payment_orders_do_not_debit_wallet(self):
        token = self.verified_token()
        for method, status in (('bank_transfer', 'pending_transfer'), ('qr', 'pending_transfer'),
                               ('cod', 'pending_cod')):
            with self.subTest(method=method):
                self.auth.save_cart(token, [
                    {'key':'mouse', 'name':'Chuột không dây', 'price':'249.000', 'quantity':1}])
                order = self.auth.checkout(token, method)
                self.assertEqual(order['status'], status)
                self.assertEqual(order['balance'], 0)
        self.assertEqual(len(self.auth.get_orders(token)), 3)

    def test_checkout_rejects_modified_price_and_admin_adjustment_is_bounded(self):
        token = self.verified_token()
        self.auth.save_cart(token, [
            {'key':'mouse', 'name':'Chuột không dây', 'price':'1', 'quantity':1}])
        with self.assertRaisesRegex(ValueError, 'Giá sản phẩm'):
            self.auth.checkout(token, 'wallet')
        with self.assertRaisesRegex(ValueError, 'không thể nhỏ hơn 0'):
            self.auth.adjust_balance('thehuan', -1, 'Điều chỉnh')
        self.assertEqual(self.auth.adjust_balance('huan@gmail.com', 100, 'Nạp thử'), 100)

    def test_admin_balance_api_requires_configured_key(self):
        self.verified_token()
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        endpoint = f'http://127.0.0.1:{server.server_port}/api/admin/users'
        try:
            def request(path, payload):
                req = urllib.request.Request(
                    f'http://127.0.0.1:{server.server_port}{path}',
                    data=json.dumps(payload).encode(),
                    headers={'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:5500'},
                    method='POST')
                return opener.open(req)

            with self.assertRaises(urllib.error.HTTPError) as error:
                request('/api/admin/users', {'admin_key': 'wrong'})
            self.assertEqual(error.exception.code, 403)
            error.exception.close()
            with patch.dict(os.environ, {'NVIDIA_ADMIN_KEY': 'test-admin-secret'}):
                with request('/api/admin/users', {'admin_key': 'test-admin-secret'}) as response:
                    self.assertEqual(json.loads(response.read())['users'][0]['email'], 'huan@gmail.com')
                with request('/api/admin/adjust', {
                    'admin_key': 'test-admin-secret', 'identifier': 'thehuan',
                    'amount': 500000, 'reason': 'Nạp ví kiểm thử'}) as response:
                    self.assertEqual(json.loads(response.read())['balance'], 500000)
            self.assertEqual(self.auth.current(self.auth.login('thehuan', 'Secure123!'))['balance'], 500000)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_carts_are_separate_and_survive_logout_and_restart(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        first_token = self.auth.login('thehuan', 'Secure123!')
        first_cart = [{'key':'mouse', 'name':'Chuột không dây', 'price':'249.000', 'quantity':2}]
        self.assertTrue(self.auth.save_cart(first_token, first_cart))
        self.auth.logout(first_token)

        self.auth.register('Người dùng khác', 'other@gmail.com', 'Secure123!', 'otheruser')
        self.auth.verify('other@gmail.com', self.sent[-1][1])
        second_token = self.auth.login('otheruser', 'Secure123!')
        self.assertEqual(self.auth.get_cart(second_token), [])
        second_cart = [{'key':'keyboard', 'name':'Bàn phím cơ', 'price':'890.000', 'quantity':1}]
        self.assertTrue(self.auth.save_cart(second_token, second_cart))
        self.assertEqual(self.auth.get_cart(first_token), None)
        self.auth.logout(second_token)

        restarted = app.Auth(self.path, lambda *_: None)
        first_token = restarted.login('thehuan', 'Secure123!')
        second_token = restarted.login('otheruser', 'Secure123!')
        self.assertEqual(restarted.get_cart(first_token), first_cart)
        self.assertEqual(restarted.get_cart(second_token), second_cart)

    def test_favorites_are_separate_and_survive_logout_and_restart(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        first_token = self.auth.login('thehuan', 'Secure123!')
        first_favorites = [{'key':'mouse', 'name':'Chuột không dây', 'price':'249.000'}]
        self.assertTrue(self.auth.save_favorites(first_token, first_favorites))
        self.auth.logout(first_token)

        self.auth.register('Người dùng khác', 'other@gmail.com', 'Secure123!', 'otheruser')
        self.auth.verify('other@gmail.com', self.sent[-1][1])
        second_token = self.auth.login('otheruser', 'Secure123!')
        self.assertEqual(self.auth.get_favorites(second_token), [])
        second_favorites = [{'key':'keyboard', 'name':'Bàn phím cơ', 'price':'890.000'}]
        self.assertTrue(self.auth.save_favorites(second_token, second_favorites))
        self.assertIsNone(self.auth.get_favorites(first_token))
        self.auth.logout(second_token)

        restarted = app.Auth(self.path, lambda *_: None)
        first_token = restarted.login('thehuan', 'Secure123!')
        second_token = restarted.login('otheruser', 'Secure123!')
        self.assertEqual(restarted.get_favorites(first_token), first_favorites)
        self.assertEqual(restarted.get_favorites(second_token), second_favorites)

    def test_favorites_reject_invalid_or_duplicate_items(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        token = self.auth.login('thehuan', 'Secure123!')
        invalid_favorites = (
            [{'key':'mouse', 'name':'Chuột', 'price':'1'}, {'key':'mouse', 'name':'Chuột', 'price':'1'}],
            [{'key':'', 'name':'Chuột', 'price':'1'}],
            [{'key':'mouse', 'name':'Chuột'}],
        )
        for favorites in invalid_favorites:
            with self.subTest(favorites=favorites), self.assertRaises(ValueError):
                self.auth.save_favorites(token, favorites)

    def test_favorites_api_requires_login_and_saves_for_session(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        token = self.auth.login('thehuan', 'Secure123!')
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with connection.open(f'http://127.0.0.1:{server.server_port}/api/favorites') as response:
                self.fail(f'Guest read unexpectedly succeeded: {response.status}')
        except urllib.error.HTTPError as error:
            self.assertEqual(error.code, 401)
            error.close()
        try:
            request = urllib.request.Request(
                f'http://127.0.0.1:{server.server_port}/api/favorites',
                data=json.dumps({'favorites': []}).encode(),
                headers={'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:5500'},
                method='POST')
            with self.assertRaises(urllib.error.HTTPError) as error:
                connection.open(request)
            self.assertEqual(error.exception.code, 401)
            error.exception.close()

            favorites = [
                {'key':f'product-{index}', 'name':f'Sản phẩm yêu thích {index} ' + 'x' * 170, 'price':'249.000'}
                for index in range(30)
            ]
            self.assertGreater(len(json.dumps({'favorites':favorites}, ensure_ascii=False).encode()), 4096)
            request = urllib.request.Request(
                f'http://127.0.0.1:{server.server_port}/api/favorites',
                data=json.dumps({'favorites': favorites}, ensure_ascii=False).encode(),
                headers={'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:5500',
                         'Cookie': 'session=' + token}, method='POST')
            with connection.open(request) as response:
                self.assertEqual(response.status, 200)
            request = urllib.request.Request(
                f'http://127.0.0.1:{server.server_port}/api/favorites',
                headers={'Cookie': 'session=' + token})
            with connection.open(request) as response:
                self.assertEqual(json.loads(response.read())['favorites'], favorites)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_cart_rejects_invalid_or_duplicate_items(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        token = self.auth.login('thehuan', 'Secure123!')
        invalid_carts = (
            [{'key':'mouse', 'name':'Chuột', 'price':'1', 'quantity':0}],
            [{'key':'mouse', 'name':'Chuột', 'price':'1', 'quantity':1},
             {'key':'mouse', 'name':'Chuột', 'price':'1', 'quantity':1}],
            [{'key':'mouse', 'name':'Chuột', 'price':'1', 'quantity':True}],
        )
        for cart in invalid_carts:
            with self.subTest(cart=cart), self.assertRaises(ValueError):
                self.auth.save_cart(token, cart)

    def test_username_and_email_login_share_account_after_restart(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        restarted = app.Auth(self.path, lambda *_: None)
        for identifier in ('thehuan', 'THEHUAN', 'huan@gmail.com'):
            token = restarted.login(identifier, 'Secure123!')
            user = restarted.current(token)
            self.assertEqual(user['email'], 'huan@gmail.com')
            self.assertEqual(user['username'], 'thehuan')

    def test_duplicate_username_is_rejected_ignoring_case(self):
        self.register()
        with self.assertRaises(ValueError):
            self.auth.register('Other', 'other@gmail.com', 'Secure123!', 'THEHUAN')
        self.assertEqual(len(self.sent), 1)

    def test_invalid_username_rejected_before_sending_mail(self):
        for username in ('', 'ab', 'has space', 'huân', 'someone@gmail.com', 'x' * 31):
            with self.subTest(username=username), self.assertRaises(ValueError):
                self.auth.register('Huân', 'huan@gmail.com', 'Secure123!', username)
        self.assertEqual(self.sent, [])

    def test_username_login_still_requires_email_verification(self):
        self.register()
        with self.assertRaises(ValueError):
            self.auth.login('thehuan', 'Secure123!')

    def test_legacy_database_migration_preserves_verified_account_and_session(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        token = self.auth.login('huan@gmail.com', 'Secure123!')
        with self.auth.db() as db:
            row = dict(db.execute('SELECT * FROM users').fetchone())
            session = tuple(db.execute('SELECT * FROM sessions').fetchone())
        legacy_path = Path(self.tmp.name) / 'legacy.db'
        with closing(sqlite3.connect(legacy_path)) as db:
            db.execute('''CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, salt TEXT NOT NULL,
                verified INTEGER DEFAULT 0, code TEXT, code_expires REAL, sent_at REAL, attempts INTEGER DEFAULT 0)''')
            keys = ['id','name','email','password','salt','verified','code','code_expires','sent_at','attempts']
            db.execute('INSERT INTO users VALUES(?,?,?,?,?,?,?,?,?,?)', [row[k] for k in keys])
            db.execute('CREATE TABLE sessions(token TEXT PRIMARY KEY,user_id INTEGER,expires REAL)')
            db.execute('INSERT INTO sessions VALUES(?,?,?)', session)
            db.commit()
        migrated = app.Auth(legacy_path, lambda *_: None)
        self.assertEqual(migrated.current(token)['email'], 'huan@gmail.com')
        self.assertIsNone(migrated.current(token)['username'])
        self.assertTrue(migrated.login('huan@gmail.com', 'Secure123!'))

    def test_pending_account_cannot_login(self):
        self.register()
        with self.assertRaises(ValueError):
            self.auth.login('huan@gmail.com', 'Secure123!')

    def test_verified_account_and_session_survive_restart(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        token = self.auth.login('huan@gmail.com', 'Secure123!')
        restarted = app.Auth(self.path, lambda *_: None)
        self.assertEqual(restarted.current(token)['email'], 'huan@gmail.com')
        restarted.logout(token)
        self.assertIsNone(restarted.current(token))
        self.assertTrue(restarted.login('huan@gmail.com', 'Secure123!'))

    def test_wrong_password_and_wrong_code_rejected(self):
        code = self.register()
        with self.assertRaises(ValueError):
            self.auth.verify('huan@gmail.com', '000000' if code != '000000' else '111111')
        self.auth.verify('huan@gmail.com', code)
        with self.assertRaises(ValueError):
            self.auth.login('huan@gmail.com', 'wrong')

    def test_expired_code_rejected(self):
        code = self.register()
        with self.auth.db() as db:
            db.execute('UPDATE users SET code_expires=0')
        with self.assertRaises(ValueError):
            self.auth.verify('huan@gmail.com', code)

    def test_email_and_password_validation(self):
        for email, password in [('bad', 'Secure123!'), ('test@yahoo.com', 'Secure123!'), ('x@gmail.com', 'short')]:
            with self.assertRaises(ValueError):
                self.auth.register('Huân', email, password, 'thehuan')

    def test_new_password_requires_upper_lower_number_and_special_character(self):
        for index, password in enumerate(('secure123!', 'SECURE123!', 'SecurePass!', 'Secure1234', 'Secure12 ', 'Secure12đ')):
            with self.subTest(password=password), self.assertRaises(ValueError):
                self.auth.register('Test User', f'test{index}@gmail.com', password, f'testuser{index}')
        self.assertEqual(self.sent, [])
        with self.auth.db() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM users').fetchone()[0], 0)

    def test_legacy_password_without_new_complexity_rules_still_logs_in(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        with self.auth.db() as db:
            salt = db.execute('SELECT salt FROM users WHERE email=?', ('huan@gmail.com',)).fetchone()[0]
            legacy_hash = hashlib.scrypt(b'oldpass1', salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
            db.execute('UPDATE users SET password=? WHERE email=?', (legacy_hash, 'huan@gmail.com'))
        restarted = app.Auth(self.path, lambda *_: None)
        for identifier in ('huan@gmail.com', 'thehuan'):
            token = restarted.login(identifier, 'oldpass1')
            self.assertEqual(restarted.current(token)['email'], 'huan@gmail.com')

    def test_duplicate_does_not_replace_account(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        with self.assertRaises(ValueError):
            self.auth.register('Other', 'HUAN@gmail.com', 'Another123!', 'otheruser')
        self.assertTrue(self.auth.login('huan@gmail.com', 'Secure123!'))

    def test_mail_failure_does_not_create_account(self):
        def fail(*_):
            raise OSError('mail down')
        self.auth.send = fail
        with self.assertRaises(OSError):
            self.register()
        with self.auth.db() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM users').fetchone()[0], 0)

    def test_https_tunnel_login_uses_secure_cookie_and_rejects_other_origins(self):
        code = self.register()
        self.auth.verify('huan@gmail.com', code)
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        host = 'nvidia-test.trycloudflare.com'
        def login(origin):
            req = urllib.request.Request(server.origin + '/api/login',
                data=json.dumps({'email':'huan@gmail.com','password':'Secure123!'}).encode(),
                headers={'Content-Type':'application/json', 'Host':host, 'X-Forwarded-Proto':'https', 'Origin':origin})
            return urllib.request.urlopen(req)
        try:
            with login('https://' + host) as response:
                self.assertEqual(response.status, 200)
                self.assertIn('; Secure', response.headers['Set-Cookie'])
            with self.assertRaises(urllib.error.HTTPError) as caught:
                login('https://other.trycloudflare.com')
            self.assertEqual(caught.exception.code, 403)
            caught.exception.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_http_cookie_reload_and_logout(self):
        server = app.make_server(0, self.auth)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        jar = http.cookiejar.CookieJar()
        client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        def request(path, data=None, origin=None):
            req = urllib.request.Request(server.origin + path,
                data=json.dumps(data).encode() if data is not None else None,
                headers={'Content-Type':'application/json', **({'Origin':origin} if origin else {})})
            with client.open(req) as response:
                return response.headers, json.load(response)
        try:
            request('/api/register', {'name':'Huân','username':'httpuser','email':'http@gmail.com','password':'Secure123!'})
            request('/api/verify', {'email':'http@gmail.com','code':self.sent[-1][1]})
            headers, _ = request('/api/login', {'identifier':'HTTPUSER','password':'Secure123!'})
            self.assertIn('HttpOnly', headers['Set-Cookie'])
            self.assertIn('Max-Age=2592000', headers['Set-Cookie'])
            self.assertEqual(request('/api/me')[1]['user']['email'], 'http@gmail.com')
            self.assertEqual(request('/api/me')[1]['user']['email'], 'http@gmail.com')
            self.assertEqual(request('/api/cart')[1]['cart'], [])
            saved_cart = [{'key':'mouse', 'name':'Chuột không dây', 'price':'249.000', 'quantity':2}]
            request('/api/cart', {'cart':saved_cart})
            with self.assertRaises(urllib.error.HTTPError) as caught:
                request('/api/logout', {}, 'https://evil.example')
            self.assertEqual(caught.exception.code, 403)
            caught.exception.close()
            request('/api/logout', {})
            self.assertIsNone(request('/api/me')[1]['user'])
            with self.assertRaises(urllib.error.HTTPError) as caught:
                request('/api/cart')
            self.assertEqual(caught.exception.code, 401)
            caught.exception.close()
            request('/api/login', {'identifier':'httpuser','password':'Secure123!'})
            self.assertEqual(request('/api/cart')[1]['cart'], saved_cart)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

if __name__ == '__main__':
    unittest.main()
