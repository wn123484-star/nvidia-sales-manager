import os
import socket
import subprocess
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent

@unittest.skipUnless(os.name == 'nt', 'Windows BAT scripts')
class LauncherTests(unittest.TestCase):
    def test_bat_launches_real_server_and_tunnel_targets_same_port(self):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        with tempfile.TemporaryDirectory() as temporary:
            log_path = Path(temporary) / 'server.log'
            with log_path.open('w+b') as log:
                process = subprocess.Popen(['cmd.exe', '/d', '/c', 'server.bat', str(port)],
                    cwd=ROOT, stdin=subprocess.PIPE, stdout=log, stderr=log)
                try:
                    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                    deadline = time.monotonic() + 20
                    while True:
                        try:
                            with client.open(f'http://127.0.0.1:{port}/api/me', timeout=1) as response:
                                self.assertEqual(response.headers['X-App-Version'], 'auth-tunnel-11')
                            break
                        except OSError:
                            if process.poll() is not None or time.monotonic() >= deadline:
                                log.seek(0)
                                self.fail(log.read().decode(errors='replace'))
                            time.sleep(.2)
                    # Substitute only the external publishing executable: no real public tunnel.
                    fake = Path(temporary) / 'cloudflared.cmd'
                    fake.write_text('@echo off\necho TUNNEL_ARGS=%*\nexit /b 0\n', encoding='ascii')
                    env = dict(os.environ, PATH=temporary + os.pathsep + os.environ['PATH'], WT_SESSION='launcher-test')
                    result = subprocess.run(['cmd.exe', '/d', '/c', 'tunel.bat', str(port)],
                        cwd=ROOT, env=env, input=b'\r\n', capture_output=True, timeout=20)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn(f'tunnel --url http://127.0.0.1:{port} --protocol http2'.encode(), result.stdout)
                    url = 'https://nvidia-friendly-test.trycloudflare.com'
                    fake.write_text('@echo off\necho INFO Requesting tunnel\necho INFO ^| ' + url + ' ^| 1>&2\necho INFO Tunnel connected\nexit /b 0\n', encoding='ascii')
                    wrapper = Path(temporary) / 'check-link.ps1'
                    script_path = str(ROOT / 'tunel.ps1').replace("'", "''")
                    wrapper.write_text("function Set-Clipboard { param([string]$Value) Write-Output ('TEST_CLIPBOARD=' + $Value) }\n"
                                       + f"& '{script_path}' -Port {port}\n", encoding='utf-8')
                    extracted = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(wrapper)],
                        cwd=ROOT, env=env, capture_output=True, timeout=20)
                    self.assertEqual(extracted.returncode, 0, extracted.stdout + extracted.stderr)
                    self.assertIn(('SHARE LINK: ' + url).encode(), extracted.stdout)
                    self.assertIn(('TEST_CLIPBOARD=' + url).encode(), extracted.stdout)
                    again = subprocess.run(['cmd.exe', '/d', '/c', 'server.bat', str(port)],
                        cwd=ROOT, input=b'\r\n', capture_output=True, timeout=15)
                    self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
                    self.assertIn(b'already running', again.stdout)
                finally:
                    if process.poll() is None:
                        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], capture_output=True)
                    process.wait(timeout=10)
                    process.stdin.close()

    def test_tunnel_without_server_reports_error(self):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
            result = subprocess.run(['cmd.exe', '/d', '/c', 'tunel.bat', str(port)],
                cwd=ROOT, env=dict(os.environ, WT_SESSION='launcher-test'), input=b'\r\n', capture_output=True, timeout=20)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'Open server.bat first', result.stderr)
