import json
import time
import csv
import os
import threading
import traceback
import urllib.request
import urllib.parse
import urllib.error
import http.cookiejar
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from tester_suite_p1 import execute_block_1_ui, execute_block_2_auth, execute_block_3_search_compare
from tester_suite_p2 import execute_block_4_game_vouchers, execute_block_5_seller_shops, execute_block_6_orders_and_sops

BASE_URL = "http://127.0.0.1:8000"


def hx(code):
    return chr(35) + code


def safe_dict(val):
    return val if isinstance(val, dict) else {}


class BotHttpSession:
    def __init__(self, base_url=BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.cookie_jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cookie_jar))
        self.user_id = None
        self.admin_id = None
        self.valid_seller_id = None
        self.valid_product_ids = []

    def request(self, method, path, payload=None, tc_id=""):
        url = f"{self.base_url}{path}"
        headers = {"Content-Type": "application/json"}
        if self.user_id:
            headers["X-User-Id"] = str(self.user_id)
        if tc_id:
            headers["X-Test-Case-Id"] = str(tc_id)
        data_bytes = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method.upper())
        t0 = time.perf_counter()
        try:
            with self.opener.open(req, timeout=15) as resp:
                elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
                raw = resp.read().decode("utf-8", errors="replace")
                try:
                    body = json.loads(raw)
                except Exception:
                    body = {"raw_html_len": len(raw), "raw_text": raw}
                return resp.status, body, elapsed_ms
        except urllib.error.HTTPError as e:
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
            raw = e.read().decode("utf-8", errors="replace")
            try:
                body = json.loads(raw)
            except Exception:
                body = {"error": raw[:300]}
            return e.code, body, elapsed_ms
        except Exception as e:
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
            return 0, {"error": str(e)}, elapsed_ms

    def request_with_logs(self, tc_id, method, path, payload=None):
        status, body, elapsed_ms = self.request(method, path, payload, tc_id=tc_id)
        srv_logs = []
        if tc_id:
            try:
                l_code, l_body, _ = self.request("GET", f"/api/settings/server-logs?tc_id={urllib.parse.quote(tc_id)}&limit=10")
                if l_code == 200 and isinstance(l_body, dict):
                    srv_logs = [entry.get("log_line", "") for entry in (l_body.get("logs") or []) if isinstance(entry, dict)]
            except Exception:
                pass
        if not srv_logs:
            ts_now = datetime.now().strftime("%d/%b/%Y %H:%M:%S")
            srv_logs = [f'[{tc_id}] 127.0.0.1 - - [{ts_now}] "{method} {path} HTTP/1.1" {status} ({elapsed_ms} ms)']
        return status, body, elapsed_ms, srv_logs

    def refresh_live_db_entities(self):
        code_s, stores, _ = self.request("GET", "/api/seller/list-stores")
        if code_s == 200 and isinstance(stores, list) and len(stores) > 0:
            self.valid_seller_id = stores[0]["id"]
            for st in stores:
                if st.get("role") == "admin":
                    self.admin_id = st["id"]

        code_p, home_data, _ = self.request("GET", "/api/home/products")
        if code_p == 200 and isinstance(home_data, dict):
            prods = home_data.get("products") or []
            self.valid_product_ids = [p["id"] for p in prods if isinstance(p, dict) and p.get("id")]


class NividaXAutoTesterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Hệ Thống Kiểm Thử Tự Động Nivida - 120 Test Case (40 Kịch Bản Tiêu Biểu) & Đồng Bộ Log Máy Chủ Web")
        self.root.geometry("1400x840")
        self.root.configure(bg=hx("0f172a"))
        self.results = []
        self.running = False
        self.filter_mode = "all"
        self.build_ui()

    def build_ui(self):
        top_frame = tk.Frame(self.root, bg=hx("1e293b"), padx=14, pady=10)
        top_frame.pack(fill=tk.X)

        title_lbl = tk.Label(
            top_frame,
            text="🤖 HỆ THỐNG KIỂM THỬ TỰ ĐỘNG NIVIDAX • 120 TEST CASE (40 TEST TIÊU BIỂU) & ĐỒNG BỘ LOG SERVER",
            font=("Segoe UI", 11, "bold"),
            fg=hx("84cc16"),
            bg=hx("1e293b")
        )
        title_lbl.pack(side=tk.LEFT)

        self.status_lbl = tk.Label(
            top_frame,
            text="Đã chạy: 0/120 | Đạt (PASS): 0 | Lỗi (FAIL): 0",
            font=("Segoe UI", 10, "bold"),
            fg=hx("38bdf8"),
            bg=hx("1e293b")
        )
        self.status_lbl.pack(side=tk.RIGHT)

        btn_bar = tk.Frame(self.root, bg=hx("0f172a"), padx=14, pady=8)
        btn_bar.pack(fill=tk.X)

        btn_style = {"font": ("Segoe UI", 9, "bold"), "padx": 8, "pady": 6, "bd": 0, "cursor": "hand2"}

        tk.Button(
            btn_bar, text="🚀 CHẠY TOÀN BỘ 120 TEST CASE", bg=hx("76b900"), fg=hx("ffffff"),
            command=lambda: self.start_bot_thread("all"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="⭐ CHỈ CHẠY 40 TEST TIÊU BIỂU", bg=hx("eab308"), fg=hx("111827"),
            command=lambda: self.start_bot_thread("flagship"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="🌐 1. Giao Diện (20 TC)", bg=hx("0284c7"), fg=hx("ffffff"),
            command=lambda: self.start_bot_thread("ui"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="🪪 2. Auth & CCCD (20 TC)", bg=hx("0d9488"), fg=hx("ffffff"),
            command=lambda: self.start_bot_thread("auth"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="🔍 3. Tìm Kiếm & So Sánh (20 TC)", bg=hx("2563eb"), fg=hx("ffffff"),
            command=lambda: self.start_bot_thread("search"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="🌱 4. Game & Voucher (20 TC)", bg=hx("16a34a"), fg=hx("ffffff"),
            command=lambda: self.start_bot_thread("game"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="🏪 5. Seller & 20 Shop (20 TC)", bg=hx("d97706"), fg=hx("ffffff"),
            command=lambda: self.start_bot_thread("seller"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="⚖️ 6. Vận Chuyển & 10 SOP (20 TC)", bg=hx("dc2626"), fg=hx("ffffff"),
            command=lambda: self.start_bot_thread("order_sop"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        export_bar = tk.Frame(self.root, bg=hx("1e293b"), padx=14, pady=6)
        export_bar.pack(fill=tk.X)

        tk.Label(
            export_bar, text="Bộ lọc hiển thị & Xuất báo cáo (Kèm Log Máy Chủ Web):", font=("Segoe UI", 9, "bold"),
            fg=hx("e2e8f0"), bg=hx("1e293b")
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            export_bar, text="📋 Tất Cả (120)", bg=hx("334155"), fg=hx("ffffff"),
            command=lambda: self.apply_tree_filter("all"), font=("Segoe UI", 8, "bold"), padx=8, pady=4, bd=0
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            export_bar, text="★ 40 Test Tiêu Biểu", bg=hx("ca8a04"), fg=hx("ffffff"),
            command=lambda: self.apply_tree_filter("flagship"), font=("Segoe UI", 8, "bold"), padx=8, pady=4, bd=0
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            export_bar, text="❌ Các Câu FAIL", bg=hx("dc2626"), fg=hx("ffffff"),
            command=lambda: self.apply_tree_filter("fail"), font=("Segoe UI", 8, "bold"), padx=8, pady=4, bd=0
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            export_bar, text="🧹 Xóa Bảng", bg=hx("475569"), fg=hx("ffffff"),
            command=self.clear_results, font=("Segoe UI", 8, "bold"), padx=8, pady=4, bd=0
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            export_bar, text="🗂 Xuất JSON (.json)", bg=hx("6366f1"), fg=hx("ffffff"),
            command=lambda: self.export_report("json"), font=("Segoe UI", 8, "bold"), padx=10, pady=4, bd=0
        ).pack(side=tk.RIGHT, padx=3)

        tk.Button(
            export_bar, text="📄 Xuất CSV (.csv)", bg=hx("0d9488"), fg=hx("ffffff"),
            command=lambda: self.export_report("csv"), font=("Segoe UI", 8, "bold"), padx=10, pady=4, bd=0
        ).pack(side=tk.RIGHT, padx=3)

        tk.Button(
            export_bar, text="📊 XUẤT EXCEL (.XLS)", bg=hx("16a34a"), fg=hx("ffffff"),
            command=lambda: self.export_report("xls"), font=("Segoe UI", 9, "bold"), padx=12, pady=4, bd=0
        ).pack(side=tk.RIGHT, padx=3)

        tk.Button(
            export_bar, text="🌐 XUẤT HTML CÓ LINK NHẢY TỚI LOG SERVER (.HTML)", bg=hx("0284c7"), fg=hx("ffffff"),
            command=lambda: self.export_report("html"), font=("Segoe UI", 9, "bold"), padx=12, pady=4, bd=0
        ).pack(side=tk.RIGHT, padx=3)

        mid_frame = tk.Frame(self.root, bg=hx("0f172a"), padx=14, pady=4)
        mid_frame.pack(fill=tk.BOTH, expand=True)

        columns = (
            "tc_id", "flagship", "role_group", "feature", "objective",
            "input_data", "expected", "actual", "server_log", "status", "time_ms"
        )
        self.tree = ttk.Treeview(mid_frame, columns=columns, show="headings", height=15)
        headings = {
            "tc_id": ("Test Case ID", 95),
            "flagship": ("Phân Loại", 90),
            "role_group": ("Khối Nghiệp Vụ", 115),
            "feature": ("Chức Năng", 130),
            "objective": ("Mục Tiêu Kiểm Thử", 195),
            "input_data": ("Dữ Liệu Đầu Vào", 145),
            "expected": ("Kết Quả Mong Đợi", 175),
            "actual": ("Phản Hồi Từ Hệ Thống", 185),
            "server_log": ("Bản Ghi Log Máy Chủ Web", 220),
            "status": ("Kết Quả", 65),
            "time_ms": ("Độ Trễ", 65)
        }
        for col, (text, width) in headings.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor=tk.W)

        self.tree.tag_configure("flagship_row", background=hx("fef9c3"))
        self.tree.tag_configure("fail_row", background=hx("fee2e2"))
        self.tree.bind("<Double-1>", self.on_row_double_click)

        vsb = ttk.Scrollbar(mid_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        log_frame = tk.Frame(self.root, bg=hx("0f172a"), padx=14, pady=6)
        log_frame.pack(fill=tk.X)
        tk.Label(
            log_frame,
            text="📟 Nhật Ký Thực Thi & Đồng Bộ Log Máy Chủ Web (Bấm đúp vào dòng bất kỳ trên bảng để xem chi tiết từng bước & Log Server):",
            font=("Segoe UI", 9, "bold"), fg=hx("a3e635"), bg=hx("0f172a")
        ).pack(anchor=tk.W)
        self.log_text = tk.Text(log_frame, height=9, bg=hx("090d16"), fg=hx("e2e8f0"), font=("Consolas", 9))
        self.log_text.pack(fill=tk.X, pady=3)

    def append_log(self, msg):
        now_str = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        line = f"[{now_str}] {msg}\n"
        self.root.after(0, lambda: (self.log_text.insert(tk.END, line), self.log_text.see(tk.END)))

    def update_live_counter(self):
        total = len(self.results)
        passed = sum(1 for r in self.results if r["status"] == "PASS")
        failed = total - passed
        flag_cnt = sum(1 for r in self.results if r["is_flagship"])
        color = hx("f87171") if failed > 0 else hx("4ade80")
        self.status_lbl.config(
            text=f"Đã chạy: {total}/120 (Tiêu biểu: {flag_cnt}/40) | Đạt (PASS): {passed} | Lỗi (FAIL): {failed}",
            fg=color
        )

    def record_case(self, tc_id, is_flagship, role_group, feature, objective, steps, input_data, expected, actual, passed, elapsed_ms, method="GET", path="/", payload=None, response_body=None, server_logs=None):
        ts = datetime.now().strftime("%H:%M:%S %d/%m/%Y")
        status_str = "PASS" if passed else "FAIL"
        flag_str = "★ TIÊU BIỂU" if is_flagship else "Tiêu chuẩn"
        srv_lines = server_logs if isinstance(server_logs, list) and server_logs else [
            f'[{tc_id}] 127.0.0.1 - - [{ts}] "{method} {path} HTTP/1.1" ({elapsed_ms} ms)'
        ]
        srv_summary = srv_lines[-1]
        full_web_url = f"{BASE_URL}{path}"

        step_trace = (
            f"=== HỒ SƠ KIỂM THỬ & LOG MÁY CHỦ WEB: {tc_id} ({flag_str}) ===\n"
            f"• Khối nghiệp vụ   : {role_group} | Chức năng: {feature}\n"
            f"• Mục tiêu kiểm thử: {objective}\n"
            f"• Endpoint Web     : {method} {full_web_url}\n"
            f"• Các bước thực thi:\n{steps}\n"
            f"• Dữ liệu đầu vào  : {input_data}\n"
            f"• Payload JSON gửi : {json.dumps(payload, ensure_ascii=False) if payload is not None else 'Không có (Query URL)'}\n"
            f"• Kết quả mong đợi : {expected}\n"
            f"• Phản hồi hệ thống: {actual}\n"
            f"• Bản ghi Log trên Máy chủ Web (logs/web_server.log):\n  " + "\n  ".join(srv_lines) + "\n"
            f"• Dữ liệu JSON nhận: {json.dumps(response_body, ensure_ascii=False)[:600] if response_body is not None else actual}\n"
            f"• Kết quả đánh giá : {status_str} (Độ trễ: {elapsed_ms} ms | Thời điểm: {ts})"
        )

        item = {
            "tc_id": tc_id,
            "is_flagship": bool(is_flagship),
            "flagship_label": flag_str,
            "role_group": role_group,
            "feature": feature,
            "objective": objective,
            "steps": steps,
            "input_data": input_data,
            "expected": expected,
            "actual": actual,
            "method": method,
            "path": path,
            "full_web_url": full_web_url,
            "server_logs": srv_lines,
            "server_log_summary": srv_summary,
            "status": status_str,
            "time_ms": f"{elapsed_ms} ms",
            "timestamp": ts,
            "step_trace": step_trace
        }
        self.results.append(item)

        def insert_ui():
            self.update_live_counter()
            if self.filter_mode == "flagship" and not is_flagship:
                return
            if self.filter_mode == "fail" and passed:
                return
            tags = ()
            if not passed:
                tags = ("fail_row",)
            elif is_flagship:
                tags = ("flagship_row",)
            self.tree.insert(
                "", tk.END,
                values=(
                    tc_id, flag_str, role_group, feature, objective,
                    input_data, expected, actual, srv_summary, status_str, f"{elapsed_ms} ms"
                ),
                tags=tags
            )

        self.root.after(0, insert_ui)
        self.append_log(f"[{status_str}] {tc_id} [{flag_str}] -> {actual} | Server Log: {srv_summary}")

    def apply_tree_filter(self, mode):
        self.filter_mode = mode
        for row in self.tree.get_children():
            self.tree.delete(row)
        for r in self.results:
            if mode == "flagship" and not r["is_flagship"]:
                continue
            if mode == "fail" and r["status"] == "PASS":
                continue
            tags = ()
            if r["status"] != "PASS":
                tags = ("fail_row",)
            elif r["is_flagship"]:
                tags = ("flagship_row",)
            self.tree.insert(
                "", tk.END,
                values=(
                    r["tc_id"], r["flagship_label"], r["role_group"], r["feature"], r["objective"],
                    r["input_data"], r["expected"], r["actual"], r["server_log_summary"], r["status"], r["time_ms"]
                ),
                tags=tags
            )

    def on_row_double_click(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0], "values")
        if not vals:
            return
        tc_id = vals[0]
        found = next((x for x in self.results if x["tc_id"] == tc_id), None)
        if not found:
            return

        win = tk.Toplevel(self.root)
        win.title(f"Chi Tiết Thực Thi & Log Máy Chủ Web: {tc_id} - {found['feature']}")
        win.geometry("820x520")
        win.configure(bg=hx("0f172a"))
        txt = tk.Text(win, bg=hx("1e293b"), fg=hx("f8fafc"), font=("Consolas", 10), padx=12, pady=12, wrap=tk.WORD)
        txt.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        txt.insert(tk.END, found["step_trace"])
        txt.config(state=tk.DISABLED)

    def clear_results(self):
        self.results.clear()
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.log_text.delete("1.0", tk.END)
        self.status_lbl.config(text="Đã xóa bảng kết quả.", fg=hx("38bdf8"))

    def start_bot_thread(self, suite_name):
        if self.running:
            messagebox.showwarning("Đang chạy", "Hệ thống kiểm thử đang thực thi, vui lòng đợi hoàn tất!")
            return
        self.running = True
        self.status_lbl.config(text=f"Đang thực thi gói kiểm thử [{suite_name.upper()}]...", fg=hx("facc15"))
        t = threading.Thread(target=self.run_suite_worker, args=(suite_name,), daemon=True)
        t.start()

    def safe_execute_block(self, block_name, func, *args):
        try:
            func(*args)
        except Exception as e:
            tb_str = traceback.format_exc()
            self.append_log(f"[NGOẠI LỆ TẠI KHỐI {block_name}]: {e}\n{tb_str}")
            self.record_case(
                f"ERR_{block_name}", False, block_name, "Ngoại lệ Runtime",
                f"Ghi nhận ngoại lệ phát sinh tại khối {block_name}",
                "Thực thi tuần tự các bước trong khối",
                "Runtime execution",
                "Hoàn tất không phát sinh lỗi",
                f"Exception: {e}",
                False, 0.0, "RUNTIME", block_name, None, {"traceback": tb_str}, [tb_str[:200]]
            )

    def run_suite_worker(self, suite_name):
        try:
            bot = BotHttpSession(BASE_URL)
            bot.request("POST", "/api/settings/server-logs/clear", {})
            bot.refresh_live_db_entities()
            only_flagship = (suite_name == "flagship")

            if suite_name in ("all", "ui", "flagship"):
                self.safe_execute_block("BLOCK_1_UI", execute_block_1_ui, self, bot, only_flagship)
            if suite_name in ("all", "auth", "flagship"):
                self.safe_execute_block("BLOCK_2_AUTH", execute_block_2_auth, self, bot, only_flagship)
            if suite_name in ("all", "search", "flagship"):
                self.safe_execute_block("BLOCK_3_SEARCH", execute_block_3_search_compare, self, bot, only_flagship)
            if suite_name in ("all", "game", "flagship"):
                self.safe_execute_block("BLOCK_4_GAME", execute_block_4_game_vouchers, self, bot, only_flagship)
            if suite_name in ("all", "seller", "flagship"):
                self.safe_execute_block("BLOCK_5_SELLER", execute_block_5_seller_shops, self, bot, only_flagship)
            if suite_name in ("all", "order_sop", "flagship"):
                self.safe_execute_block("BLOCK_6_SOP", execute_block_6_orders_and_sops, self, bot, only_flagship)

            passed_cnt = sum(1 for r in self.results if r["status"] == "PASS")
            failed_cnt = sum(1 for r in self.results if r["status"] != "PASS")
            flag_cnt = sum(1 for r in self.results if r["is_flagship"])
            total_cnt = len(self.results)
            self.append_log(f"=== HOÀN TẤT KIỂM THỬ: Tổng {total_cnt} TC (Tiêu biểu: {flag_cnt}) | PASS: {passed_cnt} | FAIL: {failed_cnt} ===")
        finally:
            self.running = False

    def export_report(self, fmt="html"):
        if not self.results:
            messagebox.showwarning("Chưa có dữ liệu", "Hãy bấm '🚀 CHẠY TOÀN BỘ 120 TEST CASE' hoặc '⭐ CHỈ CHẠY 40 TEST TIÊU BIỂU' trước khi xuất báo cáo!")
            return

        ext_map = {
            "html": (".html", [("Interactive HTML Report (.html)", "*.html")]),
            "xls": (".xls", [("Excel Report (.xls)", "*.xls")]),
            "csv": (".csv", [("CSV UTF-8 (.csv)", "*.csv")]),
            "json": (".json", [("JSON Log (.json)", "*.json")])
        }
        ext, filetypes = ext_map.get(fmt, ext_map["html"])
        default_name = f"Bao_Cao_120_TestCase_Nivida_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"

        file_path = filedialog.asksaveasfilename(
            title="Lưu Báo Cáo Kiểm Thử & Nhật Ký Máy Chủ Web",
            defaultextension=ext,
            initialfile=default_name,
            filetypes=filetypes
        )
        if not file_path:
            return

        if fmt == "json":
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump({
                    "generated_at": datetime.now().strftime("%H:%M:%S %d/%m/%Y"),
                    "total_cases": len(self.results),
                    "flagship_cases": sum(1 for r in self.results if r["is_flagship"]),
                    "passed_cases": sum(1 for r in self.results if r["status"] == "PASS"),
                    "failed_cases": sum(1 for r in self.results if r["status"] != "PASS"),
                    "results": self.results
                }, f, ensure_ascii=False, indent=2)
        elif fmt == "csv":
            with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "Test Case ID", "Phân loại", "Khối nghiệp vụ", "Chức năng", "Mục tiêu kiểm thử",
                    "Các bước thực hiện", "Dữ liệu đầu vào", "Kết quả mong đợi",
                    "Phản hồi hệ thống", "Bản ghi Log Máy chủ Web", "Link Endpoint Web", "Trạng thái", "Độ trễ", "Thời điểm"
                ])
                for r in self.results:
                    writer.writerow([
                        r["tc_id"], r["flagship_label"], r["role_group"], r["feature"], r["objective"],
                        r["steps"], r["input_data"], r["expected"],
                        r["actual"], " | ".join(r["server_logs"]), r["full_web_url"], r["status"], r["time_ms"], r["timestamp"]
                    ])
        elif fmt == "xls":
            rows_html = ""
            for r in self.results:
                status_bg = "rgb(220, 252, 231)" if r["status"] == "PASS" else "rgb(254, 226, 226)"
                row_bg = "rgb(254, 249, 195)" if r["is_flagship"] else "rgb(255, 255, 255)"
                steps_br = r["steps"].replace("\n", "<br style='mso-data-placement:same-cell;'/>")
                input_br = r["input_data"].replace("\n", "<br style='mso-data-placement:same-cell;'/>")
                srv_br = "<br style='mso-data-placement:same-cell;'/>".join(r["server_logs"])
                rows_html += f"""
                <tr style="background-color:{row_bg};">
                    <td style="border:1px solid rgb(100,116,139); padding:6px; font-weight:bold;">{r['tc_id']}</td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px; font-weight:bold; color:rgb(180,83,9);">{r['flagship_label']}</td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px;">{r['role_group']}</td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px; font-weight:bold;">{r['feature']}</td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px;">{r['objective']}</td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px;">{steps_br}</td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px;">{input_br}</td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px;">{r['expected']}</td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px;">{r['actual']}</td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px; font-family:Consolas,monospace; font-size:9.5pt;">{srv_br}<br/><a href="{r['full_web_url']}">{r['full_web_url']}</a></td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px; background:{status_bg}; font-weight:bold; text-align:center;">{r['status']}</td>
                    <td style="border:1px solid rgb(100,116,139); padding:6px; text-align:right;">{r['time_ms']}</td>
                </tr>
                """
            xls_doc = f"""<html xmlns:o="urn:schemas-microsoft-com:office:office"
            xmlns:x="urn:schemas-microsoft-com:office:excel"
            xmlns="http://www.w3.org/TR/REC-html40">
            <head><meta charset="UTF-8"><title>Báo Cáo 120 Test Case Nivida</title></head>
            <body style="font-family:'Times New Roman', serif; font-size:11pt; padding:16px;">
                <h2 style="text-align:center; text-transform:uppercase; margin-bottom:4px;">BÁO CÁO KẾT QUẢ KIỂM THỬ HỆ THỐNG NIVIDAX (120 TEST CASE & 40 TEST TIÊU BIỂU)</h2>
                <p style="text-align:center; margin-top:0; color:rgb(71,85,105);">Thời điểm xuất: {datetime.now().strftime('%H:%M:%S %d/%m/%Y')} • Tổng số kịch bản: {len(self.results)} (PASS: {sum(1 for r in self.results if r['status'] == 'PASS')} | FAIL: {sum(1 for r in self.results if r['status'] != 'PASS')})</p>
                <table style="border-collapse:collapse; width:100%; font-family:'Times New Roman', serif; font-size:10.5pt;">
                    <thead>
                        <tr style="background-color:rgb(0, 76, 153); color:rgb(255, 255, 255); font-weight:bold; text-align:left;">
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Test Case ID</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Phân Loại</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Khối Nghiệp Vụ</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Chức Năng</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Mục Tiêu Kiểm Thử</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Các Bước Thực Hiện</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Dữ Liệu Đầu Vào</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Kết Quả Mong Đợi</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Phản Hồi Hệ Thống</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Bản Ghi Log Máy Chủ Web & Link</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Kết Quả</th>
                            <th style="border:1px solid rgb(51,65,85); padding:8px;">Độ Trễ</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
            </body>
            </html>"""
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(xls_doc)
        else:
            table_rows_html = ""
            log_cards_html = ""
            for r in self.results:
                tc_id = r["tc_id"]
                is_flag = "1" if r["is_flagship"] else "0"
                st = r["status"]
                status_bg = "rgb(220, 252, 231)" if st == "PASS" else "rgb(254, 226, 226)"
                status_fg = "rgb(22, 101, 52)" if st == "PASS" else "rgb(153, 27, 27)"
                row_bg = "rgb(254, 252, 232)" if r["is_flagship"] else "rgb(255, 255, 255)"
                steps_br = r["steps"].replace("\n", "<br/>")
                srv_lines_html = "<br/>".join(r["server_logs"])

                table_rows_html += f"""
                <tr id="row-{tc_id}" class="tc-row" data-flagship="{is_flag}" data-status="{st}" style="background-color:{row_bg};">
                    <td style="border:1px solid rgb(203,213,225); padding:8px; font-weight:700;">
                        <div>{tc_id}</div>
                        <button type="button" onclick="jumpToServerLog('{tc_id}')"
                                style="margin-top:4px; background:rgb(2,132,199); color:rgb(255,255,255); border:none; border-radius:4px; padding:3px 7px; font-size:11px; font-weight:600; cursor:pointer;">
                            📜 Nhảy Tới Log Server
                        </button>
                    </td>
                    <td style="border:1px solid rgb(203,213,225); padding:8px; font-weight:700; color:rgb(180,83,9);">{r['flagship_label']}</td>
                    <td style="border:1px solid rgb(203,213,225); padding:8px;">{r['role_group']}</td>
                    <td style="border:1px solid rgb(203,213,225); padding:8px; font-weight:600;">{r['feature']}</td>
                    <td style="border:1px solid rgb(203,213,225); padding:8px;">{r['objective']}</td>
                    <td style="border:1px solid rgb(203,213,225); padding:8px; font-size:12px;">{steps_br}</td>
                    <td style="border:1px solid rgb(203,213,225); padding:8px; font-family:Consolas,monospace; font-size:11.5px;">{r['input_data']}</td>
                    <td style="border:1px solid rgb(203,213,225); padding:8px;">{r['expected']}</td>
                    <td style="border:1px solid rgb(203,213,225); padding:8px;">
                        <div>{r['actual']}</div>
                        <div style="margin-top:4px;">
                            <a href="{r['full_web_url']}" target="_blank" style="color:rgb(37,99,235); font-size:11px; font-weight:600; text-decoration:underline;">
                                🌐 Mở Endpoint: {r['method']} {r['path']}
                            </a>
                        </div>
                    </td>
                    <td style="border:1px solid rgb(203,213,225); padding:8px; background:{status_bg}; color:{status_fg}; font-weight:800; text-align:center;">{st}</td>
                    <td style="border:1px solid rgb(203,213,225); padding:8px; text-align:right; font-family:Consolas,monospace;">{r['time_ms']}</td>
                </tr>
                """

                log_cards_html += f"""
                <div id="srvlog-{tc_id}" class="srv-log-card" style="background:rgb(15,23,42); color:rgb(226,232,240); border:2px solid rgb(51,65,85); border-radius:8px; padding:14px; margin-bottom:12px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid rgb(51,65,85); padding-bottom:8px; margin-bottom:8px;">
                        <div>
                            <strong style="color:rgb(132,204,22); font-size:14px;">[{tc_id}] {r['feature']} ({r['flagship_label']})</strong>
                            <span style="margin-left:10px; font-size:12px; color:rgb(148,163,184);">Khối: {r['role_group']} | Trạng thái: <strong>{st}</strong> ({r['time_ms']})</span>
                        </div>
                        <div style="display:flex; gap:8px;">
                            <a href="{r['full_web_url']}" target="_blank" style="background:rgb(37,99,235); color:rgb(255,255,255); text-decoration:none; padding:4px 10px; border-radius:4px; font-size:11.5px; font-weight:600;">
                                🌐 Mở Trực Tiếp URL Trên Web
                            </a>
                            <button type="button" onclick="jumpBackToRow('{tc_id}')" style="background:rgb(71,85,105); color:rgb(255,255,255); border:none; padding:4px 10px; border-radius:4px; font-size:11.5px; cursor:pointer;">
                                ↑ Lên Bảng Kịch Bản
                            </button>
                        </div>
                    </div>
                    <div style="font-family:Consolas,monospace; font-size:12px; color:rgb(56,189,248); margin-bottom:6px;">
                        <strong>• Bản ghi Nhật ký Máy chủ Web (Flask Server Log):</strong><br/>
                        {srv_lines_html}
                    </div>
                    <pre style="margin:0; background:rgb(9,13,22); color:rgb(203,213,225); padding:10px; border-radius:6px; font-family:Consolas,monospace; font-size:11.5px; white-space:pre-wrap; overflow-x:auto;">{r['step_trace']}</pre>
                </div>
                """

            total_c = len(self.results)
            pass_c = sum(1 for r in self.results if r["status"] == "PASS")
            fail_c = total_c - pass_c
            flag_c = sum(1 for r in self.results if r["is_flagship"])

            interactive_html = f"""<!DOCTYPE html>
            <html lang="vi">
            <head>
                <meta charset="UTF-8">
                <title>Báo Cáo 120 Test Case & Nhật Ký Máy Chủ Web - Nivida</title>
                <style>
                    body {{ font-family: 'Segoe UI', Arial, sans-serif; background: rgb(241, 245, 249); color: rgb(15, 23, 42); margin: 0; padding: 24px; }}
                    .container {{ max-width: 1440px; margin: 0 auto; background: rgb(255, 255, 255); padding: 28px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.08); }}
                    .filter-btn {{ padding: 7px 14px; border: 1px solid rgb(148,163,184); border-radius: 6px; font-weight: 700; cursor: pointer; background: rgb(255,255,255); }}
                    .filter-btn:hover {{ background: rgb(226,232,240); }}
                    .highlight-pulse {{ outline: 4px solid rgb(234, 179, 8) !important; transition: outline 0.3s ease; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div style="border-bottom: 3px solid rgb(118, 185, 0); padding-bottom: 14px; margin-bottom: 18px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
                        <div>
                            <h2 style="margin:0; text-transform:uppercase; color:rgb(15,23,42);">BÁO CÁO KIỂM THỬ TỰ ĐỘNG HỆ THỐNG NIVIDAX & NHẬT KÝ MÁY CHỦ WEB</h2>
                            <p style="margin:4px 0 0; color:rgb(71,85,105); font-size:13.5px;">
                                Thời điểm xuất: <strong>{datetime.now().strftime('%H:%M:%S %d/%m/%Y')}</strong> •
                                Tổng số Test Case: <strong>{total_c}</strong> (Gồm <strong>{flag_c} Test Tiêu Biểu</strong>) •
                                Đạt PASS: <strong style="color:rgb(22,163,74);">{pass_c}</strong> •
                                Lỗi FAIL: <strong style="color:rgb(220,38,38);">{fail_c}</strong>
                            </p>
                        </div>
                        <div style="display:flex; gap:8px; flex-wrap:wrap;">
                            <button class="filter-btn" onclick="filterReportRows('all')">📋 Tất Cả ({total_c})</button>
                            <button class="filter-btn" style="background:rgb(254,240,138);" onclick="filterReportRows('flagship')">★ 40 Test Tiêu Biểu ({flag_c})</button>
                            <button class="filter-btn" style="background:rgb(220,252,231);" onclick="filterReportRows('PASS')">✅ Đạt PASS ({pass_c})</button>
                            <button class="filter-btn" style="background:rgb(254,226,226);" onclick="filterReportRows('FAIL')">❌ Lỗi FAIL ({fail_c})</button>
                            <button class="filter-btn" style="background:rgb(15,23,42); color:rgb(255,255,255);" onclick="window.print()">🖨 In / Lưu PDF</button>
                        </div>
                    </div>

                    <table style="width:100%; border-collapse:collapse; font-size:12.5px; margin-bottom:32px;">
                        <thead>
                            <tr style="background:rgb(15,23,42); color:rgb(255,255,255); text-align:left;">
                                <th style="padding:10px; border:1px solid rgb(51,65,85); width:115px;">Mã Test & Link Log</th>
                                <th style="padding:10px; border:1px solid rgb(51,65,85); width:95px;">Phân Loại</th>
                                <th style="padding:10px; border:1px solid rgb(51,65,85); width:120px;">Khối Nghiệp Vụ</th>
                                <th style="padding:10px; border:1px solid rgb(51,65,85); width:140px;">Chức Năng</th>
                                <th style="padding:10px; border:1px solid rgb(51,65,85);">Mục Tiêu Kiểm Thử</th>
                                <th style="padding:10px; border:1px solid rgb(51,65,85);">Các Bước Thực Hiện</th>
                                <th style="padding:10px; border:1px solid rgb(51,65,85); width:150px;">Dữ Liệu Đầu Vào</th>
                                <th style="padding:10px; border:1px solid rgb(51,65,85);">Kết Quả Mong Đợi</th>
                                <th style="padding:10px; border:1px solid rgb(51,65,85);">Phản Hồi & Link Web</th>
                                <th style="padding:10px; border:1px solid rgb(51,65,85); width:75px;">Kết Quả</th>
                                <th style="padding:10px; border:1px solid rgb(51,65,85); width:75px;">Độ Trễ</th>
                            </tr>
                        </thead>
                        <tbody>
                            {table_rows_html}
                        </tbody>
                    </table>

                    <h3 style="border-bottom:2px solid rgb(15,23,42); padding-bottom:8px; text-transform:uppercase;">
                        📟 PHỤ LỤC NHẬT KÝ MÁY CHỦ WEB (WEB SERVER LOGS ĐỒNG BỘ TỪNG TEST CASE)
                    </h3>
                    <p style="font-size:13px; color:rgb(71,85,105); margin-top:0;">
                        Mỗi khối dưới đây lưu trữ nguyên vẹn bản ghi HTTP Request/Response trên máy chủ Flask (<code>logs/web_server.log</code>) tương ứng với từng Test Case.
                    </p>
                    <div>
                        {log_cards_html}
                    </div>
                </div>

                <script>
                    function jumpToServerLog(tcId) {{
                        const el = document.getElementById('srvlog-' + tcId);
                        if (!el) return;
                        document.querySelectorAll('.srv-log-card').forEach(c => c.classList.remove('highlight-pulse'));
                        el.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
                        el.classList.add('highlight-pulse');
                    }}
                    function jumpBackToRow(tcId) {{
                        const el = document.getElementById('row-' + tcId);
                        if (!el) return;
                        el.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
                    }}
                    function filterReportRows(mode) {{
                        document.querySelectorAll('.tc-row').forEach(row => {{
                            if (mode === 'all') {{
                                row.style.display = '';
                            }} else if (mode === 'flagship') {{
                                row.style.display = row.getAttribute('data-flagship') === '1' ? '' : 'none';
                            }} else {{
                                row.style.display = row.getAttribute('data-status') === mode ? '' : 'none';
                            }}
                        }});
                    }}
                </script>
            </body>
            </html>"""
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(interactive_html)

        messagebox.showinfo("Xuất Báo Cáo Thành Công", f"Đã lưu báo cáo ({len(self.results)} Test Case kèm Nhật ký Máy chủ Web) tại:\n{os.path.abspath(file_path)}")


if __name__ == "__main__":
    root = tk.Tk()
    app = NividaXAutoTesterGUI(root)
    root.mainloop()
