import json
import time
import os
import webbrowser
import threading
import traceback
import urllib.request
import urllib.parse
import urllib.error
import http.cookiejar
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from qa_session_manager import (
    QASessionManager,
    QA_RUBRIC_CRITERIA,
    DEFECT_SEVERITY_LEVELS,
    evaluate_tc_score_and_severity,
    build_native_xlsx_file
)
from qa_test_scenarios_40 import run_40_qa_scenarios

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
                l_code, l_body, _ = self.request("GET", f"/api/settings/server-logs?tc_id={urllib.parse.quote(tc_id)}&limit=6")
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
        self.root.title("Công Cụ Kiểm Thử Bán Tự Động & Giám Sát Trực Quan Nivida (40 Test Case: Chức Năng & Phi Chức Năng)")
        self.root.geometry("1420x860")
        self.root.configure(bg=hx("0f172a"))
        self.results = []
        self.running = False
        self.stop_requested = False
        self.filter_mode = "all"
        self.session_mgr = None
        self.preview_photo_refs = []
        self.build_ui()

    def build_ui(self):
        top_frame = tk.Frame(self.root, bg=hx("1e293b"), padx=14, pady=8)
        top_frame.pack(fill=tk.X)

        tk.Label(
            top_frame,
            text="🛠 CÔNG CỤ KIỂM THỬ BÁN TỰ ĐỘNG & CHẤM ĐIỂM TIÊU CHUẨN QA (40 KỊCH BẢN • CHỨC NĂNG & PHI CHỨC NĂNG)",
            font=("Segoe UI", 11, "bold"),
            fg=hx("84cc16"),
            bg=hx("1e293b")
        ).pack(side=tk.LEFT)

        self.status_lbl = tk.Label(
            top_frame,
            text="Sẵn sàng | Đạt: 0 | Cần xem lại (Vàng): 0 | Không đạt: 0",
            font=("Segoe UI", 10, "bold"),
            fg=hx("38bdf8"),
            bg=hx("1e293b")
        )
        self.status_lbl.pack(side=tk.RIGHT)

        session_bar = tk.Frame(self.root, bg=hx("0f172a"), padx=14, pady=6)
        session_bar.pack(fill=tk.X)

        tk.Label(session_bar, text="👤 Họ tên Người kiểm thử:", font=("Segoe UI", 9, "bold"), fg=hx("f8fafc"), bg=hx("0f172a")).pack(side=tk.LEFT)
        self.tester_name_var = tk.StringVar(value="Nguyễn Hưng")
        tk.Entry(session_bar, textvariable=self.tester_name_var, width=20, font=("Segoe UI", 9, "bold"), bg=hx("1e293b"), fg=hx("a3e635"), insertbackground=hx("ffffff")).pack(side=tk.LEFT, padx=(4, 14))

        tk.Label(session_bar, text="⚙️ Chế độ kiểm thử:", font=("Segoe UI", 9, "bold"), fg=hx("f8fafc"), bg=hx("0f172a")).pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(value="auto")
        tk.Radiobutton(
            session_bar, text="⚡ Tự động (Chạy liền mạch 40 TC & Chụp ảnh thật)", variable=self.mode_var, value="auto",
            font=("Segoe UI", 9, "bold"), bg=hx("0f172a"), fg=hx("38bdf8"), selectcolor=hx("1e293b"), activebackground=hx("0f172a")
        ).pack(side=tk.LEFT, padx=4)
        tk.Radiobutton(
            session_bar, text="👁 Bán tự động (Có giám sát & Xác nhận từng bước)", variable=self.mode_var, value="supervised",
            font=("Segoe UI", 9, "bold"), bg=hx("0f172a"), fg=hx("facc15"), selectcolor=hx("1e293b"), activebackground=hx("0f172a")
        ).pack(side=tk.LEFT, padx=4)

        self.open_browser_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            session_bar, text="🌐 Tự mở & chụp các Tab trình duyệt Web (Cả Tự động & Giám sát)", variable=self.open_browser_var,
            font=("Segoe UI", 9, "bold"), bg=hx("0f172a"), fg=hx("a3e635"), selectcolor=hx("1e293b"), activebackground=hx("0f172a")
        ).pack(side=tk.LEFT, padx=10)

        btn_bar = tk.Frame(self.root, bg=hx("1e293b"), padx=14, pady=7)
        btn_bar.pack(fill=tk.X)

        btn_style = {"font": ("Segoe UI", 9, "bold"), "padx": 10, "pady": 5, "bd": 0, "cursor": "hand2"}

        tk.Button(
            btn_bar, text="🚀 BẮT ĐẦU PHIÊN TEST (40 KỊCH BẢN)", bg=hx("76b900"), fg=hx("ffffff"),
            command=lambda: self.start_qa_session("all"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="⚙️ Chạy 28 TC Chức Năng (Functional)", bg=hx("0284c7"), fg=hx("ffffff"),
            command=lambda: self.start_qa_session("functional"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="🛡 Chạy 12 TC Phi Chức Năng (Non-Functional)", bg=hx("7c3aed"), fg=hx("ffffff"),
            command=lambda: self.start_qa_session("non_functional"), **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="📐 Bộ Tiêu Chuẩn Chấm Điểm & Cấp Độ Lỗi", bg=hx("eab308"), fg=hx("111827"),
            command=self.show_rubric_standards_modal, **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="📂 Mở Thư Mục Ảnh & Log Độc Lập", bg=hx("0d9488"), fg=hx("ffffff"),
            command=self.open_current_session_folder, **btn_style
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            btn_bar, text="📊 XUẤT EXCEL (.XLSX - FONT TIMES NEW ROMAN)", bg=hx("16a34a"), fg=hx("ffffff"),
            command=lambda: self.export_qa_report("xlsx"), **btn_style
        ).pack(side=tk.RIGHT, padx=3)

        tk.Button(
            btn_bar, text="🌐 XUẤT BÁO CÁO HTML / PDF (KÈM ẢNH CHỤP)", bg=hx("2563eb"), fg=hx("ffffff"),
            command=lambda: self.export_qa_report("html"), **btn_style
        ).pack(side=tk.RIGHT, padx=3)

        filter_bar = tk.Frame(self.root, bg=hx("0f172a"), padx=14, pady=4)
        filter_bar.pack(fill=tk.X)

        tk.Label(filter_bar, text="Lọc nhanh bảng kết quả:", font=("Segoe UI", 8, "bold"), fg=hx("94a3b8"), bg=hx("0f172a")).pack(side=tk.LEFT, padx=(0, 6))
        for lbl, mode_key, bg_c in [
            ("Tất cả (40)", "all", "334155"),
            ("Chức năng (28)", "Chức năng", "0369a1"),
            ("Phi chức năng (12)", "Phi chức năng", "6d28d9"),
            ("🟢 ĐẠT (PASS)", "ĐẠT (PASS)", "15803d"),
            ("🟡 CẦN XEM LẠI (Vàng)", "CẦN XEM LẠI (REVIEW)", "ca8a04"),
            ("🔴 KHÔNG ĐẠT (FAIL)", "KHÔNG ĐẠT (FAIL)", "b91c1c")
        ]:
            tk.Button(
                filter_bar, text=lbl, bg=hx(bg_c), fg=hx("ffffff"),
                command=lambda m=mode_key: self.apply_tree_filter(m),
                font=("Segoe UI", 8, "bold"), padx=8, pady=2, bd=0, cursor="hand2"
            ).pack(side=tk.LEFT, padx=2)

        self.session_info_lbl = tk.Label(
            filter_bar, text="Thư mục phiên: Chưa khởi tạo", font=("Consolas", 8), fg=hx("a3e635"), bg=hx("0f172a")
        )
        self.session_info_lbl.pack(side=tk.RIGHT)

        mid_frame = tk.Frame(self.root, bg=hx("0f172a"), padx=14, pady=4)
        mid_frame.pack(fill=tk.BOTH, expand=True)

        columns = (
            "tc_id", "group_type", "title", "step_actuals",
            "screenshots", "score_severity", "verdict"
        )
        self.tree = ttk.Treeview(mid_frame, columns=columns, show="headings", height=16)
        headings = {
            "tc_id": ("Mã TC", 95),
            "group_type": ("Phân Nhóm", 105),
            "title": ("Tên Kịch Bản & Nút Bấm Kiểm Thử", 230),
            "step_actuals": ("Kết Quả Thực Tế Trả Về Sau Từng Bước (Giao Diện & API)", 450),
            "screenshots": ("Ảnh Chụp Màn Hình Các Bước", 195),
            "score_severity": ("Điểm Tiêu Chuẩn & Cấp Độ Lỗi", 185),
            "verdict": ("Xếp Loại", 120)
        }
        for col, (text, width) in headings.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor=tk.W)

        self.tree.tag_configure("pass_row", background=hx("dcfce7"))
        self.tree.tag_configure("review_row", background=hx("fef08a"))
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
            text="📟 Nhật Ký Báo Cáo Độc Lập & Đồng Bộ Máy Chủ (Bấm đúp vào bất kỳ dòng nào trên bảng để xem Ảnh chụp màn hình thật & Đổi xếp loại Đạt / Cần xem lại / Không đạt):",
            font=("Segoe UI", 9, "bold"), fg=hx("a3e635"), bg=hx("0f172a")
        ).pack(anchor=tk.W)
        self.log_text = tk.Text(log_frame, height=8, bg=hx("090d16"), fg=hx("e2e8f0"), font=("Consolas", 9))
        self.log_text.pack(fill=tk.X, pady=3)

    def append_log(self, msg):
        now_str = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        line = f"[{now_str}] {msg}\n"
        self.root.after(0, lambda: (self.log_text.insert(tk.END, line), self.log_text.see(tk.END)))

    def update_live_counter(self):
        total = len(self.results)
        pass_c = sum(1 for r in self.results if r["verdict"] == "ĐẠT (PASS)")
        rev_c = sum(1 for r in self.results if r["verdict"] == "CẦN XEM LẠI (REVIEW)")
        fail_c = sum(1 for r in self.results if r["verdict"] == "KHÔNG ĐẠT (FAIL)")
        avg_score = round(sum(r["score"] for r in self.results) / total, 1) if total > 0 else 0.0
        self.status_lbl.config(
            text=f"Đã chạy: {total}/40 | Điểm TB: {avg_score}% | 🟢 ĐẠT: {pass_c} | 🟡 CẦN XEM LẠI: {rev_c} | 🔴 KHÔNG ĐẠT: {fail_c}"
        )

    def open_current_session_folder(self):
        if not self.session_mgr or not os.path.isdir(self.session_mgr.session_dir):
            messagebox.showinfo("Chưa có phiên", "Hãy bấm '🚀 BẮT ĐẦU PHIÊN TEST' để khởi tạo thư mục ảnh và log của phiên!")
            return
        try:
            os.startfile(self.session_mgr.session_dir)
        except Exception:
            webbrowser.open(self.session_mgr.session_dir)

    def show_rubric_standards_modal(self):
        win = tk.Toplevel(self.root)
        win.title("Bộ Tiêu Chuẩn Chấm Điểm Tester & Phân Cấp Lỗi (QA Rubric Standards)")
        win.geometry("860x540")
        win.configure(bg=hx("0f172a"))

        txt = tk.Text(win, bg=hx("1e293b"), fg=hx("f8fafc"), font=("Consolas", 10), padx=14, pady=14, wrap=tk.WORD)
        txt.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        content = "=== I. BỘ TIÊU CHUẨN CHẤM ĐIỂM KIỂM THỬ (THANG ĐIỂM 100%) ===\n\n"
        for c in QA_RUBRIC_CRITERIA:
            content += f"• {c['name']} — Trọng số: {c['weight_pct']}% ({c['max_points']} điểm)\n  Mô tả: {c['description']}\n\n"

        content += "=== II. BẢNG PHÂN CẤP MỨC ĐỘ LỖI (DEFECT SEVERITY LEVELS 0 -> 4) & XẾP LOẠI ===\n\n"
        for lv, info in DEFECT_SEVERITY_LEVELS.items():
            content += (
                f"• {info['label']}  ==>  Xếp loại: [{info['verdict']}]\n"
                f"  Tiêu chí đánh giá: {info['criteria_desc']}\n\n"
            )
        txt.insert(tk.END, content)
        txt.config(state=tk.DISABLED)

    def load_tk_png_preview(self, parent_frame, img_path):
        if not os.path.isfile(img_path) or os.path.getsize(img_path) == 0:
            return
        try:
            tk_im = tk.PhotoImage(file=img_path)
            self.preview_photo_refs.append(tk_im)
            lbl_im = tk.Label(parent_frame, image=tk_im, bg=hx("1e293b"), bd=2, relief=tk.SOLID)
            lbl_im.pack(side=tk.LEFT, padx=6)
        except Exception:
            pass

    def ask_supervised_step_confirmation(self, item):
        if self.mode_var.get() != "supervised":
            return None

        decision_holder = {"choice": None}
        evt = threading.Event()

        def show_dialog():
            dlg = tk.Toplevel(self.root)
            dlg.title(f"👁 Giám Sát Từng Bước [{item['tc_id']}] - Người test: {self.session_mgr.tester_name}")
            dlg.geometry("980x650")
            dlg.configure(bg=hx("0f172a"))
            dlg.attributes("-topmost", True)

            tk.Label(
                dlg,
                text=f"[{item['tc_id']}] ({item['group_type']}) {item['title']}",
                font=("Segoe UI", 11, "bold"), fg=hx("a3e635"), bg=hx("0f172a")
            ).pack(anchor=tk.W, padx=14, pady=(10, 4))

            info_box = tk.Text(dlg, height=10, bg=hx("1e293b"), fg=hx("f8fafc"), font=("Consolas", 9), padx=10, pady=8, wrap=tk.WORD)
            info_box.pack(fill=tk.X, padx=14, pady=4)
            info_box.insert(tk.END, (
                f"• KẾT QUẢ THỰC TẾ BƯỚC 1 (Giao diện & Nút bấm):\n  {item['step1_actual']}\n  [Ảnh chụp Bước 1: {item['img1_name']}]\n\n"
                f"• KẾT QUẢ THỰC TẾ BƯỚC 2 (Phản hồi API & Đối chiếu SQLite):\n  {item['step2_actual']}\n  [Ảnh chụp Bước 2: {item['img2_name']}]\n\n"
                f"• LOG MÁY CHỦ ĐỘC LẬP:\n  " + "\n  ".join(item["server_logs"]) + "\n\n"
                f"• ĐIỂM TỰ ĐỘNG TÍNH THEO BỘ TIÊU CHUẨN: {item['percent_str']} | {item['severity_label']} -> {item['verdict']}"
            ))
            info_box.config(state=tk.DISABLED)

            img_frame = tk.Frame(dlg, bg=hx("0f172a"))
            img_frame.pack(fill=tk.X, padx=14, pady=6)
            self.load_tk_png_preview(img_frame, item["img1_abs"])
            self.load_tk_png_preview(img_frame, item["img2_abs"])

            btn_row = tk.Frame(dlg, bg=hx("0f172a"), pady=8)
            btn_row.pack(fill=tk.X, padx=14)

            def choose(val):
                if val == "auto_rest":
                    self.mode_var.set("auto")
                    decision_holder["choice"] = None
                elif val == "stop":
                    self.stop_requested = True
                    decision_holder["choice"] = None
                else:
                    decision_holder["choice"] = val
                dlg.destroy()
                evt.set()

            tk.Button(
                btn_row, text="🟢 Xác nhận ĐẠT (PASS) -> Bước tiếp", bg=hx("16a34a"), fg=hx("ffffff"),
                font=("Segoe UI", 9, "bold"), padx=12, pady=6, bd=0, command=lambda: choose("pass")
            ).pack(side=tk.LEFT, padx=4)

            tk.Button(
                btn_row, text="🟡 CẦN XEM LẠI (Màu Vàng) -> Bước tiếp", bg=hx("eab308"), fg=hx("111827"),
                font=("Segoe UI", 9, "bold"), padx=12, pady=6, bd=0, command=lambda: choose("review")
            ).pack(side=tk.LEFT, padx=4)

            tk.Button(
                btn_row, text="🔴 Báo KHÔNG ĐẠT (FAIL) -> Bước tiếp", bg=hx("dc2626"), fg=hx("ffffff"),
                font=("Segoe UI", 9, "bold"), padx=12, pady=6, bd=0, command=lambda: choose("fail")
            ).pack(side=tk.LEFT, padx=4)

            tk.Button(
                btn_row, text="⏩ Chạy Tự Động phần còn lại", bg=hx("0284c7"), fg=hx("ffffff"),
                font=("Segoe UI", 9, "bold"), padx=10, pady=6, bd=0, command=lambda: choose("auto_rest")
            ).pack(side=tk.RIGHT, padx=4)

            dlg.protocol("WM_DELETE_WINDOW", lambda: choose(None))

        self.root.after(0, show_dialog)
        evt.wait()
        return decision_holder["choice"]

    def process_two_step_case(
        self, tc_id, group_type, title,
        step1_title, step1_url, step1_code, step1_ms, step1_actual,
        step2_title, step2_url, step2_code, step2_ms, step2_actual,
        ui_ok, logic_ok, db_ok, server_logs, open_browser=False
    ):
        if self.stop_requested:
            return False

        full_u1 = f"{BASE_URL}{step1_url}" if str(step1_url).startswith("/") else str(step1_url)
        full_u2 = f"{BASE_URL}{step2_url}" if str(step2_url).startswith("/") else str(step2_url)

        img1_abs, img1_rel = self.session_mgr.capture_step_screenshot(
            tc_id, 1, step1_title, full_u1, step1_code, step1_actual, open_browser=open_browser
        )
        img2_abs, img2_rel = self.session_mgr.capture_step_screenshot(
            tc_id, 2, step2_title, full_u2, step2_code, step2_actual, open_browser=open_browser
        )

        srv_lines = server_logs if isinstance(server_logs, list) and server_logs else [
            f'[{tc_id}] 127.0.0.1 - "{step2_url}" {step2_code}'
        ]
        self.session_mgr.write_independent_step_log(
            tc_id, 1, step1_title, full_u1, step1_code, step1_ms, step1_actual, f"HTTP {step1_code}", srv_lines[0]
        )
        self.session_mgr.write_independent_step_log(
            tc_id, 2, step2_title, full_u2, step2_code, step2_ms, step2_actual, f"HTTP {step2_code}", srv_lines[-1]
        )

        total_ms = round(step1_ms + step2_ms, 1)
        eval_res = evaluate_tc_score_and_severity(ui_ok, logic_ok, db_ok, total_ms, tester_override=None)

        img1_name = os.path.basename(img1_abs)
        img2_name = os.path.basename(img2_abs)
        combined_actuals = f"• B1: {step1_actual} | • B2: {step2_actual}"

        item = {
            "tc_id": tc_id,
            "group_type": group_type,
            "title": title,
            "step1_title": step1_title,
            "step1_url": full_u1,
            "step1_actual": step1_actual,
            "step2_title": step2_title,
            "step2_url": full_u2,
            "step2_actual": step2_actual,
            "step_actuals_summary": combined_actuals,
            "img1_abs": img1_abs,
            "img1_rel": img1_rel,
            "img1_name": img1_name,
            "img2_abs": img2_abs,
            "img2_rel": img2_rel,
            "img2_name": img2_name,
            "screenshots_label": f"{img1_name}, {img2_name}",
            "score": eval_res["score"],
            "percent_str": eval_res["percent_str"],
            "ui_pts": eval_res["ui_pts"],
            "logic_pts": eval_res["logic_pts"],
            "db_pts": eval_res["db_pts"],
            "severity_level": eval_res["severity_level"],
            "severity_label": eval_res["severity_label"],
            "score_severity_summary": f"{eval_res['percent_str']} • {eval_res['severity_label']}",
            "verdict": eval_res["verdict"],
            "color_bg": eval_res["color_bg"],
            "color_fg": eval_res["color_fg"],
            "elapsed_ms": total_ms,
            "server_logs": srv_lines,
            "timestamp": datetime.now().strftime("%H:%M:%S %d/%m/%Y")
        }

        override = self.ask_supervised_step_confirmation(item)
        if override in ("pass", "review", "fail"):
            eval_res = evaluate_tc_score_and_severity(ui_ok, logic_ok, db_ok, total_ms, tester_override=override)
            item["score"] = eval_res["score"]
            item["percent_str"] = eval_res["percent_str"]
            item["severity_level"] = eval_res["severity_level"]
            item["severity_label"] = eval_res["severity_label"]
            item["score_severity_summary"] = f"{eval_res['percent_str']} • {eval_res['severity_label']}"
            item["verdict"] = eval_res["verdict"]
            item["color_bg"] = eval_res["color_bg"]
            item["color_fg"] = eval_res["color_fg"]

        self.results.append(item)

        def insert_row():
            self.update_live_counter()
            tag = "pass_row"
            if item["verdict"] == "CẦN XEM LẠI (REVIEW)":
                tag = "review_row"
            elif item["verdict"] == "KHÔNG ĐẠT (FAIL)":
                tag = "fail_row"

            self.tree.insert(
                "", tk.END,
                values=(
                    item["tc_id"],
                    item["group_type"],
                    item["title"],
                    item["step_actuals_summary"],
                    item["screenshots_label"],
                    item["score_severity_summary"],
                    item["verdict"]
                ),
                tags=(tag,)
            )

        self.root.after(0, insert_row)
        self.append_log(
            f"[{item['verdict']}] {tc_id} ({group_type}) - {item['score_severity_summary']} | Ảnh: {item['screenshots_label']}"
        )
        return not self.stop_requested

    def apply_tree_filter(self, mode):
        self.filter_mode = mode
        for row in self.tree.get_children():
            self.tree.delete(row)
        for item in self.results:
            if mode in ("Chức năng", "Phi chức năng") and item["group_type"] != mode:
                continue
            if mode in ("ĐẠT (PASS)", "CẦN XEM LẠI (REVIEW)", "KHÔNG ĐẠT (FAIL)") and item["verdict"] != mode:
                continue
            tag = "pass_row"
            if item["verdict"] == "CẦN XEM LẠI (REVIEW)":
                tag = "review_row"
            elif item["verdict"] == "KHÔNG ĐẠT (FAIL)":
                tag = "fail_row"
            self.tree.insert(
                "", tk.END,
                values=(
                    item["tc_id"], item["group_type"], item["title"],
                    item["step_actuals_summary"], item["screenshots_label"],
                    item["score_severity_summary"], item["verdict"]
                ),
                tags=(tag,)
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
        win.title(f"Hồ Sơ Chi Tiết & Ảnh Chụp Màn Hình [{tc_id}] - {found['title']}")
        win.geometry("980x660")
        win.configure(bg=hx("0f172a"))

        txt = tk.Text(win, height=11, bg=hx("1e293b"), fg=hx("f8fafc"), font=("Consolas", 9), padx=12, pady=10, wrap=tk.WORD)
        txt.pack(fill=tk.X, padx=14, pady=8)
        txt.insert(tk.END, (
            f"=== HỒ SƠ KIỂM THỬ {found['tc_id']} ({found['group_type']}) ===\n"
            f"• Tên kịch bản      : {found['title']}\n"
            f"• Người kiểm thử    : {self.session_mgr.tester_name if self.session_mgr else 'N/A'}\n"
            f"• Bước 1 ({found['step1_title']}):\n  -> Kết quả thực tế: {found['step1_actual']}\n  -> Ảnh Bước 1     : {found['img1_abs']}\n\n"
            f"• Bước 2 ({found['step2_title']}):\n  -> Kết quả thực tế: {found['step2_actual']}\n  -> Ảnh Bước 2     : {found['img2_abs']}\n\n"
            f"• Chấm điểm Tiêu chuẩn: Giao diện ({found['ui_pts']}/30đ) + Logic API ({found['logic_pts']}/40đ) + SQLite/SLA ({found['db_pts']}/30đ) = {found['percent_str']}\n"
            f"• Phân cấp lỗi & Xếp loại: {found['severity_label']}  ==>  [{found['verdict']}]\n"
            f"• Log Server độc lập:\n  " + "\n  ".join(found["server_logs"])
        ))
        txt.config(state=tk.DISABLED)

        img_row = tk.Frame(win, bg=hx("0f172a"))
        img_row.pack(fill=tk.X, padx=14, pady=4)
        self.load_tk_png_preview(img_row, found["img1_abs"])
        self.load_tk_png_preview(img_row, found["img2_abs"])

        override_bar = tk.Frame(win, bg=hx("0f172a"), pady=8)
        override_bar.pack(fill=tk.X, padx=14)
        tk.Label(override_bar, text="Thay đổi xếp loại của Tester:", font=("Segoe UI", 9, "bold"), fg=hx("f8fafc"), bg=hx("0f172a")).pack(side=tk.LEFT, padx=4)

        def set_manual_verdict(new_ov):
            ev = evaluate_tc_score_and_severity(True, True, True, found["elapsed_ms"], tester_override=new_ov)
            found["score"] = ev["score"]
            found["percent_str"] = ev["percent_str"]
            found["severity_level"] = ev["severity_level"]
            found["severity_label"] = ev["severity_label"]
            found["score_severity_summary"] = f"{ev['percent_str']} • {ev['severity_label']}"
            found["verdict"] = ev["verdict"]
            found["color_bg"] = ev["color_bg"]
            found["color_fg"] = ev["color_fg"]
            self.apply_tree_filter(self.filter_mode)
            self.update_live_counter()
            win.destroy()

        tk.Button(override_bar, text="🟢 Đổi thành ĐẠT (PASS)", bg=hx("16a34a"), fg=hx("ffffff"), font=("Segoe UI", 8, "bold"), padx=10, pady=4, bd=0, command=lambda: set_manual_verdict("pass")).pack(side=tk.LEFT, padx=4)
        tk.Button(override_bar, text="🟡 Đổi thành CẦN XEM LẠI (Vàng)", bg=hx("eab308"), fg=hx("111827"), font=("Segoe UI", 8, "bold"), padx=10, pady=4, bd=0, command=lambda: set_manual_verdict("review")).pack(side=tk.LEFT, padx=4)
        tk.Button(override_bar, text="🔴 Đổi thành KHÔNG ĐẠT (FAIL)", bg=hx("dc2626"), fg=hx("ffffff"), font=("Segoe UI", 8, "bold"), padx=10, pady=4, bd=0, command=lambda: set_manual_verdict("fail")).pack(side=tk.LEFT, padx=4)

    def start_qa_session(self, suite_group="all"):
        if self.running:
            messagebox.showwarning("Đang chạy", "Phiên kiểm thử đang thực thi, vui lòng đợi hoặc xác nhận bước hiện tại!")
            return

        tester_name = self.tester_name_var.get().strip()
        if not tester_name:
            messagebox.showwarning("Thiếu họ tên", "Vui lòng nhập Họ và tên Người kiểm thử trước khi bắt đầu phiên!")
            return

        self.results.clear()
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.log_text.delete("1.0", tk.END)
        self.stop_requested = False
        self.running = True

        mode = self.mode_var.get()
        self.session_mgr = QASessionManager(tester_name=tester_name, mode=mode)
        self.session_mgr.gui_root = self.root
        self.session_info_lbl.config(text=f"Phiên: {self.session_mgr.session_folder_name} (Đã lưu trữ {self.session_mgr.archived_count} phiên cũ)")
        self.append_log(f"=== KHỞI TẠO PHIÊN MỚI: {self.session_mgr.session_folder_name} | Tester: {tester_name} ===")
        self.append_log(f"• Đã tự động chuyển {self.session_mgr.archived_count} thư mục phiên cũ sang: test_sessions/archive_lich_su/")
        self.append_log(f"• Thư mục lưu ảnh chụp từng bước: {self.session_mgr.screenshots_dir}")
        self.append_log(f"• Tệp Log báo cáo độc lập: {self.session_mgr.independent_log_path}")

        t = threading.Thread(target=self.run_worker, args=(suite_group,), daemon=True)
        t.start()

    def run_worker(self, suite_group):
        try:
            bot = BotHttpSession(BASE_URL)
            open_br = bool(self.open_browser_var.get())
            run_40_qa_scenarios(self, bot, self.session_mgr, filter_group=suite_group, open_browser=open_br)
            self.append_log(f"=== HOÀN TẤT 100% PHIÊN KIỂM THỬ CỦA {self.session_mgr.tester_name}: ĐÃ CHỤP ẢNH TAB TRÌNH DUYỆT & GHI LOG ĐỘC LẬP ===")
        except Exception as e:
            self.append_log(f"[LỖI NGOẠI LỆ]: {e}\n{traceback.format_exc()}")
        finally:
            self.running = False

    def export_qa_report(self, fmt="xlsx"):
        if not self.results or not self.session_mgr:
            messagebox.showwarning("Chưa có dữ liệu", "Hãy chạy phiên kiểm thử trước khi xuất báo cáo!")
            return

        if fmt == "xlsx":
            xlsx_path = os.path.join(self.session_mgr.session_dir, f"Bao_Cao_QA_40_TC_{self.session_mgr.session_folder_name}.xlsx")
            build_native_xlsx_file(xlsx_path, self.session_mgr, self.results)
            try:
                os.startfile(xlsx_path)
            except Exception:
                pass
            messagebox.showinfo(
                "Xuất Excel Chuẩn (.XLSX - Font Times New Roman) Thành Công",
                f"Đã tạo tệp Excel chuẩn OpenXML (.xlsx - Font Times New Roman) tại:\n{xlsx_path}"
            )
            return

        html_path = os.path.join(self.session_mgr.session_dir, f"Bao_Cao_QA_40_TC_{self.session_mgr.session_folder_name}.html")
        rows_html = ""
        for r in self.results:
            img1_src = r["img1_rel"].replace("\\", "/")
            img2_src = r["img2_rel"].replace("\\", "/")
            srv_log_str = "<br/>".join(r["server_logs"])

            rows_html += f"""
            <tr style="background-color:{r['color_bg']};">
                <td style="border:1px solid rgb(100,116,139); padding:7px; font-weight:800;">{r['tc_id']}</td>
                <td style="border:1px solid rgb(100,116,139); padding:7px; font-weight:700;">{r['group_type']}</td>
                <td style="border:1px solid rgb(100,116,139); padding:7px; font-weight:700;">{r['title']}</td>
                <td style="border:1px solid rgb(100,116,139); padding:7px; font-size:12pt; line-height:1.45;">
                    <div><strong>• Bước 1 ({r['step1_title']}):</strong> {r['step1_actual']}</div>
                    <div style="margin-top:4px;"><strong>• Bước 2 ({r['step2_title']}):</strong> {r['step2_actual']}</div>
                    <div style="margin-top:4px; font-family:Consolas,monospace; font-size:10pt; color:rgb(30,64,175);">
                        <strong>Log Độc Lập:</strong> {srv_log_str}
                    </div>
                </td>
                <td style="border:1px solid rgb(100,116,139); padding:6px; text-align:center;">
                    <div style="display:flex; gap:6px; justify-content:center; flex-wrap:wrap;">
                        <div>
                            <img src="{img1_src}" alt="{r['img1_name']}" style="width:155px; height:95px; object-fit:cover; border:1px solid rgb(15,23,42); border-radius:4px;"/>
                            <div style="font-size:9.5pt; font-family:Consolas,monospace;">{r['img1_name']}</div>
                        </div>
                        <div>
                            <img src="{img2_src}" alt="{r['img2_name']}" style="width:155px; height:95px; object-fit:cover; border:1px solid rgb(15,23,42); border-radius:4px;"/>
                            <div style="font-size:9.5pt; font-family:Consolas,monospace;">{r['img2_name']}</div>
                        </div>
                    </div>
                </td>
                <td style="border:1px solid rgb(100,116,139); padding:7px; font-weight:700;">
                    <div style="font-size:12.5pt;">{r['percent_str']}</div>
                    <div style="font-size:10.5pt; color:rgb(71,85,105);">UI: {r['ui_pts']}/30 | Logic: {r['logic_pts']}/40 | SQL: {r['db_pts']}/30</div>
                    <div style="margin-top:3px; font-size:11pt; color:{r['color_fg']};">{r['severity_label']}</div>
                </td>
                <td style="border:1px solid rgb(100,116,139); padding:7px; text-align:center; font-weight:800; color:{r['color_fg']}; font-size:12pt;">
                    {r['verdict']}
                </td>
            </tr>
            """

        rubric_rows = "".join([
            f"<tr>"
            f"<td style='border:1px solid rgb(100,116,139); padding:6px; font-weight:bold;'>{c['name']}</td>"
            f"<td style='border:1px solid rgb(100,116,139); padding:6px; text-align:center; font-weight:bold;'>{c['weight_pct']}% ({c['max_points']} điểm)</td>"
            f"<td style='border:1px solid rgb(100,116,139); padding:6px;'>{c['description']}</td>"
            f"</tr>"
            for c in QA_RUBRIC_CRITERIA
        ])

        sev_rows = "".join([
            f"<tr style='background-color:{info['color_bg']}; color:{info['color_fg']};'>"
            f"<td style='border:1px solid rgb(100,116,139); padding:6px; font-weight:bold;'>{info['label']}</td>"
            f"<td style='border:1px solid rgb(100,116,139); padding:6px; font-weight:bold; text-align:center;'>{info['verdict']}</td>"
            f"<td style='border:1px solid rgb(100,116,139); padding:6px;'>{info['criteria_desc']}</td>"
            f"</tr>"
            for _, info in DEFECT_SEVERITY_LEVELS.items()
        ])

        total_c = len(self.results)
        pass_c = sum(1 for r in self.results if r["verdict"] == "ĐẠT (PASS)")
        rev_c = sum(1 for r in self.results if r["verdict"] == "CẦN XEM LẠI (REVIEW)")
        fail_c = sum(1 for r in self.results if r["verdict"] == "KHÔNG ĐẠT (FAIL)")
        avg_sc = round(sum(r["score"] for r in self.results) / max(1, total_c), 1)

        html_doc = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>Báo Cáo Kiểm Thử Bán Tự Động & Chấm Điểm QA - {self.session_mgr.tester_name}</title>
    <style>
        body {{ font-family: 'Times New Roman', Times, serif; background: rgb(241,245,249); color: rgb(15,23,42); margin: 0; padding: 20px; font-size: 12pt; }}
        .page-box {{ max-width: 1380px; margin: 0 auto; background: rgb(255,255,255); padding: 24px; border-radius: 10px; box-shadow: 0 4px 16px rgba(0,0,0,0.08); }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 18px; font-size: 11.5pt; font-family: 'Times New Roman', Times, serif; }}
        th {{ background: rgb(15,23,42); color: rgb(255,255,255); padding: 8px; border: 1px solid rgb(51,65,85); text-align: left; }}
        @media print {{ .no-print {{ display: none !important; }} body {{ background: rgb(255,255,255); padding: 0; }} .page-box {{ box-shadow: none; }} }}
    </style>
</head>
<body>
    <div class="page-box">
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:3px solid rgb(118,185,0); padding-bottom:12px; margin-bottom:16px;">
            <div>
                <h2 style="margin:0; text-transform:uppercase;">BÁO CÁO KIỂM THỬ BÁN TỰ ĐỘNG, ẢNH CHỤP TỪNG BƯỚC & BỘ TIÊU CHUẨN QA</h2>
                <div style="font-size:12pt; color:rgb(71,85,105); margin-top:4px;">
                    👤 Người kiểm thử (Tester): <strong>{self.session_mgr.tester_name}</strong> •
                    Mã phiên: <code>{self.session_mgr.session_folder_name}</code> •
                    Điểm TB: <strong>{avg_sc}/100 ({avg_sc}%)</strong> •
                    🟢 ĐẠT: <strong>{pass_c}</strong> | 🟡 CẦN XEM LẠI: <strong>{rev_c}</strong> | 🔴 KHÔNG ĐẠT: <strong>{fail_c}</strong>
                </div>
            </div>
            <div class="no-print">
                <button onclick="window.print()" style="background:rgb(15,23,42); color:rgb(255,255,255); border:none; padding:8px 16px; border-radius:6px; font-weight:bold; cursor:pointer; font-family:'Times New Roman',serif;">
                    🖨 In Báo Cáo / Xuất PDF (Chuẩn A4 - Font Times New Roman)
                </button>
            </div>
        </div>

        <h3 style="margin:8px 0; text-transform:uppercase; font-size:13pt;">I. BỘ TIÊU CHUẨN ĐÁNH GIÁ TESTER (THANG 100 ĐIỂM) & PHÂN CẤP MỨC ĐỘ LỖI</h3>
        <table>
            <thead>
                <tr>
                    <th style="width:32%;">Tiêu Chí Đánh Giá</th>
                    <th style="width:18%; text-align:center;">Trọng Số Điểm</th>
                    <th style="width:50%;">Phương Pháp Kiểm Chứng Thực Tế</th>
                </tr>
            </thead>
            <tbody>{rubric_rows}</tbody>
        </table>

        <table>
            <thead>
                <tr>
                    <th style="width:32%;">Phân Cấp Mức Độ Lỗi (Severity Level)</th>
                    <th style="width:18%; text-align:center;">Xếp Loại Màu</th>
                    <th style="width:50%;">Ngưỡng Điểm & Tiêu Chí Xếp Loại</th>
                </tr>
            </thead>
            <tbody>{sev_rows}</tbody>
        </table>

        <h3 style="margin:14px 0 8px 0; text-transform:uppercase; font-size:13pt;">II. BẢNG KẾT QUẢ THỰC TẾ TRẢ VỀ SAU TỪNG BƯỚC & ẢNH CHỤP MÀN HÌNH ({total_c} KỊCH BẢN)</h3>
        <table>
            <thead>
                <tr>
                    <th style="width:7%;">Mã TC</th>
                    <th style="width:9%;">Phân Nhóm</th>
                    <th style="width:16%;">Tên Kịch Bản</th>
                    <th style="width:32%;">Kết Quả Thực Tế Sau Từng Bước & Log Độc Lập</th>
                    <th style="width:20%; text-align:center;">Ảnh Chụp Màn Hình (Bước 1 & Bước 2)</th>
                    <th style="width:10%;">Điểm & Cấp Lỗi</th>
                    <th style="width:6%; text-align:center;">Xếp Loại</th>
                </tr>
            </thead>
            <tbody>{rows_html}</tbody>
        </table>
    </div>
</body>
</html>"""

        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_doc)

        try:
            webbrowser.open(html_path)
        except Exception:
            pass
        messagebox.showinfo("Xuất Báo Cáo HTML Thành Công", f"Đã xuất báo cáo HTML (Font Times New Roman) kèm ảnh chụp màn hình từng bước tại:\n{html_path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = NividaXAutoTesterGUI(root)
    root.mainloop()
