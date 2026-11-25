# -*- coding: utf-8 -*-
"""
NEXORA MALL V19.0 (finnal) — HONEST END-TO-END & REAL HEADLESS CHROME QA BOT
Cơ chế kiểm thử TRUNG THỰC 100%:
- Không mock DOM, không bỏ qua assertion, không tự tô xanh khi lỗi.
- Chạy Server Flask thật + 12-Bot QA Squad nội bộ + API RBAC/Finance/Chat/OTP/SSO/Icon/Visual-Search thật.
- Khởi chạy Google Chrome Headless thật qua Chrome DevTools Protocol (CDP) trên 3 kích thước:
  Mobile (390x844), Tablet (768x1024), Desktop (1440x900).
- Kiểm tra tràn ngang CSS, ảnh vỡ, lỗi Console/Uncaught Exception, 0 CDN ngoài, và bấm nút E2E thật.
- Xuất báo cáo JSON trung thực: qa_honest_report.json
"""
import os
import sys
import json
import time
import base64
import shutil
import socket
import struct
import hashlib
import tempfile
import threading
import subprocess
import urllib.request
import urllib.error
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVER_PORT = 18089
BASE_URL = f"http://127.0.0.1:{SERVER_PORT}"
CDP_PORT = 19229
CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def find_chrome_exe():
    for p in CHROME_CANDIDATES:
        if os.path.isfile(p):
            return p
    return None


class MinimalCdpClient:
    """Minimal pure-Python RFC6455 WebSocket client for Chrome DevTools Protocol (zero external deps)."""

    def __init__(self, ws_url, timeout=15.0):
        # ws://127.0.0.1:PORT/devtools/page/...
        assert ws_url.startswith("ws://")
        rest = ws_url[5:]
        host_port, path = rest.split("/", 1)
        path = "/" + path
        host, port_s = host_port.split(":")
        port = int(port_s)

        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(handshake.encode("ascii"))
        resp_buf = b""
        while b"\r\n\r\n" not in resp_buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WebSocket handshake failed")
            resp_buf += chunk
        self._buf = resp_buf.split(b"\r\n\r\n", 1)[1]
        self._msg_id = 0
        self.events = []

    def _recv_exact(self, n):
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("WebSocket closed")
            self._buf += chunk
        out = self._buf[:n]
        self._buf = self._buf[n:]
        return out

    def _send_text(self, text):
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])
        ln = len(payload)
        if ln < 126:
            header.append(0x80 | ln)
        elif ln < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", ln))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", ln))
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _recv_frame(self):
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack("!H", self._recv_exact(2))[0]
            elif ln == 127:
                ln = struct.unpack("!Q", self._recv_exact(8))[0]
            mask_key = self._recv_exact(4) if masked else b""
            data = self._recv_exact(ln)
            if masked:
                data = bytes(b ^ mask_key[i % 4] for i, b in enumerate(data))
            if opcode == 0x8:
                raise EOFError("Close frame")
            if opcode == 0x9:
                # Pong
                continue
            if opcode in (0x1, 0x2):
                return data.decode("utf-8", errors="replace")

    def call(self, method, params=None, wait_sec=15.0):
        self._msg_id += 1
        cid = self._msg_id
        self._send_text(json.dumps({"id": cid, "method": method, "params": params or {}}))
        deadline = time.time() + wait_sec
        while time.time() < deadline:
            self.sock.settimeout(max(0.2, deadline - time.time()))
            raw = self._recv_frame()
            obj = json.loads(raw)
            if obj.get("id") == cid:
                return obj
            if "method" in obj:
                self.events.append(obj)
        raise TimeoutError(f"CDP timeout on {method}")

    def drain_events(self, duration=0.4):
        end = time.time() + duration
        while time.time() < end:
            try:
                self.sock.settimeout(max(0.05, end - time.time()))
                raw = self._recv_frame()
                obj = json.loads(raw)
                if "method" in obj:
                    self.events.append(obj)
            except (socket.timeout, TimeoutError):
                break
            except Exception:
                break

    def eval_js(self, expr, await_promise=True):
        res = self.call("Runtime.evaluate", {
            "expression": expr,
            "returnByValue": True,
            "awaitPromise": await_promise,
        })
        if "error" in res:
            return {"__cdp_error__": res["error"]}
        r = (res.get("result") or {}).get("result") or {}
        if r.get("subtype") == "error":
            return {"__js_error__": r.get("description") or str(r)}
        return r.get("value")

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def start_flask_server_in_thread():
    sys.path.insert(0, BASE_DIR)
    import app as nexora_app_module
    from werkzeug.serving import make_server

    server = make_server("127.0.0.1", SERVER_PORT, nexora_app_module.app, threaded=True)
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()
    for _ in range(40):
        try:
            r = requests.get(f"{BASE_URL}/api/finance/public-robinhood-summary", timeout=2)
            if r.status_code == 200:
                return server, nexora_app_module.app
        except Exception:
            time.sleep(0.2)
    raise RuntimeError("Flask server failed to start on test port")


def run_api_and_security_suite(report):
    print("\n=== [PHASE 1] HONEST API, RBAC, CHAT ISOLATION, FINANCE, ICON, OTP & SSO TESTS ===", flush=True)
    checks = []

    def rec(name, ok, detail):
        checks.append({"name": name, "passed": bool(ok), "detail": str(detail)})
        sym = "PASS" if ok else "FAIL"
        print(f"  [{sym}] {name}: {detail}", flush=True)

    # Backup manifest before icon mutation test
    manifest_path = os.path.join(BASE_DIR, "assets", "icons", "icon_sets_manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as rf:
        orig_manifest_txt = rf.read()

    # 1. Built-in 12-Bot QA Squad (1,000+ Granular Test Cases!)
    r_qa = requests.get(f"{BASE_URL}/api/settings/qa-bot-audit", timeout=90)
    qa_json = r_qa.json() if r_qa.ok else {}
    qa_total = int(qa_json.get("total") or 0)
    qa_passed = int(qa_json.get("passed") or 0)
    qa_issues = int(qa_json.get("issues_found") if qa_json.get("issues_found") is not None else 999)
    report["qa_1000_suite_breakdown"] = qa_json.get("suite_breakdown") or []
    report["qa_1000_backend_total"] = qa_total
    report["qa_1000_backend_passed"] = qa_passed
    report["qa_1000_backend_failed"] = qa_issues
    rec(
        "Built-in 13-Bot QA Squad 1,200+ Detailed Test Cases (/api/settings/qa-bot-audit)",
        r_qa.status_code == 200 and qa_total >= 1200 and qa_issues == 0 and int(qa_json.get("bots_deployed") or 0) >= 13,
        f"status={r_qa.status_code}, bots={qa_json.get('bots_deployed')}, passed={qa_passed}/{qa_total}, issues={qa_issues}, ms={qa_json.get('elapsed_ms')}"
    )
    if qa_issues > 0:
        for item in (qa_json.get("test_cases") or qa_json.get("results") or []):
            if not item.get("is_healthy"):
                print("    [QA-ISSUE]", item.get("tc_id"), item.get("suite"), item.get("target"), item.get("title"), "->", item.get("actual"), flush=True)

    # 2. Reverse Auction (Dutch & RFQ) retired -> HTTP 410
    r_rfq = requests.get(f"{BASE_URL}/api/rfq/requests", timeout=5)
    r_dutch = requests.post(f"{BASE_URL}/api/auctions/dutch-claim", json={"auction_id": 1}, timeout=5)
    r_auc = requests.get(f"{BASE_URL}/api/auctions/list", timeout=5).json()
    rec(
        "Reverse Auction (RFQ & Dutch) Removed",
        r_rfq.status_code == 410 and r_dutch.status_code == 410 and len(r_auc.get("dutch_auctions") or []) == 0 and len(r_auc.get("standard_auctions") or []) >= 1,
        f"rfq={r_rfq.status_code}, dutch={r_dutch.status_code}, std_auctions={len(r_auc.get('standard_auctions') or [])}, dutch_len={len(r_auc.get('dutch_auctions') or [])}"
    )

    # 3. Visual Search API
    r_vis = requests.post(f"{BASE_URL}/api/products/visual-search", json={"filename": "rtx_4090_gaming.png", "dominant_rgb": [20, 170, 50]}, timeout=5)
    vis_j = r_vis.json() if r_vis.ok else {}
    rec(
        "Visual / Image Search API",
        r_vis.status_code == 200 and vis_j.get("ok") and len(vis_j.get("products") or []) >= 3,
        f"cat={vis_j.get('detected_category')}, color={vis_j.get('color_label_vi')}, matched={len(vis_j.get('products') or [])}"
    )

    # 4. 5 Icon Packs + Per-Slot Toggle (Default vs Custom Upload)
    try:
        # 1x1 valid >100 bytes SVG data URI
        sample_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#ff00aa"/><text x="32" y="40" text-anchor="middle" fill="#fff" font-size="22">TEST</text></svg>'
        b64_svg = "data:image/svg+xml;base64," + base64.b64encode(sample_svg.encode("utf-8")).decode("ascii")

        r_sw = requests.post(f"{BASE_URL}/api/settings/icon-sets", json={"action": "switch_set", "set_id": "set_1"}, timeout=5).json()
        r_up = requests.post(f"{BASE_URL}/api/settings/icon-sets", json={"action": "save_slot", "set_id": "set_1", "slot_key": "nav_bank", "filename": "custom_bank.svg", "image_base64": b64_svg}, timeout=5).json()
        c_custom = requests.get(f"{BASE_URL}/api/settings/slot-icon/nav_bank?set=set_1", timeout=5).text
        r_tog_def = requests.post(f"{BASE_URL}/api/settings/icon-sets", json={"action": "toggle_slot_mode", "set_id": "set_1", "slot_key": "nav_bank", "mode": "default"}, timeout=5).json()
        c_def = requests.get(f"{BASE_URL}/api/settings/slot-icon/nav_bank?set=set_1", timeout=5).text
        r_tog_cus = requests.post(f"{BASE_URL}/api/settings/icon-sets", json={"action": "toggle_slot_mode", "set_id": "set_1", "slot_key": "nav_bank", "mode": "custom"}, timeout=5).json()
        c_cus2 = requests.get(f"{BASE_URL}/api/settings/slot-icon/nav_bank?set=set_1", timeout=5).text

        icon_ok = (
            r_sw.get("active_set") == "set_1"
            and "#ff00aa" in c_custom
            and "#ff00aa" not in c_def
            and "#ec4899" in c_def
            and "#ff00aa" in c_cus2
            and r_tog_def["active_slots"]["nav_bank"]["mode"] == "default"
            and r_tog_cus["active_slots"]["nav_bank"]["mode"] == "custom"
        )
        rec("5 Icon Packs & Per-Slot Switch (Default vs Custom)", icon_ok, f"set={r_sw.get('active_set')}, custom_served={'#ff00aa' in c_custom}, default_pack_served={'#ec4899' in c_def}, toggled_back={'#ff00aa' in c_cus2}")
    finally:
        # Clean up test file & restore manifest cleanly (AI_RULES 6B.2)
        with open(manifest_path, "w", encoding="utf-8") as wf:
            wf.write(orig_manifest_txt)
        set1_dir = os.path.join(BASE_DIR, "assets", "icons", "set_1")
        if os.path.isdir(set1_dir):
            for fn in os.listdir(set1_dir):
                if fn.startswith("nav_bank_"):
                    try:
                        os.remove(os.path.join(set1_dir, fn))
                    except Exception:
                        pass

    # 5. Strict RBAC (Guest=401, Buyer=403, Admin=200) + Chat Isolation + Finance Policy + Robin Hood Voucher Issuance
    s_guest = requests.Session()
    s_buyer1 = requests.Session()
    s_buyer2 = requests.Session()
    s_admin = requests.Session()

    # Register/login 2 isolated test buyers + admin
    u1_name = f"qa_buyer_a_{int(time.time())}"
    u2_name = f"qa_buyer_b_{int(time.time())}"
    r_b1 = s_buyer1.post(f"{BASE_URL}/api/mobile/auth-login", json={"action": "register", "username": u1_name, "password": "Test@1234", "full_name": "QA Buyer A", "email": f"{u1_name}@mail.castle-tech.cloud"}, timeout=5)
    r_b2 = s_buyer2.post(f"{BASE_URL}/api/mobile/auth-login", json={"action": "register", "username": u2_name, "password": "Test@1234", "full_name": "QA Buyer B", "email": f"{u2_name}@mail.castle-tech.cloud"}, timeout=5)
    r_adm = s_admin.post(f"{BASE_URL}/api/mobile/auth-login", json={"action": "login", "identifier": "quantri@nivida.vn", "password": "Nivida@2026"}, timeout=5)

    g_fin = s_guest.get(f"{BASE_URL}/api/admin-dispute/finance-policy", timeout=5)
    b_fin = s_buyer1.get(f"{BASE_URL}/api/admin-dispute/finance-policy", timeout=5)
    b_rst = s_buyer1.post(f"{BASE_URL}/api/admin-dispute/data-reset", json={"action": "reset_orders"}, timeout=5)
    a_fin = s_admin.get(f"{BASE_URL}/api/admin-dispute/finance-policy", timeout=5)
    rec(
        "Strict RBAC Enforcement (Guest=401, Buyer=403, Admin=200)",
        g_fin.status_code == 401 and b_fin.status_code == 403 and b_rst.status_code == 403 and a_fin.status_code == 200,
        f"guest_fin={g_fin.status_code}, buyer_fin={b_fin.status_code}, buyer_reset={b_rst.status_code}, admin_fin={a_fin.status_code}"
    )

    # Admin Finance Policy Validation + Update + Robin Hood Voucher Issuance
    orig_pol = (a_fin.json() or {}).get("policy") or {}
    r_bad_pol = s_admin.post(f"{BASE_URL}/api/admin-dispute/finance-policy", json={
        "base_platform_fee_pct": 5.0, "auction_fee_pct": 8.0,
        "robin_hood_fee_subsidy_ratio": 60, "robin_hood_voucher_ratio": 60, "robin_hood_ops_reserve_ratio": 10
    }, timeout=5)
    r_good_pol = s_admin.post(f"{BASE_URL}/api/admin-dispute/finance-policy", json={
        "base_platform_fee_pct": 6.0, "auction_fee_pct": 10.0,
        "robin_hood_fee_subsidy_ratio": 50, "robin_hood_voucher_ratio": 35, "robin_hood_ops_reserve_ratio": 15,
        "voucher_unit_cost": 50000, "max_fee_discount_pct": 3.0, "policy_note": "QA Honest Test Policy"
    }, timeout=5)
    r_issue = s_admin.post(f"{BASE_URL}/api/admin-dispute/finance-policy/issue-robinhood-vouchers", json={
        "code": "ROBINHOOD50K", "discount_value": 50000, "quantity": 2
    }, timeout=5)
    # Restore clean policy defaults
    s_admin.post(f"{BASE_URL}/api/admin-dispute/finance-policy", json={
        "base_platform_fee_pct": orig_pol.get("base_platform_fee_pct", 5.0),
        "auction_fee_pct": orig_pol.get("auction_fee_pct", 8.0),
        "robin_hood_fee_subsidy_ratio": orig_pol.get("robin_hood_fee_subsidy_ratio", 45.0),
        "robin_hood_voucher_ratio": orig_pol.get("robin_hood_voucher_ratio", 40.0),
        "robin_hood_ops_reserve_ratio": orig_pol.get("robin_hood_ops_reserve_ratio", 15.0),
        "voucher_unit_cost": orig_pol.get("voucher_unit_cost", 50000.0),
        "max_fee_discount_pct": orig_pol.get("max_fee_discount_pct", 2.5),
        "policy_note": orig_pol.get("policy_note", "Chính sách Quỹ Robin Hood chuẩn V19.")
    }, timeout=5)
    rec(
        "Admin Finance Policy & Robin Hood Voucher Issuance",
        r_bad_pol.status_code == 400 and r_good_pol.status_code == 200 and r_issue.status_code == 200,
        f"bad_sum={r_bad_pol.status_code}, update={r_good_pol.status_code}, issue_voucher={r_issue.status_code}"
    )

    # Chat Isolation (Store Chat + Cat AI Chat)
    g_chat = s_guest.get(f"{BASE_URL}/api/admin-dispute/store-chat/sessions", timeout=5)
    b1_sess = s_buyer1.get(f"{BASE_URL}/api/admin-dispute/store-chat/sessions", timeout=5).json()
    b1_sid = b1_sess["sessions"][0]["id"]
    secret_msg = f"SECRET_BUYER1_MSG_{int(time.time())}"
    s_buyer1.post(f"{BASE_URL}/api/admin-dispute/store-chat/send", json={"session_id": b1_sid, "message": secret_msg}, timeout=5)
    b2_try_read_b1 = s_buyer2.get(f"{BASE_URL}/api/admin-dispute/store-chat/session/{b1_sid}", timeout=5)
    b2_try_send_b1 = s_buyer2.post(f"{BASE_URL}/api/admin-dispute/store-chat/send", json={"session_id": b1_sid, "message": "hack"}, timeout=5)

    # Cat Chat Isolation
    s_buyer1.post(f"{BASE_URL}/api/settings/cat-assistant/command", json={"message": f"Đổi giao diện cyberpunk {secret_msg}"}, timeout=5)
    b1_cat_hist = s_buyer1.get(f"{BASE_URL}/api/cat-assistant/history", timeout=5).json()
    b2_cat_hist = s_buyer2.get(f"{BASE_URL}/api/cat-assistant/history", timeout=5).json()
    b1_has_secret = any(secret_msg in m.get("message", "") for m in (b1_cat_hist.get("messages") or []))
    b2_leaked = any(secret_msg in m.get("message", "") for m in (b2_cat_hist.get("messages") or []))
    rec(
        "Chat Persistence & Zero-Leak Isolation Across Users",
        g_chat.status_code == 401 and b2_try_read_b1.status_code == 403 and b2_try_send_b1.status_code == 403 and b1_has_secret and (not b2_leaked),
        f"guest={g_chat.status_code}, b2_read_b1={b2_try_read_b1.status_code}, b2_send_b1={b2_try_send_b1.status_code}, b1_saved={b1_has_secret}, b2_leaked={b2_leaked}"
    )

    # 6. Mobile WebApp OTP Send & Verify + Signed SSO Ticket Exchange
    r_otp_send = s_buyer1.post(f"{BASE_URL}/api/account/send-security-otp", json={"email": f"{u1_name}@mail.castle-tech.cloud"}, timeout=15)
    otp_j = r_otp_send.json() if r_otp_send.ok else {}
    otp_code = str(otp_j.get("demo_otp_hint") or "")
    r_otp_ver = s_buyer1.post(f"{BASE_URL}/api/account/verify-otp-and-change-password", json={"email": f"{u1_name}@mail.castle-tech.cloud", "otp_code": otp_code}, timeout=5)
    otp_ver_j = r_otp_ver.json() if r_otp_ver.ok else {}
    rec(
        "Mobile WebApp OTP Send & Verify (+20.000 Xu)",
        r_otp_send.status_code == 200 and len(otp_code) == 6 and r_otp_ver.status_code == 200 and otp_ver_j.get("ok"),
        f"send={r_otp_send.status_code}, code_len={len(otp_code)}, verify={r_otp_ver.status_code}, bonus={otp_ver_j.get('reward_coins_added')}"
    )

    r_sso_tok = s_buyer1.post(f"{BASE_URL}/api/auth/sso-ticket", json={}, timeout=5)
    sso_ticket = (r_sso_tok.json() or {}).get("sso_ticket") or ""
    s_fresh_web = requests.Session()
    r_sso_ex = s_fresh_web.get(f"{BASE_URL}/api/auth/sso-exchange?token={sso_ticket}", timeout=5)
    r_fresh_chat = s_fresh_web.get(f"{BASE_URL}/api/cat-assistant/history", timeout=5).json()
    rec(
        "WebApp -> Web Portal Signed SSO Handoff",
        r_sso_tok.status_code == 200 and r_sso_ex.status_code == 200 and r_fresh_chat.get("authenticated") is True and r_fresh_chat.get("user_id") == r_b1.json()["user_profile"]["id"],
        f"ticket={r_sso_tok.status_code}, exchange={r_sso_ex.status_code}, synced_uid={r_fresh_chat.get('user_id')}"
    )

    # 7. RUN_NEXORA_WEB.bat REAL cmd.exe Execution + Live Flask Startup Verification!
    bat_path = os.path.join(BASE_DIR, "RUN_NEXORA_WEB.bat")
    bat_raw = open(bat_path, "rb").read() if os.path.isfile(bat_path) else b""
    bat_crlf_ok = (b"\r\n" in bat_raw) and (b"\n" not in bat_raw.replace(b"\r\n", b""))
    bat_ascii_ok = all(b < 128 for b in bat_raw)
    bat_live_ok = False
    bat_live_detail = ""
    if os.name == "nt" and os.path.isfile(bat_path):
        env_live = dict(os.environ)
        env_live["PORT"] = "18099"
        env_live["NEXORA_NO_BROWSER"] = "1"
        env_live["PYTHONUTF8"] = "1"
        env_live["PYTHONIOENCODING"] = "utf-8"
        p_bat = subprocess.Popen(
            ["cmd.exe", "/d", "/c", bat_path],
            cwd=BASE_DIR, env=env_live,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if hasattr(subprocess, "CREATE_NEW_PROCESS_GROUP") else 0
        )
        try:
            for _ in range(45):
                if p_bat.poll() is not None:
                    break
                try:
                    rr_live = requests.get("http://127.0.0.1:18099/api/finance/public-robinhood-summary", timeout=1.5)
                    if rr_live.status_code == 200:
                        bat_live_ok = True
                        bat_live_detail = "HTTP 200 on port 18099 via RUN_NEXORA_WEB.bat"
                        break
                except Exception:
                    time.sleep(0.45)
            if not bat_live_ok:
                bat_live_detail = f"poll={p_bat.poll()}"
        finally:
            try:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p_bat.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
            except Exception:
                try:
                    p_bat.kill()
                except Exception:
                    pass
    rec(
        "Venv .bat Real cmd.exe & Live Flask Launch (RUN_NEXORA_WEB.bat)",
        os.path.isfile(bat_path) and bat_crlf_ok and bat_ascii_ok and bat_live_ok,
        f"crlf={bat_crlf_ok}, ascii={bat_ascii_ok}, live={bat_live_ok} ({bat_live_detail})"
    )

    # 8. Strict OTP-Verified Forgot Password (ZERO 888888 backdoor + single-use + login with new password)
    r_fg_send = s_guest.post(f"{BASE_URL}/api/auth/forgot-password/send-otp", json={"identifier": u1_name}, timeout=15)
    fg_j = r_fg_send.json() if r_fg_send.ok else {}
    fg_otp = str(fg_j.get("demo_otp_hint") or "")
    r_fg_backdoor1 = s_guest.post(f"{BASE_URL}/api/auth/forgot-password/reset", json={"identifier": u1_name, "otp_code": "888888", "new_password": "Hacked@999"}, timeout=5)
    r_fg_backdoor2 = s_guest.post(f"{BASE_URL}/api/auth/reset-password", json={"identifier": u1_name, "method": "otp", "otp_code": "888888", "new_password": "Hacked@999"}, timeout=5)
    r_fg_ok = s_guest.post(f"{BASE_URL}/api/auth/forgot-password/reset", json={"identifier": u1_name, "otp_code": fg_otp, "new_password": "NewPass@2026", "confirm_password": "NewPass@2026"}, timeout=5)
    r_fg_reuse = s_guest.post(f"{BASE_URL}/api/auth/forgot-password/reset", json={"identifier": u1_name, "otp_code": fg_otp, "new_password": "Another@2026"}, timeout=5)
    r_fg_login_new = requests.post(f"{BASE_URL}/api/auth/login", json={"username": u1_name, "password": "NewPass@2026"}, timeout=5)
    # Restore password back to Test@1234 for browser E2E
    r_fg_send2 = s_guest.post(f"{BASE_URL}/api/auth/forgot-password/send-otp", json={"identifier": u1_name}, timeout=15)
    fg_otp2 = str((r_fg_send2.json() or {}).get("demo_otp_hint") or "")
    s_guest.post(f"{BASE_URL}/api/auth/forgot-password/reset", json={"identifier": u1_name, "otp_code": fg_otp2, "new_password": "Test@1234", "confirm_password": "Test@1234"}, timeout=5)
    rec(
        "Strict OTP Forgot Password (No 888888 Backdoor + Single-Use)",
        r_fg_send.status_code == 200 and len(fg_otp) == 6 and r_fg_backdoor1.status_code == 400 and r_fg_backdoor2.status_code == 400 and r_fg_ok.status_code == 200 and r_fg_reuse.status_code == 400 and r_fg_login_new.status_code == 200,
        f"send={r_fg_send.status_code}, bd1={r_fg_backdoor1.status_code}, bd2={r_fg_backdoor2.status_code}, reset={r_fg_ok.status_code}, reuse={r_fg_reuse.status_code}, new_login={r_fg_login_new.status_code}"
    )

    # 9. Dual-Shipper & Cargo Classification Enforcement (Oversized Mandatory vs Standard Suggested + Tier Lock)
    r_prods = requests.get(f"{BASE_URL}/api/home/products?limit=200", timeout=5).json()
    all_p = r_prods.get("products") or []
    heavy_p = next((p for p in all_p if p.get("cargo_class") == "oversized_heavy" or "tủ lạnh" in str(p.get("name", "")).lower() or "máy chủ" in str(p.get("name", "")).lower()), None)
    heavy_item = {"product_id": heavy_p["id"], "quantity": 1} if heavy_p else {"product_id": 0, "name": "Tủ Lạnh Side-by-Side 617L", "price": 24990000, "quantity": 1, "cargo_class": "oversized_heavy", "weight_kg": 90}
    r_rec_heavy = requests.post(f"{BASE_URL}/api/shipping/recommend-options", json={"items": [heavy_item]}, timeout=5).json()
    r_rec_std = requests.post(f"{BASE_URL}/api/shipping/recommend-options", json={"items": [{"name": "Chuột Gaming Wireless", "price": 850000, "quantity": 1, "cargo_class": "standard", "weight_kg": 0.4}]}, timeout=5).json()

    elig_tiers_h = [o.get("tier_code") for o in (r_rec_heavy.get("eligible_options") or [])]
    blk_tiers_h = [o.get("tier_code") for o in (r_rec_heavy.get("blocked_options") or [])]

    # Try invalid checkout forcing T1_STANDARD on oversized_heavy -> HTTP 400
    r_chk_bad = s_buyer1.post(f"{BASE_URL}/api/payment/qr-session/create", json={
        "buyer_id": r_b1.json()["user_profile"]["id"],
        "items": [heavy_item],
        "shipper_mode": "partner_fleet",
        "shipper_tier": "T1_STANDARD",
        "amount": 25000000
    }, timeout=5)
    # Valid checkout with SHOP_FLEET -> HTTP 200
    r_chk_ok = s_buyer1.post(f"{BASE_URL}/api/payment/qr-session/create", json={
        "buyer_id": r_b1.json()["user_profile"]["id"],
        "items": [heavy_item],
        "shipper_mode": "shop_fleet",
        "shipper_tier": "SHOP_FLEET",
        "amount": 25000000
    }, timeout=5)
    heavy_oid = (r_chk_ok.json() or {}).get("order_id") if r_chk_ok.ok else 0

    # Shipper RBAC & Tier Qualification
    r_sh_guest = s_guest.get(f"{BASE_URL}/api/shipper/dashboard", timeout=5)
    r_sh_buyer = s_buyer1.get(f"{BASE_URL}/api/shipper/dashboard", timeout=5)
    s_sh_t1 = requests.Session()
    s_sh_t1.post(f"{BASE_URL}/api/auth/login", json={"username": "shipper_t1", "password": "Shipper@2026"}, timeout=5)
    r_t1_try_heavy = s_sh_t1.post(f"{BASE_URL}/api/shipper/orders/{heavy_oid}/action", json={"action": "accept"}, timeout=5) if heavy_oid else None

    s_sh_t4 = requests.Session()
    s_sh_t4.post(f"{BASE_URL}/api/auth/login", json={"username": "shipper_pro", "password": "Shipper@2026"}, timeout=5)
    r_t4_dash = s_sh_t4.get(f"{BASE_URL}/api/shipper/dashboard", timeout=5)
    r_t4_ok = s_sh_t4.post(f"{BASE_URL}/api/shipper/orders/{heavy_oid}/action", json={"action": "complete_pod"}, timeout=5) if heavy_oid else None

    shipper_all_ok = (
        r_rec_heavy.get("enforcement_mode") == "mandatory"
        and "SHOP_FLEET" in elig_tiers_h and "T4_HEAVY_FREIGHT" in elig_tiers_h
        and "T1_STANDARD" in blk_tiers_h
        and r_rec_std.get("enforcement_mode") == "suggested"
        and r_chk_bad.status_code == 400
        and r_chk_ok.status_code == 200 and int(heavy_oid or 0) > 0
        and r_sh_guest.status_code == 401 and r_sh_buyer.status_code == 403
        and r_t1_try_heavy is not None and r_t1_try_heavy.status_code == 403
        and r_t4_dash.status_code == 200 and r_t4_ok is not None and r_t4_ok.status_code == 200
    )
    rec(
        "Dual-Shipper (Shop Fleet + 4-Tier Partner) & Cargo Mandatory Enforcement",
        shipper_all_ok,
        f"heavy_mode={r_rec_heavy.get('enforcement_mode')}, std_mode={r_rec_std.get('enforcement_mode')}, bad_chk={r_chk_bad.status_code}, ok_chk={r_chk_ok.status_code}, t1_blocked={r_t1_try_heavy.status_code if r_t1_try_heavy else 'N/A'}, t4_pod={r_t4_ok.status_code if r_t4_ok else 'N/A'}"
    )

    # 10. AI Completeness Audit (Store Chat AI Auto-Reply + PC Builder AI + Arbitration AI Triage)
    r_sc_ai = s_buyer1.post(f"{BASE_URL}/api/admin-dispute/store-chat/send", json={"session_id": b1_sid, "message": "Shop ơi tủ lạnh giao hàng lắp đặt thế nào ạ?"}, timeout=10)
    sc_ai_j = r_sc_ai.json() if r_sc_ai.ok else {}
    r_pc_ai = requests.post(f"{BASE_URL}/api/pc-builder/check-bottleneck", json={
        "parts": {
            "cpu": {"name": "Core i9-14900K", "score": 99, "tdp": 253, "socket": "LGA1700"},
            "gpu": {"name": "RTX 4080 Super", "score": 98, "tdp": 320},
            "mainboard": {"name": "Z790 AORUS", "socket": "LGA1700", "tdp": 45},
            "psu": {"name": "1000W Gold", "wattage": 1000}
        }
    }, timeout=10)
    pc_ai_j = r_pc_ai.json() if r_pc_ai.ok else {}
    rec(
        "AI Completeness (Store Chat Auto-Reply + PC Builder AI)",
        r_sc_ai.status_code == 200 and sc_ai_j.get("ai_replied") is True and len(str(sc_ai_j.get("ai_reply") or "")) > 20 and r_pc_ai.status_code == 200 and pc_ai_j.get("ok") and bool(pc_ai_j.get("ai_analysis")),
        f"store_chat_ai={sc_ai_j.get('ai_replied')}, pc_bottleneck={pc_ai_j.get('bottleneck_pct')}%"
    )

    # 11. Seller & IDOR & Arbitration RBAC Hardening
    r_sel_g = s_guest.post(f"{BASE_URL}/api/seller/products", json={"name": "Hack Prod", "price": 1000}, timeout=5)
    r_sel_b = s_buyer1.post(f"{BASE_URL}/api/seller/products", json={"name": "Hack Prod", "price": 1000}, timeout=5)
    r_sel_ord_spoof = s_buyer1.get(f"{BASE_URL}/api/seller/orders?role=admin", timeout=5)
    r_idor_sec = s_buyer1.post(f"{BASE_URL}/api/auth/update-security-profile", json={"user_id": 1, "full_name": "HACKED"}, timeout=5)
    r_arb_b = s_buyer1.post(f"{BASE_URL}/api/admin-dispute/disputes/1/resolve", json={"decision": "refund_buyer_100"}, timeout=5)
    rec(
        "Seller / IDOR / Arbitration RBAC Hardening",
        r_sel_g.status_code == 401 and r_sel_b.status_code == 403 and r_sel_ord_spoof.status_code == 403 and r_idor_sec.status_code == 403 and r_arb_b.status_code == 403,
        f"sel_guest={r_sel_g.status_code}, sel_buyer={r_sel_b.status_code}, ord_spoof={r_sel_ord_spoof.status_code}, idor={r_idor_sec.status_code}, arb_buyer={r_arb_b.status_code}"
    )

    # 12. Admin Living Ecosystem Bot Engine (RBAC + Toggle ON/OFF + Run Tick + Safe Purge)
    r_bot_g = s_guest.get(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/status", timeout=5)
    r_bot_b = s_buyer1.get(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/status", timeout=5)
    r_bot_on = s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/config", json={"enabled": True, "interval_sec": 60}, timeout=5)
    r_bot_tick = s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/run-tick", timeout=10)
    tick_j = r_bot_tick.json() if r_bot_tick.ok else {}
    tick_st = tick_j.get("stats") or {}
    r_bot_off = s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/config", json={"enabled": False}, timeout=5)
    r_bot_purge = s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/purge", timeout=10)
    purge_st = (r_bot_purge.json() or {}).get("stats") if r_bot_purge.ok else {}
    # Verify real human accounts still exist after purge
    r_adm_still_ok = s_admin.get(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/status", timeout=5)
    bot_ok = (
        r_bot_g.status_code == 401 and r_bot_b.status_code == 403
        and r_bot_on.status_code == 200 and (r_bot_on.json().get("config") or {}).get("enabled") is True
        and r_bot_tick.status_code == 200 and tick_st.get("bot_sellers", 0) >= 1 and tick_st.get("bot_buyers", 0) >= 1 and tick_st.get("bot_orders", 0) >= 1
        and r_bot_off.status_code == 200 and (r_bot_off.json().get("config") or {}).get("enabled") is False
        and r_bot_purge.status_code == 200 and purge_st.get("bot_sellers") == 0 and purge_st.get("bot_buyers") == 0 and purge_st.get("bot_orders") == 0
        and r_adm_still_ok.status_code == 200
    )
    rec(
        "Admin Ecosystem Bot (RBAC + ON/OFF + Run Tick + Safe Purge)",
        bot_ok,
        f"g={r_bot_g.status_code}, b={r_bot_b.status_code}, tick_stats={tick_st}, after_purge={purge_st}"
    )

    # 13. V20.7 Remaining RBAC Leaks Closed + Trade-In Ownership + Shop Code + Max 500 Users
    rbac_probes = [
        ("GET", "/api/settings/server-logs"),
        ("POST", "/api/settings/admin/events/toggle"),
        ("POST", "/api/settings/cat-assistant/save-key"),
        ("GET", "/api/admin-dispute/qa-bug-matrix"),
        ("GET", "/api/settings/json-file/events"),
        ("POST", "/api/settings/vendor-preload"),
        ("GET", "/api/settings/qa-bot-audit/export"),
        ("GET", "/api/settings/profile/1"),
    ]
    rbac_all_blocked = True
    rbac_details = []
    for meth, path in rbac_probes:
        rg = s_guest.request(meth, f"{BASE_URL}{path}", json={}, timeout=5)
        rb = s_buyer1.request(meth, f"{BASE_URL}{path}", json={}, timeout=5)
        if rg.status_code != 401 or rb.status_code != 403:
            rbac_all_blocked = False
            rbac_details.append(f"{path}(g={rg.status_code},b={rb.status_code})")
    r_top_g = s_guest.post(f"{BASE_URL}/api/settings/bank-wallet/topup", json={"user_id": 1, "amount": 500000}, timeout=5)
    r_top_b = s_buyer1.post(f"{BASE_URL}/api/settings/bank-wallet/topup", json={"user_id": 1, "amount": 500000}, timeout=5)
    if r_top_g.status_code != 401 or r_top_b.status_code != 403:
        rbac_all_blocked = False
        rbac_details.append(f"topup(g={r_top_g.status_code},b={r_top_b.status_code})")

    # Trade-in customer flow + anti-IDOR
    r_ti_my_g = s_guest.get(f"{BASE_URL}/api/trade-in/my-evaluations", timeout=5)
    r_ti_val = s_buyer1.post(f"{BASE_URL}/api/mobile/ai-trade-in-valuation", json={"device_hint": "RTX 3080 10GB", "condition_choice": "like_new"}, timeout=8)
    ti_ev_id = int((r_ti_val.json() or {}).get("evaluation_id") or 0) if r_ti_val.ok else 0
    r_ti_acc_g = s_guest.post(f"{BASE_URL}/api/mobile/ai-trade-in-accept", json={"user_id": 1, "evaluation_id": ti_ev_id}, timeout=5)
    r_ti_acc_b2 = s_buyer2.post(f"{BASE_URL}/api/mobile/ai-trade-in-accept", json={"evaluation_id": ti_ev_id}, timeout=5)
    r_ti_acc_b1 = s_buyer1.post(f"{BASE_URL}/api/mobile/ai-trade-in-accept", json={"evaluation_id": ti_ev_id}, timeout=5)
    r_ti_my_b1 = s_buyer1.get(f"{BASE_URL}/api/trade-in/my-evaluations", timeout=5)
    tradein_ok = (
        r_ti_my_g.status_code == 401
        and r_ti_val.status_code == 200 and ti_ev_id > 0
        and r_ti_acc_g.status_code == 401
        and r_ti_acc_b2.status_code == 403
        and r_ti_acc_b1.status_code == 200 and bool((r_ti_acc_b1.json() or {}).get("pickup_tracking_code"))
        and r_ti_my_b1.status_code == 200 and len((r_ti_my_b1.json() or {}).get("evaluations") or []) >= 1
    )

    # Shop code & Max 500 Users config
    r_home_sc = requests.get(f"{BASE_URL}/api/home/products?limit=5", timeout=5).json()
    first_sc = ((r_home_sc.get("stores") or [{}])[0]).get("shop_code") or ""
    r_sc_lu = requests.get(f"{BASE_URL}/api/seller/store-by-code/{first_sc or 'NXS-0001'}", timeout=5)
    r_cap500 = s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/config", json={"enabled": False, "max_bot_buyers": 500, "max_bot_sellers": 150}, timeout=5)
    cap_cfg = (r_cap500.json() or {}).get("config") if r_cap500.ok else {}
    # Restore sensible defaults cleanly
    s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/config", json={"enabled": False, "max_bot_buyers": 50, "max_bot_sellers": 20}, timeout=5)

    v207_api_ok = (
        rbac_all_blocked
        and tradein_ok
        and first_sc.startswith("NXS-")
        and r_sc_lu.status_code == 200
        and int(cap_cfg.get("max_bot_buyers") or 0) == 500
        and int(cap_cfg.get("max_bot_sellers") or 0) == 150
    )
    rec(
        "V20.7 Remaining RBAC Leaks Closed + Trade-In Anti-IDOR + Shop Code + Max 500 Users",
        v207_api_ok,
        f"rbac_clean={rbac_all_blocked}({rbac_details}), tradein_ok={tradein_ok}, shop_code={first_sc}, cap500={cap_cfg.get('max_bot_buyers')}/{cap_cfg.get('max_bot_sellers')}"
    )

    # 14. V20.8 Cross-Site Bot Sync (Auction Ledger Consistency) + Anti-Spam & Anti-Exploit Shield
    r_auc_before = requests.get(f"{BASE_URL}/api/auctions/list", timeout=5).json()
    std_aucs = r_auc_before.get("standard_auctions") or []
    auc_ledger_consistent = bool(std_aucs) and all(
        (int(a.get("total_bids") or 0) == 0 or len(a.get("bids") or []) >= 1) for a in std_aucs
    )
    sum_bids_before = sum(int(a.get("total_bids") or 0) for a in std_aucs)
    s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/run-tick", timeout=10)
    r_auc_after = requests.get(f"{BASE_URL}/api/auctions/list", timeout=5).json()
    sum_bids_after = sum(int(a.get("total_bids") or 0) for a in (r_auc_after.get("standard_auctions") or []))
    bot_bid_synced = sum_bids_after > sum_bids_before
    s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/purge", timeout=10)

    # Anti-Exploit & Anti-Spam proofs
    r_chk_exploit = s_buyer1.post(f"{BASE_URL}/api/settings/daily-checkin", json={"force_next_day": True}, timeout=5)
    r_ref_g = s_guest.post(f"{BASE_URL}/api/minigame/reflex-arena/claim", json={"hits": 999}, timeout=5)
    r_auc_g = s_guest.post(f"{BASE_URL}/api/auctions/bid", json={"auction_id": 1, "bid_amount": 99999999}, timeout=5)
    r_top_neg = s_buyer1.post(f"{BASE_URL}/api/settings/bank-wallet/topup", json={"amount": -50000}, timeout=5)
    r_top_huge = s_buyer1.post(f"{BASE_URL}/api/settings/bank-wallet/topup", json={"amount": 999999999}, timeout=5)
    r_neg_qty = s_buyer1.post(f"{BASE_URL}/api/payment/qr-session/create", json={"amount": 500000, "items": [{"product_id": 1, "quantity": -5}]}, timeout=5)
    r_xss_chat = s_buyer1.post(f"{BASE_URL}/api/admin-dispute/store-chat/send", json={"session_id": b1_sid, "message": "<script>alert(1)</script>"}, timeout=5)
    # Trigger duplicate spam block (3 identical rapid messages -> 429)
    dup_payload = {"session_id": b1_sid, "message": "SPAM_FLOOD_TEST_208"}
    s_buyer1.post(f"{BASE_URL}/api/admin-dispute/store-chat/send", json=dup_payload, timeout=5)
    s_buyer1.post(f"{BASE_URL}/api/admin-dispute/store-chat/send", json=dup_payload, timeout=5)
    r_dup_spam = s_buyer1.post(f"{BASE_URL}/api/admin-dispute/store-chat/send", json=dup_payload, timeout=5)
    r_as_g = s_guest.get(f"{BASE_URL}/api/admin-dispute/anti-spam/status", timeout=5)
    r_as_b = s_buyer1.get(f"{BASE_URL}/api/admin-dispute/anti-spam/status", timeout=5)
    r_as_a = s_admin.get(f"{BASE_URL}/api/admin-dispute/anti-spam/status", timeout=5)

    v208_ok = (
        auc_ledger_consistent
        and bot_bid_synced
        and r_chk_exploit.status_code == 403
        and r_ref_g.status_code == 401
        and r_auc_g.status_code == 401
        and r_top_neg.status_code == 400
        and r_top_huge.status_code == 400
        and r_neg_qty.status_code == 400
        and r_xss_chat.status_code == 400
        and r_dup_spam.status_code == 429
        and r_as_g.status_code == 401 and r_as_b.status_code == 403 and r_as_a.status_code == 200
    )
    rec(
        "V20.8 Auction Bot Sync + Anti-Spam/Rate-Limit/Anti-Exploit Defense",
        v208_ok,
        f"ledger_ok={auc_ledger_consistent}, bot_bid={sum_bids_before}->{sum_bids_after}, chk_403={r_chk_exploit.status_code}, ref_401={r_ref_g.status_code}, auc_401={r_auc_g.status_code}, top={r_top_neg.status_code}/{r_top_huge.status_code}, qty={r_neg_qty.status_code}, xss={r_xss_chat.status_code}, spam429={r_dup_spam.status_code}, shield={r_as_g.status_code}/{r_as_b.status_code}/{r_as_a.status_code}"
    )

    # 15. V20.9 Real-Time VN Clock, Dynamic Live Price Tracker, Admin-Only Demo RBAC, Cancel/Dispute Bot & Full-Site Pulse
    r_bot_def = s_admin.get(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/status", timeout=6).json()
    tr_def = r_bot_def.get("traffic_24_7") or {}
    clock_real_ok = (
        tr_def.get("traffic_mode") == "auto_24_7"
        and tr_def.get("vn_hour") == tr_def.get("real_vn_hour")
        and tr_def.get("is_manual_override") is False
    )

    r_mt_g = s_guest.get(f"{BASE_URL}/api/market-tracker/overview?product_id=1", timeout=6).json()
    r_mt_b = s_buyer1.get(f"{BASE_URL}/api/market-tracker/overview?product_id=1", timeout=6).json()
    r_mt_a = s_admin.get(f"{BASE_URL}/api/market-tracker/overview?product_id=1", timeout=6).json()
    today_vn = (r_mt_a.get("vn_tech_index") or {}).get("today_vn") or ""
    hist_a = r_mt_a.get("history") or []
    latest_date_ok = bool(today_vn and hist_a and str(hist_a[-1].get("date_str")) == today_vn)
    admin_flag_ok = (r_mt_g.get("is_admin") is False) and (r_mt_b.get("is_admin") is False) and (r_mt_a.get("is_admin") is True)

    r_sim_g = s_guest.post(f"{BASE_URL}/api/market-tracker/simulate-flash-drop", json={"product_id": 1}, timeout=6)
    r_sim_b = s_buyer1.post(f"{BASE_URL}/api/market-tracker/simulate-flash-drop", json={"product_id": 1}, timeout=6)
    r_wsim_g = s_guest.post(f"{BASE_URL}/api/compare/wishlist-simulate-drop", json={"product_id": 1}, timeout=6)
    r_wsim_b = s_buyer1.post(f"{BASE_URL}/api/compare/wishlist-simulate-drop", json={"product_id": 1}, timeout=6)
    r_adv_g = s_guest.post(f"{BASE_URL}/api/tracking/advance-stage", json={"order_id": 1, "target_stage": "COMPLETED"}, timeout=6)
    r_adv_b = s_buyer1.post(f"{BASE_URL}/api/tracking/advance-stage", json={"order_id": 1, "target_stage": "COMPLETED"}, timeout=6)
    demo_rbac_ok = (
        r_sim_g.status_code == 401 and r_sim_b.status_code == 403
        and r_wsim_g.status_code == 401 and r_wsim_b.status_code == 403
        and r_adv_g.status_code == 401 and r_adv_b.status_code == 403
    )

    # Trigger 2 full sweeps -> verify real reviews, cancellations/disputes, and public live-market-pulse
    s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/run-tick", timeout=10)
    r_sw2 = s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/run-tick", timeout=10).json()
    sw_stats = r_sw2.get("stats") or {}
    bot_diverse_ok = (
        int(sw_stats.get("total_reviews") or 0) >= 1
        and (int(sw_stats.get("cancelled_orders") or 0) >= 1 or int(sw_stats.get("open_disputes") or 0) + int(sw_stats.get("resolved_disputes") or 0) >= 1)
    )
    r_pulse = s_guest.get(f"{BASE_URL}/api/home/live-market-pulse", timeout=6)
    pulse_j = r_pulse.json() if r_pulse.ok else {}
    pulse_txt = json.dumps(pulse_j, ensure_ascii=False)
    pulse_ok = (
        r_pulse.status_code == 200
        and pulse_j.get("ok") is True
        and len(pulse_j.get("events") or []) >= 3
        and "@member.nexora.local" not in pulse_txt
        and "password" not in pulse_txt.lower()
    )
    s_admin.post(f"{BASE_URL}/api/admin-dispute/ecosystem-bot/purge", timeout=10)

    v209_api_ok = clock_real_ok and latest_date_ok and admin_flag_ok and demo_rbac_ok and bot_diverse_ok and pulse_ok
    rec(
        "V20.9 Real VN Clock + Dynamic Live Price Tracker + Admin-Only Demo RBAC + Diverse Bot & Full-Site Pulse",
        v209_api_ok,
        f"clock_real={clock_real_ok}(h={tr_def.get('vn_hour')}/{tr_def.get('real_vn_hour')}), today={today_vn}(ok={latest_date_ok}), admin_flag={admin_flag_ok}, demo_rbac={demo_rbac_ok}, diverse={bot_diverse_ok}(rev={sw_stats.get('total_reviews')},can={sw_stats.get('cancelled_orders')},disp={sw_stats.get('open_disputes')}/{sw_stats.get('resolved_disputes')}), pulse={pulse_ok}"
    )

    report["api_checks"] = checks
    return u1_name, u2_name, heavy_oid


def run_real_chrome_responsive_and_e2e(report, u1_name, u2_name):
    print("\n=== [PHASE 2] REAL HEADLESS CHROME UI, CSS RESPONSIVE (MOBILE/TABLET/DESKTOP) & INTERACTIVE E2E ===", flush=True)
    chrome_exe = find_chrome_exe()
    if not chrome_exe:
        raise RuntimeError("Chrome/Edge executable not found for honest browser test!")

    user_data_dir = tempfile.mkdtemp(prefix="nexora_chrome_qa_")
    proc = subprocess.Popen(
        [
            chrome_exe,
            "--headless=new",
            f"--remote-debugging-port={CDP_PORT}",
            f"--user-data-dir={user_data_dir}",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--window-size=1440,900",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        # Wait for CDP target
        ws_url = None
        for _ in range(40):
            try:
                targets = requests.get(f"http://127.0.0.1:{CDP_PORT}/json", timeout=2).json()
                for t in targets:
                    if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                        ws_url = t["webSocketDebuggerUrl"]
                        break
                if ws_url:
                    break
            except Exception:
                time.sleep(0.25)
        if not ws_url:
            raise RuntimeError("CDP WebSocket target not available")

        cdp = MinimalCdpClient(ws_url, timeout=20.0)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Network.enable")

        def navigate_and_wait(url, width, height, wait_s=1.35):
            cdp.events.clear()
            cdp.call("Emulation.setDeviceMetricsOverride", {
                "width": width,
                "height": height,
                "deviceScaleFactor": 1,
                "mobile": width < 600,
            })
            cdp.call("Page.navigate", {"url": url})
            time.sleep(wait_s)
            cdp.drain_events(0.35)

            js_exceptions = []
            failed_local_reqs = []
            cdn_reqs = []
            for ev in cdp.events:
                m = ev.get("method")
                p = ev.get("params") or {}
                if m == "Runtime.exceptionThrown":
                    det = p.get("exceptionDetails") or {}
                    txt = (det.get("exception") or {}).get("description") or det.get("text") or "JS Exception"
                    js_exceptions.append(txt[:220])
                elif m == "Network.responseReceived":
                    resp = p.get("response") or {}
                    r_url = str(resp.get("url") or "")
                    st = int(resp.get("status") or 200)
                    if any(dom in r_url.lower() for dom in ("cdn.jsdelivr.net", "cdnjs.cloudflare.com", "unpkg.com")):
                        cdn_reqs.append(r_url)
                    if r_url.startswith(BASE_URL) and st >= 400 and "/api/admin-dispute/store-chat" not in r_url and "/api/admin-dispute/finance-policy" not in r_url and "/api/auth/" not in r_url:
                        failed_local_reqs.append(f"HTTP {st} {r_url}")

            metrics = cdp.eval_js("""
            (() => {
                const sw = document.documentElement.scrollWidth;
                const iw = window.innerWidth;
                const imgs = Array.from(document.querySelectorAll('img')).filter(im => {
                    const cs = window.getComputedStyle(im);
                    return cs.display !== 'none' && cs.visibility !== 'hidden' && im.offsetWidth > 0;
                });
                const brokenImgs = imgs.filter(im => im.complete && im.naturalWidth === 0).map(im => im.getAttribute('src'));
                const btns = Array.from(document.querySelectorAll('button, a.btn')).filter(b => b.offsetWidth > 0 && b.offsetHeight > 0).length;
                return {
                    scrollWidth: sw,
                    innerWidth: iw,
                    overflowPx: Math.max(0, sw - iw),
                    brokenImgs: brokenImgs.slice(0, 5),
                    visibleButtons: btns,
                    title: document.title
                };
            })()
            """)
            return metrics or {}, js_exceptions, failed_local_reqs, cdn_reqs

        # Login as Admin inside Chrome first so admin-center can also be inspected cleanly
        navigate_and_wait(f"{BASE_URL}/services/auth/auth.html", 1440, 900, 1.0)
        cdp.eval_js("""
        (async () => {
            const r = await fetch('/api/mobile/auth-login', {
                method: 'POST', credentials: 'include',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({action: 'login', identifier: 'quantri@nivida.vn', password: 'Nivida@2026'})
            });
            const d = await r.json();
            if (d && d.user_profile && typeof setAuthUser === 'function') setAuthUser(d.user_profile);
            return Boolean(d && d.ok);
        })()
        """)

        # 2A. Responsive & CSS Audit across Mobile (390x844), Tablet (768x1024), Desktop (1440x900)
        pages_responsive = [
            "/services/home/index.html",
            "/services/product/product-detail.html?id=1",
            "/services/auction/auction.html",
            "/services/market_tracker/price-tracker.html",
            "/services/settings/settings.html",
            "/services/vouchers_deals/vouchers.html",
            "/services/minigame/farm.html",
            "/services/minigame/minigame.html",
            "/services/pc_builder/pc-builder.html",
            "/services/cart_checkout/cart.html",
            "/services/cart_checkout/checkout.html",
            "/services/cart_checkout/bank.html",
            "/services/order_tracking/tracking.html",
            "/services/order_tracking/shipper.html",
            "/services/warranty/warranty-check.html",
            "/services/legal/legal-docs.html",
            "/services/auth/seller-auth.html",
            "/services/mobile/mobile-app.html",
            "/services/admin_dispute/admin-center.html",
            "/services/admin_dispute/arbitration-court.html",
            "/services/admin_dispute/trade-in-manager.html",
        ]
        viewports = [
            ("Mobile-390x844", 390, 844),
            ("Tablet-768x1024", 768, 1024),
            ("Desktop-1440x900", 1440, 900),
        ]

        responsive_results = []
        for pg in pages_responsive:
            for vp_name, vw, vh in viewports:
                m, js_ex, bad_reqs, cdn_hits = navigate_and_wait(f"{BASE_URL}{pg}", vw, vh, 0.95)
                ov = int(m.get("overflowPx", 999))
                broken = m.get("brokenImgs") or []
                ok = (ov <= 6) and (len(js_ex) == 0) and (len(bad_reqs) == 0) and (len(cdn_hits) == 0) and (len(broken) == 0)
                responsive_results.append({
                    "page": pg, "viewport": vp_name, "passed": ok,
                    "overflow_px": ov, "visible_buttons": m.get("visibleButtons", 0),
                    "js_exceptions": js_ex, "failed_reqs": bad_reqs, "cdn_hits": cdn_hits, "broken_imgs": broken,
                })
                if not ok:
                    print(f"  [FAIL] {vp_name} {pg} -> overflow={ov}px, js_ex={js_ex}, bad_reqs={bad_reqs}, cdn={cdn_hits}, broken_imgs={broken}", flush=True)
        passed_resp = sum(1 for r in responsive_results if r["passed"])
        print(f"  [SUMMARY] Responsive & CSS Audit: {passed_resp}/{len(responsive_results)} viewport-page checks PASSED", flush=True)
        report["responsive_checks"] = responsive_results

        # 2B. Interactive E2E Browser Tests (REAL clicks, REAL events, REAL reloads!)
        e2e_checks = []

        def rec_e2e(name, ok, detail):
            e2e_checks.append({"name": name, "passed": bool(ok), "detail": str(detail)})
            print(f"  [{'PASS' if ok else 'FAIL'}] E2E {name}: {detail}", flush=True)

        # E2E-1: Header Theme Palette + Visual Image Search + Fast Pixel Color Loupe + Hotkeys + Cat AI Commands
        navigate_and_wait(f"{BASE_URL}/services/home/index.html", 1440, 900, 1.4)

        # Header Palette click -> cyberpunk_neon
        skin_after = cdp.eval_js("""
        (() => {
            const btn = document.querySelector('#headerColorToneDropdown button[onclick*="cyberpunk_neon"]');
            if (btn) btn.click();
            return document.documentElement.getAttribute('data-nv-skin');
        })()
        """)
        rec_e2e("Header Color Tone Switcher", skin_after == "cyberpunk_neon", f"data-nv-skin={skin_after}")

        # Header non-overlap + Compact Circular Cat FAB + Refined Tucked Cat (V19.7)
        v197_home_res = cdp.eval_js("""
        (async () => {
            const hdr = document.getElementById('mainHeader');
            const mainEl = document.querySelector('main');
            const firstChild = mainEl ? mainEl.firstElementChild : null;
            const hdrBot = hdr ? Math.round(hdr.getBoundingClientRect().bottom) : 0;
            const firstTop = firstChild ? Math.round(firstChild.getBoundingClientRect().top) : 0;

            const fab = document.getElementById('nvUnifiedHubToggleBtn');
            const fabRect = fab ? fab.getBoundingClientRect() : {width: 999, height: 999};
            const fabSvg = Boolean(fab && fab.querySelector('svg.nv-cat-fab-svg'));
            const noDupWarrantyBtn = !document.getElementById('nvxHeaderWarrantyPassportBtn');

            if (window.__nividaCatInstance && typeof window.__nividaCatInstance.tuckCatBehindChat === 'function') {
                await window.__nividaCatInstance.tuckCatBehindChat();
            } else if (typeof tuckCatBehindChat === 'function') {
                tuckCatBehindChat();
                await new Promise(r => setTimeout(r, 1100));
            }
            const catTuckedState = window.__nividaCatInstance ? window.__nividaCatInstance.state : '';
            if (window.__nividaCatInstance && typeof window.__nividaCatInstance.summonCatBackOut === 'function') {
                await window.__nividaCatInstance.summonCatBackOut();
            }
            const gapPx = firstTop - hdrBot;

            return {
                hdrBot, firstTop, gapPx, noOverlap: gapPx >= -1 && gapPx <= 48,
                fabW: Math.round(fabRect.width), fabH: Math.round(fabRect.height),
                fabCompact: fabRect.width <= 64 && fabRect.height <= 64,
                fabSvg, noDupWarrantyBtn, catTuckedState
            };
        })()
        """)
        rec_e2e(
            "V19.7 Header Non-Overlap & Compact Circular Cat FAB + Refined Tucked Cat",
            isinstance(v197_home_res, dict) and v197_home_res.get("noOverlap") and v197_home_res.get("fabCompact") and v197_home_res.get("fabSvg") and v197_home_res.get("noDupWarrantyBtn") and v197_home_res.get("catTuckedState") == "TUCKED_BEHIND_CHAT",
            str(v197_home_res)
        )

        # Visual Image Search modal: Default Drag & Drop + Live Camera Tab + Sample Search (V19.7)
        vis_res = cdp.eval_js("""
        (async () => {
            const b = document.getElementById('headerImageSearchBtn');
            if (!b) return {err: 'missing headerImageSearchBtn'};
            b.click();
            await new Promise(r => setTimeout(r, 180));
            const dropPane = document.getElementById('nvxVisualDropPane');
            const camPane = document.getElementById('nvxVisualCamPane');
            const dropZone = document.getElementById('nvxVisualDropZone');
            const defaultDropVisible = Boolean(dropPane && !dropPane.classList.contains('d-none') && camPane && camPane.classList.contains('d-none') && dropZone);

            // Switch to Camera tab & verify video/capture UI exists
            const camTabBtn = document.getElementById('nvxVisualCamTabBtn');
            if (camTabBtn) camTabBtn.click();
            await new Promise(r => setTimeout(r, 250));
            const camVisible = Boolean(camPane && !camPane.classList.contains('d-none') && document.getElementById('nvxVisualCamVideo') && document.getElementById('nvxVisualCamCaptureBtn'));

            // Switch back to Drag-Drop tab cleanly
            const dropTabBtn = document.getElementById('nvxVisualDropTabBtn');
            if (dropTabBtn) dropTabBtn.click();
            await new Promise(r => setTimeout(r, 120));

            const sBtn = document.querySelector('#nvxImageSearchModal button[onclick*="gpu"]');
            if (sBtn) sBtn.click();
            let cards = 0;
            for (let i = 0; i < 18; i++) {
                await new Promise(r => setTimeout(r, 200));
                cards = document.querySelectorAll('#nvxVisualSearchResultsGrid a').length;
                if (cards >= 3) break;
            }
            if (typeof closeVisualImageSearchModal === 'function') closeVisualImageSearchModal();
            else document.getElementById('nvxImageSearchModal')?.remove();
            return {defaultDropVisible, camVisible, cards};
        })()
        """)
        rec_e2e(
            "V19.7 Visual Image Search (Default Drag-Drop + Camera Tab + Results)",
            isinstance(vis_res, dict) and vis_res.get("defaultDropVisible") and vis_res.get("camVisible") and vis_res.get("cards", 0) >= 3,
            str(vis_res)
        )

        # Cat AI Commands: switch style (matcha), font size (large), icon pack (set_1)
        cat_cmd_res = cdp.eval_js("""
        (async () => {
            if (!window.__nividaCatInstance) return {err: 'no cat instance'};
            await window.__nividaCatInstance.sendCommandToCat('đổi giao diện matcha');
            await new Promise(r => setTimeout(r, 350));
            const skin1 = document.documentElement.getAttribute('data-nv-skin');
            await window.__nividaCatInstance.sendCommandToCat('tăng cỡ chữ lên lớn');
            await new Promise(r => setTimeout(r, 350));
            const font1 = document.documentElement.getAttribute('data-font-scale');
            await window.__nividaCatInstance.sendCommandToCat('đổi bộ icon 1');
            await new Promise(r => setTimeout(r, 450));
            const icon1 = localStorage.getItem('nvx_active_icon_set');
            // Reset font & icon pack cleanly
            await window.__nividaCatInstance.sendCommandToCat('đổi bộ icon mặc định');
            if (typeof applyGlobalFontScale === 'function') applyGlobalFontScale('normal', false);
            return {skin1, font1, icon1};
        })()
        """)
        rec_e2e(
            "Cat AI Commands (Style + Font Size + Icon Pack)",
            isinstance(cat_cmd_res, dict) and cat_cmd_res.get("skin1") == "matcha_zen_light" and cat_cmd_res.get("font1") == "large" and cat_cmd_res.get("icon1") == "set_1",
            str(cat_cmd_res)
        )

        # Fast Pixel Color Loupe Reader + Alt+/ Hotkeys Modal
        loupe_res = cdp.eval_js("""
        (async () => {
            if (typeof toggleHoverColorInspector === 'function') toggleHoverColorInspector(true, false);
            const target = document.getElementById('globalSearchBtn') || document.querySelector('.btn-nvidia');
            const rect = target.getBoundingClientRect();
            document.dispatchEvent(new MouseEvent('mousemove', {clientX: rect.left + 8, clientY: rect.top + 8, bubbles: true}));
            target.dispatchEvent(new MouseEvent('mousemove', {clientX: rect.left + 8, clientY: rect.top + 8, bubbles: true}));
            await new Promise(r => setTimeout(r, 220));
            const loupe = document.getElementById('nvxPixelColorLoupe');
            const visible = Boolean(loupe && loupe.style.display === 'block');
            const colorTxt = (document.getElementById('nvxLoupeColorName') || {}).textContent || '';
            const metaTxt = (document.getElementById('nvxLoupeMeta') || {}).textContent || '';
            if (typeof toggleHoverColorInspector === 'function') toggleHoverColorInspector(false, false);

            // Test Alt+/ hotkey
            document.dispatchEvent(new KeyboardEvent('keydown', {key: '/', altKey: true, bubbles: true}));
            await new Promise(r => setTimeout(r, 120));
            const hkModal = Boolean(document.getElementById('nvxHotkeysGuideModal'));
            document.getElementById('nvxHotkeysGuideModal')?.remove();
            return {visible, colorTxt, metaTxt, hkModal};
        })()
        """)
        rec_e2e(
            "Fast Pixel Color Reader & Alt+/ Accessibility Hotkey",
            isinstance(loupe_res, dict) and loupe_res.get("visible") and bool(loupe_res.get("colorTxt")) and "#" in str(loupe_res.get("metaTxt")) and loupe_res.get("hkModal"),
            str(loupe_res)
        )

        # E2E-2: Settings 14-Slot Per-Icon Switches
        navigate_and_wait(f"{BASE_URL}/services/settings/settings.html", 1440, 900, 1.3)
        icon_ui = cdp.eval_js("""
        (async () => {
            const cnt = document.querySelectorAll('.nvx-slot-mode-toggle').length;
            const packs = document.querySelectorAll('[data-icon-pack-btn]').length;
            const sw = document.getElementById('slotModeSwitch_nav_bank');
            if (!sw) return {cnt, packs, err: 'missing switch'};
            sw.click();
            await new Promise(r => setTimeout(r, 400));
            const checkedAfter = document.getElementById('slotModeSwitch_nav_bank')?.checked;
            // Restore back to default
            if (checkedAfter) {
                document.getElementById('slotModeSwitch_nav_bank').click();
                await new Promise(r => setTimeout(r, 300));
            }
            return {cnt, packs, checkedAfter};
        })()
        """)
        rec_e2e(
            "Settings 5 Icon Packs & 14 Per-Slot Toggle Switches",
            isinstance(icon_ui, dict) and icon_ui.get("cnt") == 14 and icon_ui.get("packs") == 5 and icon_ui.get("checkedAfter") is True,
            str(icon_ui)
        )

        # E2E-3: Chat Reload Persistence (F5) & Zero-Leak on Logout in Real Browser
        navigate_and_wait(f"{BASE_URL}/services/home/index.html", 1440, 900, 1.1)
        marker = f"E2E_CAT_PERSIST_{int(time.time())}"
        cdp.eval_js(f"""
        (async () => {{
            const r = await fetch('/api/mobile/auth-login', {{
                method: 'POST', credentials: 'include',
                headers: {{'Content-Type': 'application/json'}},
                body: JSON.stringify({{action: 'login', identifier: '{u1_name}', password: 'Test@1234'}})
            }});
            const d = await r.json();
            if (d && d.user_profile && typeof setAuthUser === 'function') setAuthUser(d.user_profile);
            await window.__nividaCatInstance.sendCommandToCat('xin chao {marker}');
            await new Promise(r => setTimeout(r, 450));
            return true;
        }})()
        """)
        # Real page reload! Click compact Cat Icon FAB to open hub and verify persisted chat history!
        navigate_and_wait(f"{BASE_URL}/services/home/index.html", 1440, 900, 1.4)
        after_reload_has = cdp.eval_js(f"""
        (() => {{
            const dock = document.getElementById('nvUnifiedHubDock');
            if (dock && dock.classList.contains('d-none')) {{
                document.getElementById('nvUnifiedHubToggleBtn')?.click();
            }}
            const txt = (document.getElementById('nvxCatChatHistoryBox') || {{}}).innerText || '';
            return txt.includes('{marker}');
        }})()
        """)
        # Logout & verify zero chat leak
        cdp.eval_js("if (typeof logoutUser === 'function') logoutUser();")
        time.sleep(1.1)
        navigate_and_wait(f"{BASE_URL}/services/home/index.html", 1440, 900, 1.1)
        after_logout_leaked = cdp.eval_js(f"""
        (() => {{
            const domTxt = (document.getElementById('nvxCatChatHistoryBox') || {{}}).innerText || '';
            let lsLeaked = false;
            for (let i = 0; i < localStorage.length; i++) {{
                const k = localStorage.key(i);
                if (k && k.startsWith('nvx_cat_chat_') && String(localStorage.getItem(k)).includes('{marker}')) lsLeaked = true;
            }}
            return domTxt.includes('{marker}') || lsLeaked || Boolean(getAuthUser());
        }})()
        """)
        rec_e2e(
            "Chat Persists on F5 Reload & Zero-Leak After Logout",
            after_reload_has is True and after_logout_leaked is False,
            f"persisted_on_reload={after_reload_has}, leaked_after_logout={after_logout_leaked}"
        )

        # E2E-3B (V19.7): As Guest (logged out!), Warranty page syncs Header/Footer, leaks ZERO serials/PII, zero CSS clipping!
        navigate_and_wait(f"{BASE_URL}/services/warranty/warranty-check.html", 1440, 900, 1.3)
        warr_guest_res = cdp.eval_js("""
        (async () => {
            const hasHdr = Boolean(document.getElementById('mainHeader'));
            const hasFtr = Boolean(document.querySelector('footer.nvidia-unified-footer'));
            const hdrBot = hasHdr ? Math.round(document.getElementById('mainHeader').getBoundingClientRect().bottom) : 0;
            const mainTop = document.querySelector('main') ? Math.round(document.querySelector('main').getBoundingClientRect().top) : 0;
            const chipHtml = (document.getElementById('availableSerialChipsBox') || {}).innerText || '';
            const leakedSerialsToGuest = chipHtml.includes('NX-SN-');
            const hasDevJargon = document.body.innerText.includes('user_hardware_garage') || document.body.innerText.includes('HARDWARE PASSPORT');

            // Search a real serial as Guest -> must show masked owner & zero bottom clipping of hash box!
            document.getElementById('warrantySerialInput').value = 'NX-SN-2026-18718982';
            await submitWarrantySerialLookup(null);
            for (let i = 0; i < 15; i++) {
                const curOwner = (document.getElementById('ppOwnerName') || {}).textContent || '';
                if (curOwner && curOwner !== '-') break;
                await new Promise(r => setTimeout(r, 200));
            }
            const ownerTxt = (document.getElementById('ppOwnerName') || {}).textContent || '';
            const cardRect = document.getElementById('passport3DCard').getBoundingClientRect();
            const hashRect = document.getElementById('ppMerkleRootHash').getBoundingClientRect();
            const hashNotClipped = hashRect.bottom <= cardRect.bottom + 2 && hashRect.height > 12;
            const ownerMasked = ownerTxt.includes('ẩn') || ownerTxt.includes('chính hãng');
            const noB2bText = !document.body.innerText.includes('Đấu Thầu Doanh Nghiệp B2B');
            return {hasHdr, hasFtr, noOverlap: mainTop >= hdrBot - 1, leakedSerialsToGuest, hasDevJargon, ownerMasked, hashNotClipped, noB2bText, ownerTxt};
        })()
        """)
        rec_e2e(
            "V19.7 Warranty Page (Header/Footer Sync + Guest Zero-Leak + No Hash Clip + Friendly Copy)",
            isinstance(warr_guest_res, dict) and warr_guest_res.get("hasHdr") and warr_guest_res.get("hasFtr") and warr_guest_res.get("noOverlap") and (not warr_guest_res.get("leakedSerialsToGuest")) and (not warr_guest_res.get("hasDevJargon")) and warr_guest_res.get("ownerMasked") and warr_guest_res.get("hashNotClipped") and warr_guest_res.get("noB2bText"),
            str(warr_guest_res)
        )

        # E2E-4: Mobile WebApp Login -> Send OTP -> Open In-App Web Gateway -> Verify Web Portal IS LOGGED IN!
        navigate_and_wait(f"{BASE_URL}/services/mobile/mobile-app.html", 390, 844, 1.3)
        mobile_sso_res = cdp.eval_js(f"""
        (async () => {{
            document.getElementById('nxAuthIdentifierInput').value = '{u2_name}';
            document.getElementById('nxAuthPasswordInput').value = 'Test@1234';
            await submitMobileAuthForm('login');
            await new Promise(r => setTimeout(r, 400));

            await sendMobileSecurityOtp();
            await new Promise(r => setTimeout(r, 500));
            const otpBannerTxt = (document.getElementById('nxMobileOtpStatusBanner') || {{}}).innerText || '';
            const otpInpVal = (document.getElementById('nxOtpCodeInput') || {{}}).value || '';

            await openInAppWebGateway('/services/home/index.html', 'Toàn Sàn Nexora Mall');
            await new Promise(r => setTimeout(r, 1700));
            const ifr = document.getElementById('nxWebGatewayIframe');
            let webAuthUser = null;
            try {{
                webAuthUser = ifr && ifr.contentWindow && typeof ifr.contentWindow.getAuthUser === 'function'
                    ? ifr.contentWindow.getAuthUser()
                    : null;
            }} catch (e) {{}}
            return {{
                otpBannerOk: otpBannerTxt.includes('OTP') || otpBannerTxt.includes('mã'),
                otpCodeLen: otpInpVal.length,
                webLoggedInUsername: webAuthUser ? webAuthUser.username : null
            }};
        }})()
        """)
        rec_e2e(
            "Mobile WebApp OTP Send & In-App Web Gateway SSO Login Sync",
            isinstance(mobile_sso_res, dict) and mobile_sso_res.get("otpBannerOk") and mobile_sso_res.get("otpCodeLen") == 6 and mobile_sso_res.get("webLoggedInUsername") == u2_name,
            str(mobile_sso_res)
        )

        # E2E-5: Checkout Live Cargo Classification & Dual-Shipper Picker UI (with real cart item, NO hardcoded demo inputs!)
        navigate_and_wait(f"{BASE_URL}/services/cart_checkout/checkout.html", 1440, 900, 1.0)
        cdp.eval_js("""
        (() => {
            localStorage.setItem('nvidia_cart', JSON.stringify([{
                id: 1, product_id: 1, name: 'RTX 4090 Flagship 24GB', price: 45990000, quantity: 1, unit: 'Chiếc', warranty: '36 tháng'
            }]));
            if (typeof initCheckoutPage === 'function') initCheckoutPage();
        })()
        """)
        time.sleep(1.1)
        chk_ship_res = cdp.eval_js("""
        (async () => {
            for (let i = 0; i < 15; i++) {
                if (document.querySelectorAll('#chkShipperOptionsGrid > div').length >= 2) break;
                await new Promise(r => setTimeout(r, 200));
            }
            const card = document.getElementById('chkCargoShipperPolicyCard');
            const badge = (document.getElementById('chkCargoClassBadge') || {}).textContent || '';
            const enf = (document.getElementById('chkCargoEnforcementBadge') || {}).textContent || '';
            const optCards = document.querySelectorAll('#chkShipperOptionsGrid > div').length;
            const noHardcodedName = (document.getElementById('chkCustomerName')?.value || '') !== 'Nguyễn Văn Khách';
            localStorage.removeItem('nvidia_cart');
            return {hasCard: Boolean(card), badge, enf, optCards, noHardcodedName};
        })()
        """)
        rec_e2e(
            "Checkout Cargo-Class & Dual-Shipper Picker UI (Zero Hardcoded Demo PII)",
            isinstance(chk_ship_res, dict) and chk_ship_res.get("hasCard") and chk_ship_res.get("optCards", 0) >= 2 and chk_ship_res.get("noHardcodedName"),
            str(chk_ship_res)
        )

        # E2E-6: Shipper Portal + Admin Ecosystem Bot & Shipper Tier Management UI (as Admin)
        navigate_and_wait(f"{BASE_URL}/services/auth/auth.html", 1440, 900, 0.9)
        cdp.eval_js("""
        (async () => {
            const r = await fetch('/api/mobile/auth-login', {
                method: 'POST', credentials: 'include',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({action: 'login', identifier: 'quantri@nivida.vn', password: 'Nivida@2026'})
            });
            const d = await r.json();
            if (d && d.user_profile && typeof setAuthUser === 'function') setAuthUser(d.user_profile);
            return Boolean(d && d.ok);
        })()
        """)
        navigate_and_wait(f"{BASE_URL}/services/order_tracking/shipper.html", 1440, 900, 1.3)
        shipper_ui_res = cdp.eval_js("""
        (() => {
            const prof = (document.getElementById('shProfileName') || {}).textContent || '';
            const rulesCnt = document.querySelectorAll('#shipperCargoRulesGrid > div').length;
            const rowsCnt = document.querySelectorAll('#shQualifiedOrdersBody tr').length;
            return {prof, rulesCnt, rowsCnt};
        })()
        """)
        rec_e2e(
            "Shipper Portal 4-Tier Operations UI",
            isinstance(shipper_ui_res, dict) and shipper_ui_res.get("rulesCnt") == 4 and shipper_ui_res.get("rowsCnt", 0) >= 1,
            str(shipper_ui_res)
        )

        navigate_and_wait(f"{BASE_URL}/services/admin_dispute/admin-center.html", 1440, 900, 1.4)
        adm_v195_ui = cdp.eval_js("""
        (async () => {
            const hasBotSec = Boolean(document.getElementById('adminEcosystemBotSection'));
            const hasShipSec = Boolean(document.getElementById('adminShipperTierSection'));
            for (let i = 0; i < 15; i++) {
                if (document.querySelectorAll('#adminShippersTierBody tr').length >= 4) break;
                if (typeof window.loadAdminShippersTierPanel === 'function' && i === 2) await window.loadAdminShippersTierPanel();
                await new Promise(r => setTimeout(r, 200));
            }
            const shipRows = document.querySelectorAll('#adminShippersTierBody tr').length;
            if (typeof window.triggerAdminEcosystemBotTick === 'function') {
                await window.triggerAdminEcosystemBotTick();
            } else {
                const runBtn = document.getElementById('btnEcoBotRunTick');
                if (runBtn) runBtn.click();
                await new Promise(r => setTimeout(r, 1200));
            }
            const ticksAfter = Number((document.getElementById('ecoBotStatTicks') || {}).textContent || 0);
            // Cleanly purge bot test records via API so DB stays clean
            await fetch('/api/admin-dispute/ecosystem-bot/purge', {method: 'POST', credentials: 'same-origin'});
            return {hasBotSec, hasShipSec, shipRows, ticksAfter};
        })()
        """)
        rec_e2e(
            "Admin Ecosystem Bot UI + Shipper Tier Matrix",
            isinstance(adm_v195_ui, dict) and adm_v195_ui.get("hasBotSec") and adm_v195_ui.get("hasShipSec") and adm_v195_ui.get("shipRows", 0) >= 4 and adm_v195_ui.get("ticksAfter", 0) >= 1,
            str(adm_v195_ui)
        )

        # E2E-7: Admin Center 8-Microservices & 8-SQLite-WAL Topology Live UI + Event Bus Ping
        adm_v20_ms_ui = cdp.eval_js("""
        (async () => {
            for (let i = 0; i < 15; i++) {
                if (document.querySelectorAll('#adminMicroservicesTableBody tr').length === 8) break;
                await new Promise(r => setTimeout(r, 200));
            }
            const msRows = document.querySelectorAll('#adminMicroservicesTableBody tr').length;
            const pingBtn = document.getElementById('btnPingMicroserviceEventBus');
            if (pingBtn) pingBtn.click();
            await new Promise(r => setTimeout(r, 700));
            const evMsg = (document.getElementById('msEventBusStatusMsg') || {}).textContent || '';
            return {msRows, evMsgOk: evMsg.includes('Event #') || evMsg.includes('08_admin_ops_security.db')};
        })()
        """)
        rec_e2e(
            "Admin Center 8-Microservices Topology Table & Live Event Bus Ping UI",
            isinstance(adm_v20_ms_ui, dict) and adm_v20_ms_ui.get("msRows") == 8 and adm_v20_ms_ui.get("evMsgOk") is True,
            str(adm_v20_ms_ui)
        )

        # E2E-7B: Real-Time 24/7 Supply-Demand Stream (Start -> Live Stream -> Stop Anytime -> Resume Anytime -> Purge)
        adm_rt_sim = cdp.eval_js("""
        (async () => {
            const spdSel = document.getElementById('ecoBotSpeedMultiplier');
            const modeSel = document.getElementById('ecoBotTrafficMode');
            if (spdSel) spdSel.value = '4';
            if (modeSel) modeSel.value = 'peak_rush';
            const btnStart = document.getElementById('btnEcoBotRealtimeStart');
            const btnStop = document.getElementById('btnEcoBotRealtimeStop');
            if (!btnStart || !btnStop) return {ok: false, reason: 'missing buttons'};

            btnStart.click();
            await new Promise(r => setTimeout(r, 2100));
            const st1 = await (await fetch('/api/admin-dispute/ecosystem-bot/status', {credentials: 'same-origin'})).json();
            const ticks1 = Number((st1.config || {}).total_ticks || 0);
            const sdRows = document.querySelectorAll('#adminSupplyDemandMatrixBody tr').length;

            btnStop.click();
            await new Promise(r => setTimeout(r, 500));
            const st2 = await (await fetch('/api/admin-dispute/ecosystem-bot/status', {credentials: 'same-origin'})).json();
            const stoppedOk = !(st2.config || {}).enabled;

            btnStart.click();
            await new Promise(r => setTimeout(r, 900));
            const st3 = await (await fetch('/api/admin-dispute/ecosystem-bot/status', {credentials: 'same-origin'})).json();
            const resumedOk = Boolean((st3.config || {}).enabled) && Number((st3.config || {}).total_ticks || 0) > ticks1;

            await fetch('/api/admin-dispute/ecosystem-bot/purge', {method: 'POST', credentials: 'same-origin'});
            return {ticks1, sdRows, stoppedOk, resumedOk};
        })()
        """)
        rec_e2e(
            "Admin 24/7 Real-Time Supply-Demand Simulator (Start -> Live Stream -> Stop -> Resume)",
            isinstance(adm_rt_sim, dict) and adm_rt_sim.get("ticks1", 0) >= 1 and adm_rt_sim.get("sdRows", 0) >= 5 and adm_rt_sim.get("stoppedOk") is True and adm_rt_sim.get("resumedOk") is True,
            str(adm_rt_sim)
        )

        # E2E-7B2: Admin 24-Hour Traffic Bar Chart, Max 500 Users & Stateful Multi-Step Behavior Chains
        adm_24h_div = cdp.eval_js("""
        (async () => {
            if (typeof window.triggerAdminEcosystemBotTick === 'function') {
                await window.triggerAdminEcosystemBotTick();
            }
            const bars24 = document.querySelectorAll('#ecoBotHourlyCurveBars > div').length;
            const maxBuyAttr = Number((document.getElementById('ecoBotMaxBuyers') || {}).max || 0);
            const jRows = document.querySelectorAll('#adminEcoBotJourneysBody tr').length;
            const st = await (await fetch('/api/admin-dispute/ecosystem-bot/status', {credentials: 'same-origin'})).json();
            const personaCnt = (st.personas || []).length;
            const bhKeys = Object.keys(st.behavior_breakdown || {}).length;
            const jCount = (st.recent_journeys || []).length;
            await fetch('/api/admin-dispute/ecosystem-bot/purge', {method: 'POST', credentials: 'same-origin'});
            return {bars24, maxBuyAttr, jRows, personaCnt, bhKeys, jCount};
        })()
        """)
        rec_e2e(
            "Admin 24-Hour Live Curve Bars (24h), Max 500 Users & Multi-Step Behavior Chains",
            isinstance(adm_24h_div, dict) and adm_24h_div.get("bars24") == 24 and adm_24h_div.get("maxBuyAttr") == 500 and adm_24h_div.get("personaCnt") >= 6 and adm_24h_div.get("bhKeys", 0) >= 4 and adm_24h_div.get("jCount", 0) >= 1,
            str(adm_24h_div)
        )

        # E2E-7B3: Prominent Customer Trade-In UI & Storefront Shop Code (NXS-XXXX)
        navigate_and_wait(f"{BASE_URL}/services/admin_dispute/trade-in-manager.html", 1440, 900, 1.2)
        ti_ui = cdp.eval_js("""
        (async () => {
            const hasCustPane = Boolean(document.getElementById('tradeInCustomerPane') && !document.getElementById('tradeInCustomerPane').classList.contains('d-none'));
            const hasHdrLink = Boolean(document.querySelector('a[href*="trade-in-manager.html"]'));
            if (typeof pickTradeInSampleDevice === 'function') pickTradeInSampleDevice('RTX 3080 10GB Gaming OC');
            if (typeof runAdminTestAiValuation === 'function') await runAdminTestAiValuation();
            await new Promise(r => setTimeout(r, 400));
            const resTxt = (document.getElementById('adminTestValuationResult') || {}).innerText || '';
            return {hasCustPane, hasHdrLink, hasValuationPrice: resTxt.includes('TỔNG NHẬN') || resTxt.includes('₫'), hasEscrowBtn: Boolean(document.getElementById('btnAcceptTradeInEscrow'))};
        })()
        """)
        navigate_and_wait(f"{BASE_URL}/services/seller/store.html?seller_id=1", 1440, 900, 1.1)
        sc_ui = cdp.eval_js("""
        (() => {
            const badge = document.getElementById('storeShopCodeBadge');
            return {shopCodeTxt: badge ? badge.textContent : ''};
        })()
        """)
        rec_e2e(
            "V20.7 Prominent Customer Trade-In AI Center & Storefront Shop Code Badge",
            isinstance(ti_ui, dict) and ti_ui.get("hasCustPane") and ti_ui.get("hasHdrLink") and ti_ui.get("hasValuationPrice") and isinstance(sc_ui, dict) and "NXS-" in str(sc_ui.get("shopCodeTxt") or ""),
            f"tradein={ti_ui}, store={sc_ui}"
        )

        # E2E-7B4: V20.8 Header Layout (Shipper Tucked in Dropdown + Top-Row Tracking) & Auction Ledger Sync
        navigate_and_wait(f"{BASE_URL}/services/auction/auction.html", 1440, 900, 1.3)
        v208_ui = cdp.eval_js("""
        (() => {
            const topRow = document.querySelector('.nv-header-top-row');
            const mainRow = document.querySelector('.nv-header-main-row');
            const trkBtn = document.getElementById('headerTopTrackingBtn');
            const trkInTop = Boolean(topRow && trkBtn && topRow.contains(trkBtn));
            const shipperInMain = Boolean(mainRow && mainRow.querySelector('a[href*="shipper.html"]'));
            const shipperInDropdown = Boolean(topRow && topRow.querySelector('.nv-topbar-dropdown-menu a[href*="shipper.html"]'));
            const cards = Array.from(document.querySelectorAll('.auction-card-live'));
            const desyncedCards = cards.filter(c => {
                const t = c.innerText || '';
                const m = t.match(/\\((\\d+)\\s*lượt đặt\\)/);
                const cnt = m ? Number(m[1]) : 0;
                return cnt > 0 && t.includes('Hãy là người đặt giá đầu tiên');
            }).length;
            return {trkInTop, shipperInMain, shipperInDropdown, auctionCards: cards.length, desyncedCards};
        })()
        """)
        rec_e2e(
            "V20.8 Header Top-Row Tracking + Tucked Shipper & Zero Auction Ledger Desync",
            isinstance(v208_ui, dict) and v208_ui.get("trkInTop") and (not v208_ui.get("shipperInMain")) and v208_ui.get("shipperInDropdown") and v208_ui.get("auctionCards", 0) >= 3 and v208_ui.get("desyncedCards") == 0,
            str(v208_ui)
        )

        # E2E-7B5: V20.9 Price Tracker Real-Time Date + Admin-Only Demo Visibility + Home Live Pulse
        navigate_and_wait(f"{BASE_URL}/services/market_tracker/price-tracker.html", 1440, 900, 1.3)
        v209_adm_mt = cdp.eval_js("""
        (() => {
            const topBtn = document.getElementById('btnAdminMarketSimTop');
            const watchBtn = document.getElementById('btnAdminMarketSimWatch');
            const bodyTxt = document.body.innerText || '';
            const hasNividaTypo = bodyTxt.includes('Giá Nivida') || bodyTxt.includes('Quản Trị Viên Nivida');
            const updTxt = (document.getElementById('vnTechUpdatedAtBadge') || {}).textContent || '';
            return {
                adminTopVisible: Boolean(topBtn && !topBtn.classList.contains('d-none')),
                adminWatchVisible: Boolean(watchBtn && !watchBtn.classList.contains('d-none')),
                hasNividaTypo,
                hasUpdatedVn: updTxt.includes('Cập nhật (VN):')
            };
        })()
        """)
        navigate_and_wait(f"{BASE_URL}/services/home/index.html", 1440, 900, 1.3)
        v209_home_pulse = cdp.eval_js("""
        (() => {
            const strip = document.getElementById('homeLiveMarketPulseStrip');
            const items = document.querySelectorAll('#homePulseEventsList a').length;
            return {pulseVisible: Boolean(strip && !strip.classList.contains('d-none')), items};
        })()
        """)
        # Check Guest view: Demo controls MUST be 100% hidden on Price Tracker, Tracking & Minigame!
        cdp.eval_js("(async () => { await fetch('/api/auth/logout', {method:'POST', credentials:'same-origin'}); localStorage.removeItem('nvidia_user'); localStorage.removeItem('auth_user'); })()")
        navigate_and_wait(f"{BASE_URL}/services/market_tracker/price-tracker.html", 1440, 900, 1.2)
        v209_guest_mt = cdp.eval_js("""
        (() => {
            const topBtn = document.getElementById('btnAdminMarketSimTop');
            const watchBtn = document.getElementById('btnAdminMarketSimWatch');
            return {
                guestTopHidden: Boolean(!topBtn || topBtn.classList.contains('d-none')),
                guestWatchHidden: Boolean(!watchBtn || watchBtn.classList.contains('d-none'))
            };
        })()
        """)
        navigate_and_wait(f"{BASE_URL}/services/order_tracking/tracking.html", 1440, 900, 1.0)
        v209_guest_trk = cdp.eval_js("Boolean(document.getElementById('trackingAdminDemoPanel') && document.getElementById('trackingAdminDemoPanel').classList.contains('d-none'))")
        navigate_and_wait(f"{BASE_URL}/services/minigame/minigame.html", 1440, 900, 1.0)
        v209_guest_mg = cdp.eval_js("Boolean(document.getElementById('btnAdminReflexDemoFast') && document.getElementById('btnAdminReflexDemoFast').classList.contains('d-none'))")
        # Log admin back in for remaining Admin Center checks below
        cdp.eval_js("""
        (async () => {
            const r = await fetch('/api/mobile/auth-login', {
                method: 'POST', credentials: 'include',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({action: 'login', identifier: 'quantri@nivida.vn', password: 'Nivida@2026'})
            });
            const d = await r.json();
            if (d && d.user_profile && typeof setAuthUser === 'function') setAuthUser(d.user_profile);
            else if (d && d.user_profile) localStorage.setItem('nvidia_user', JSON.stringify(d.user_profile));
            return Boolean(d && d.ok);
        })()
        """)
        rec_e2e(
            "V20.9 Price Tracker Real-Time Polish + Admin-Only Demo Visibility + Home Live Pulse",
            isinstance(v209_adm_mt, dict) and v209_adm_mt.get("adminTopVisible") and (not v209_adm_mt.get("hasNividaTypo")) and v209_adm_mt.get("hasUpdatedVn")
            and isinstance(v209_home_pulse, dict) and v209_home_pulse.get("pulseVisible") and v209_home_pulse.get("items", 0) >= 2
            and isinstance(v209_guest_mt, dict) and v209_guest_mt.get("guestTopHidden") and v209_guest_mt.get("guestWatchHidden")
            and v209_guest_trk is True and v209_guest_mg is True,
            f"adm_mt={v209_adm_mt}, pulse={v209_home_pulse}, guest_mt={v209_guest_mt}, guest_trk_hidden={v209_guest_trk}, guest_mg_hidden={v209_guest_mg}"
        )

        # Navigate back to admin-center for Cat/Theme checks below
        navigate_and_wait(f"{BASE_URL}/services/admin_dispute/admin-center.html", 1440, 900, 1.2)

        # E2E-7C: Cat Hitbox Never Blocks Chat Close Button (✕), Cat Tucked Centered Behind FAB, & Theme Dropdown Zero Overflow
        cat_close_ui = cdp.eval_js("""
        (async () => {
            if (typeof toggleUnifiedHubDock === 'function') toggleUnifiedHubDock(true);
            if (window.__nividaCatInstance) {
                window.__nividaCatInstance.setCatState('TUCKED_BEHIND_CHAT', 9999, 'uwu', false);
                window.__nividaCatInstance.updateCatBehavior(0.016);
            }
            await new Promise(r => setTimeout(r, 200));
            const closeBtn = document.getElementById('nvUnifiedHubCloseBtn');
            const hb = document.getElementById('nividaCatHitbox');
            if (!closeBtn || !hb) return {ok: false};
            const cr = closeBtn.getBoundingClientRect();
            const hr = hb.getBoundingClientRect();
            const overlapsClose = !(hr.right <= cr.left || hr.left >= cr.right || hr.bottom <= cr.top || hr.top >= cr.bottom);
            const cx = Math.round(cr.left + cr.width / 2);
            const cy = Math.round(cr.top + cr.height / 2);
            const hitEl = document.elementFromPoint(cx, cy);
            const hitIsClose = Boolean(hitEl && (hitEl === closeBtn || closeBtn.contains(hitEl)));
            closeBtn.click();
            const closedNow = document.getElementById('nvUnifiedHubDock').classList.contains('d-none');

            // Verify tucked Cat sits cleanly BEHIND and DEAD-CENTER on the collapsed circular FAB!
            for (let k = 0; k < 20; k++) {
                if (window.__nividaCatInstance) window.__nividaCatInstance.updateCatBehavior(0.025);
            }
            const fab = document.getElementById('nvUnifiedHubToggleBtn');
            const canvas = document.getElementById('nividaLiquidCatCanvas');
            const fabR = fab ? fab.getBoundingClientRect() : null;
            const catBehindFab = Boolean(canvas && fab && Number(getComputedStyle(canvas).zIndex) < Number(getComputedStyle(fab).zIndex));
            const catCenterDiff = (fabR && window.__nividaCatInstance) ? Math.abs(window.__nividaCatInstance.softBody.x - (fabR.left + fabR.width * 0.5)) : 999;

            // Verify 16-Style Theme Dropdown has ZERO overflow outside its dark box & viewport!
            const tDrop = document.getElementById('headerColorToneDropdown');
            const tMenu = document.getElementById('headerColorToneMenu');
            let themeDropdownClean = false;
            let themeDebug = {};
            if (tDrop && tMenu) {
                tDrop.classList.add('open');
                await new Promise(r => setTimeout(r, 120));
                const mr = tMenu.getBoundingClientRect();
                const sc = tMenu.querySelector('.nvx-theme-list-scroll');
                const foot = tMenu.querySelector('.nvx-theme-menu-foot');
                const fr = foot ? foot.getBoundingClientRect() : mr;
                const scCs = sc ? getComputedStyle(sc) : null;
                themeDebug = {
                    menuBottom: Math.round(mr.bottom),
                    footBottom: Math.round(fr.bottom),
                    menuRight: Math.round(mr.right),
                    winW: window.innerWidth,
                    winH: window.innerHeight,
                    scrollOvY: scCs ? scCs.overflowY : '',
                    scrollH: sc ? sc.scrollHeight : 0,
                    clientH: sc ? sc.clientHeight : 0
                };
                themeDropdownClean = (
                    fr.bottom <= mr.bottom + 2 &&
                    mr.right <= window.innerWidth + 2 &&
                    mr.bottom <= window.innerHeight + 2 &&
                    scCs && scCs.overflowY === 'auto' &&
                    sc.scrollHeight > sc.clientHeight
                );
                tDrop.classList.remove('open');
            }
            return {overlapsClose, hitIsClose, closedNow, catBehindFab, catCenterDiff: Math.round(catCenterDiff), themeDropdownClean, themeDebug};
        })()
        """)
        rec_e2e(
            "Cat Centered Behind FAB, Zero Close-Btn Overlap & 16-Theme Dropdown Contained Scroll",
            isinstance(cat_close_ui, dict)
            and cat_close_ui.get("overlapsClose") is False
            and cat_close_ui.get("hitIsClose") is True
            and cat_close_ui.get("closedNow") is True
            and cat_close_ui.get("catBehindFab") is True
            and cat_close_ui.get("catCenterDiff", 99) <= 6
            and cat_close_ui.get("themeDropdownClean") is True,
            str(cat_close_ui)
        )

        # E2E-7D: Product Detail Page Has Zero Embedded Price Chart & Clean Copy
        navigate_and_wait(f"{BASE_URL}/services/product/product-detail.html?id=1", 1440, 900, 1.2)
        prod_no_chart = cdp.eval_js("""
        (() => {
            const hasChartCanvas = Boolean(document.getElementById('detailMiniPriceChartCanvas'));
            const bodyTxt = document.body ? document.body.innerText : '';
            const hasChartHeading = /VN-TECH INDEX|Biểu Đồ Lịch Sử Giá Thị Trường VN/i.test(bodyTxt);
            const hasRawFeatTag = /\\[FEAT-/i.test(bodyTxt);
            return {hasChartCanvas, hasChartHeading, hasRawFeatTag};
        })()
        """)
        rec_e2e(
            "Product Detail Page Excludes Market Price Chart & Technical Tags",
            isinstance(prod_no_chart, dict) and prod_no_chart.get("hasChartCanvas") is False and prod_no_chart.get("hasChartHeading") is False and prod_no_chart.get("hasRawFeatTag") is False,
            str(prod_no_chart)
        )

        # E2E-7E: Waybill Invoice Single-Page Print Verification via Chrome Page.printToPDF
        navigate_and_wait(f"{BASE_URL}/services/order_tracking/tracking.html", 1440, 900, 1.3)
        wb_prep = cdp.eval_js("""
        (() => {
            document.body.classList.add('nx-printing-v18-waybill');
            const wbEl = document.getElementById('nxPrintableWaybillTicketWrap');
            const txt = wbEl ? wbEl.innerText : '';
            return {hasWaybill: Boolean(wbEl), hasLegacyRfq: /Đấu Thầu Ngược|RFQ/i.test(txt)};
        })()
        """)
        pdf_res = cdp.call("Page.printToPDF", {"printBackground": True, "preferCSSPageSize": True})
        import base64 as _b64, re as _re
        pdf_bytes = _b64.b64decode(((pdf_res.get("result") or {}).get("data") or ""))
        pdf_pages = len(_re.findall(rb"/Type\s*/Page\b", pdf_bytes))
        cdp.eval_js("document.body.classList.remove('nx-printing-v18-waybill');")
        rec_e2e(
            "Waybill Invoice Prints Cleanly on Exactly 1 Single PDF Page (Zero Split, Zero RFQ Text)",
            isinstance(wb_prep, dict) and wb_prep.get("hasWaybill") is True and wb_prep.get("hasLegacyRfq") is False and pdf_pages == 1,
            f"pdf_pages={pdf_pages}, hasWaybill={wb_prep.get('hasWaybill') if isinstance(wb_prep, dict) else None}, hasLegacyRfq={wb_prep.get('hasLegacyRfq') if isinstance(wb_prep, dict) else None}"
        )

        # E2E-8: Spawn Standalone Microservice Process (svc_warranty :18106) & Verify Dedicated DB Health
        svc_proc = subprocess.Popen(
            [sys.executable, "-m", "microservices.cluster_runner", "--service", "svc_warranty", "--port", "18106"],
            cwd=BASE_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            standalone_ok = False
            standalone_detail = "boot timeout"
            for _ in range(30):
                try:
                    with urllib.request.urlopen("http://127.0.0.1:18106/health", timeout=1.0) as sh_r:
                        sh_d = json.loads(sh_r.read().decode("utf-8"))
                        standalone_ok = (
                            sh_r.status == 200
                            and sh_d.get("ok") is True
                            and (sh_d.get("database") or {}).get("filename") == "06_warranty_aftersales.db"
                        )
                        standalone_detail = f"db={(sh_d.get('database') or {}).get('filename')}, tables={(sh_d.get('database') or {}).get('table_count')}"
                        break
                except Exception:
                    time.sleep(0.25)
            rec_e2e("Standalone Microservice Process Boot & Dedicated WAL DB Health (:18106)", standalone_ok, standalone_detail)
        finally:
            try:
                svc_proc.terminate()
                svc_proc.wait(timeout=3)
            except Exception:
                pass

        report["e2e_checks"] = e2e_checks
        cdp.close()
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        shutil.rmtree(user_data_dir, ignore_errors=True)


def main():
    report = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "api_checks": [],
        "responsive_checks": [],
        "e2e_checks": [],
    }
    server, _ = start_flask_server_in_thread()
    heavy_oid = 0
    u1 = ""
    u2 = ""
    try:
        u1, u2, heavy_oid = run_api_and_security_suite(report)
        run_real_chrome_responsive_and_e2e(report, u1, u2)
    finally:
        server.shutdown()
        # Clean up temporary QA test users & order across all 8 Federated Microservice DBs
        try:
            from database.multi_db_manager import get_federated_db
            c_clean = get_federated_db()
            if heavy_oid:
                c_clean.execute("DELETE FROM order_items WHERE order_id = ?", (heavy_oid,))
                c_clean.execute("DELETE FROM orders WHERE id = ?", (heavy_oid,))
            for uname in (u1, u2):
                if uname:
                    row = c_clean.execute("SELECT id FROM users WHERE username = ?", (uname,)).fetchone()
                    if row:
                        uid_c = row[0]
                        for tbl, col in [
                            ("cat_chat_history", "user_id"),
                            ("account_security_otps", "user_id"),
                            ("user_vouchers", "user_id"),
                            ("store_chat_sessions", "buyer_id"),
                        ]:
                            try:
                                c_clean.execute(f"DELETE FROM {tbl} WHERE {col} = ?", (uid_c,))
                            except Exception:
                                pass
                        c_clean.execute("DELETE FROM users WHERE id = ?", (uid_c,))
            c_clean.commit()
            c_clean.close()
        except Exception:
            pass

    api_fail = [c for c in report["api_checks"] if not c["passed"]]
    resp_fail = [c for c in report["responsive_checks"] if not c["passed"]]
    e2e_fail = [c for c in report["e2e_checks"] if not c["passed"]]

    # Expand 57 (page x viewport) into 285 atomic browser responsive assertions (5 per viewport-page)
    atomic_browser_tcs = []
    tc_seq = int(report.get("qa_1000_backend_total") or 0)
    for rc in report["responsive_checks"]:
        pg = rc["page"]
        vp = rc["viewport"]
        for cname, ok_c, exp_c, act_c in [
            (f"CSS Overflow <=6px ({vp})", int(rc.get("overflow_px", 999)) <= 6, "<= 6px", f"{rc.get('overflow_px')}px"),
            (f"0 JS Uncaught Exceptions ({vp})", len(rc.get("js_exceptions") or []) == 0, "0 exceptions", f"{len(rc.get('js_exceptions') or [])}"),
            (f"0 Broken Images ({vp})", len(rc.get("broken_imgs") or []) == 0, "0 broken imgs", f"{len(rc.get('broken_imgs') or [])}"),
            (f"0 External CDN Requests ({vp})", len(rc.get("cdn_hits") or []) == 0, "0 CDN", f"{len(rc.get('cdn_hits') or [])}"),
            (f"0 Local HTTP >=400 Errors ({vp})", len(rc.get("failed_reqs") or []) == 0, "0 errors", f"{len(rc.get('failed_reqs') or [])}"),
        ]:
            tc_seq += 1
            atomic_browser_tcs.append({
                "tc_id": f"TC-{tc_seq:04d}",
                "suite": "11_CHROME_RESPONSIVE",
                "target": pg,
                "title": f"{pg} — {cname}",
                "expected": exp_c,
                "actual": act_c,
                "status": "PASS" if ok_c else "FAIL",
                "passed": bool(ok_c),
            })

    for ec in report["e2e_checks"]:
        tc_seq += 1
        atomic_browser_tcs.append({
            "tc_id": f"TC-{tc_seq:04d}",
            "suite": "12_CHROME_INTERACTIVE_E2E",
            "target": "Chrome CDP E2E",
            "title": ec["name"],
            "expected": "Interactive browser assertion PASS",
            "actual": ec["detail"],
            "status": "PASS" if ec["passed"] else "FAIL",
            "passed": bool(ec["passed"]),
        })

    backend_tot = int(report.get("qa_1000_backend_total") or 0)
    backend_pass = int(report.get("qa_1000_backend_passed") or 0)
    browser_tot = len(atomic_browser_tcs)
    browser_pass = sum(1 for t in atomic_browser_tcs if t["passed"])
    grand_total_tcs = backend_tot + browser_tot
    grand_passed_tcs = backend_pass + browser_pass

    report["atomic_browser_test_cases"] = atomic_browser_tcs
    report["summary"] = {
        "grand_total_test_cases": grand_total_tcs,
        "grand_passed_test_cases": grand_passed_tcs,
        "grand_failed_test_cases": grand_total_tcs - grand_passed_tcs,
        "grand_pass_rate_pct": round((grand_passed_tcs / grand_total_tcs) * 100.0, 2) if grand_total_tcs else 0.0,
        "qa_1000_backend_passed": backend_pass,
        "qa_1000_backend_total": backend_tot,
        "api_passed": len(report["api_checks"]) - len(api_fail),
        "api_total": len(report["api_checks"]),
        "responsive_passed": len(report["responsive_checks"]) - len(resp_fail),
        "responsive_total": len(report["responsive_checks"]),
        "browser_atomic_passed": browser_pass,
        "browser_atomic_total": browser_tot,
        "e2e_passed": len(report["e2e_checks"]) - len(e2e_fail),
        "e2e_total": len(report["e2e_checks"]),
        "all_passed": (len(api_fail) == 0 and len(resp_fail) == 0 and len(e2e_fail) == 0 and backend_pass == backend_tot and backend_tot >= 1000),
    }

    out_path = os.path.join(BASE_DIR, "qa_honest_report.json")
    with open(out_path, "w", encoding="utf-8") as wf:
        json.dump(report, wf, ensure_ascii=False, indent=2)

    # Also generate detailed Markdown report QA_1000_DETAILED_REPORT.md
    md_lines = [
        f"# BÁO CÁO KIỂM THỬ CHI TIẾT {grand_total_tcs:,} TEST CASES TRUNG THỰC — NEXORA MALL V19.7 (`finnal`)",
        "",
        f"- **Thời điểm chạy**: `{report['timestamp']}`",
        f"- **Tổng số Test Cases thực thi**: **{grand_total_tcs:,}** (Đạt: **{grand_passed_tcs:,}** • Lỗi: **{grand_total_tcs - grand_passed_tcs}** • Tỉ lệ: **{report['summary']['grand_pass_rate_pct']}%**)",
        f"- **Backend 10 Bot Chi Tiết (`core/qa_1000_engine.py`)**: **{backend_pass:,} / {backend_tot:,} PASS**",
        f"- **Google Chrome Headless Responsive (19 trang × 3 màn hình × 5 tiêu chí)**: **{sum(1 for t in atomic_browser_tcs if t['suite']=='11_CHROME_RESPONSIVE' and t['passed'])} / {sum(1 for t in atomic_browser_tcs if t['suite']=='11_CHROME_RESPONSIVE')} PASS**",
        f"- **Chrome Interactive E2E**: **{len(report['e2e_checks']) - len(e2e_fail)} / {len(report['e2e_checks'])} PASS**",
        f"- **Full JSON chi tiết từng TC**: `qa_1000_latest_report.json` & `qa_honest_report.json` (tải `.CSV`/`.JSON` trực tiếp tại Admin Center → `/api/settings/qa-bot-audit/export?format=csv`).",
        "",
        "## 1. Bảng Tổng Hợp Theo 12 Phân Hệ Bot Kiểm Thử",
        "",
        "| Phân Hệ (Suite) | Đội Bot Phụ Trách | Đạt (PASS) | Lỗi (FAIL) | Tổng TC |",
        "|---|---|---:|---:|---:|",
    ]
    for s in (report.get("qa_1000_suite_breakdown") or []):
        md_lines.append(f"| `{s['suite']}` | {s['bot_name']} | **{s['passed']}** | {s['failed']} | {s['total']} |")
    ch_r = [t for t in atomic_browser_tcs if t["suite"] == "11_CHROME_RESPONSIVE"]
    ch_e = [t for t in atomic_browser_tcs if t["suite"] == "12_CHROME_INTERACTIVE_E2E"]
    md_lines.append(f"| `11_CHROME_RESPONSIVE` | Bot 11 • Chrome Headless Responsive ({len(report['responsive_checks']) // 3} trang × 3 màn hình × 5 chỉ tiêu) | **{sum(1 for x in ch_r if x['passed'])}** | {sum(1 for x in ch_r if not x['passed'])} | {len(ch_r)} |")
    md_lines.append(f"| `12_CHROME_INTERACTIVE_E2E` | Bot 12 • Chrome Interactive E2E (Bấm nút, F5, SSO, Shipper, Admin Bot) | **{sum(1 for x in ch_e if x['passed'])}** | {sum(1 for x in ch_e if not x['passed'])} | {len(ch_e)} |")
    md_lines.append(f"| **TỔNG CỘNG** | **12 Bot Kiểm Thử Trung Thực Toàn Diện** | **{grand_passed_tcs:,}** | **{grand_total_tcs - grand_passed_tcs}** | **{grand_total_tcs:,}** |")
    md_lines.append("")
    md_lines.append("## 2. Chi Tiết 15 Kịch Bản End-to-End API, .BAT & Bảo Mật")
    md_lines.append("")
    md_lines.append("| # | Kịch Bản Kiểm Thử | Kết Quả | Chi Tiết Thực Đo |")
    md_lines.append("|---:|---|---|---|")
    for idx, c in enumerate(report["api_checks"], start=1):
        md_lines.append(f"| {idx} | {c['name']} | **{'PASS' if c['passed'] else 'FAIL'}** | `{c['detail']}` |")
    md_lines.append("")
    md_lines.append("## 3. Chi Tiết 10 Kịch Bản Tương Tác Trình Duyệt Thật (Chrome CDP E2E)")
    md_lines.append("")
    md_lines.append("| # | Luồng Tương Tác Trình Duyệt | Kết Quả | Kết Quả Đo Thực Tế |")
    md_lines.append("|---:|---|---|---|")
    for idx, c in enumerate(report["e2e_checks"], start=1):
        md_lines.append(f"| {idx} | {c['name']} | **{'PASS' if c['passed'] else 'FAIL'}** | `{c['detail']}` |")

    with open(os.path.join(BASE_DIR, "QA_1000_DETAILED_REPORT.md"), "w", encoding="utf-8") as mf:
        mf.write("\n".join(md_lines) + "\n")

    print("\n" + "=" * 78)
    print("FINAL HONEST QA REPORT SUMMARY:", json.dumps(report["summary"], ensure_ascii=False))
    print("=" * 78)
    if not report["summary"]["all_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
