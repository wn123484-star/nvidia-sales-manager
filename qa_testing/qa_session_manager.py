import os
import re
import time
import zlib
import struct
import shutil
import ctypes
import zipfile
import unicodedata
import webbrowser
import xml.sax.saxutils as saxutils
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSIONS_ROOT = os.path.join(BASE_DIR, "test_sessions")
ACTIVE_SESSIONS_DIR = os.path.join(SESSIONS_ROOT, "active_session")
ARCHIVE_SESSIONS_DIR = os.path.join(SESSIONS_ROOT, "archive_lich_su")

QA_RUBRIC_CRITERIA = [
    {
        "code": "CRIT_01_UI",
        "name": "Tiêu chí 1: Hiển thị Giao diện & Phản hồi Nút bấm (Visual UI)",
        "weight_pct": 30,
        "max_points": 30,
        "description": "Trang web mở đúng cấu trúc DOM, nút bấm tương tác hoạt động, có ảnh chụp màn hình trình duyệt xác nhận từng bước."
    },
    {
        "code": "CRIT_02_LOGIC",
        "name": "Tiêu chí 2: Logic Nghiệp vụ & Mã Phản hồi Server (API Logic)",
        "weight_pct": 40,
        "max_points": 40,
        "description": "Phản hồi đúng mã chuẩn HTTP (200/400/401/404), xử lý đúng công thức tính toán và ràng buộc nghiệp vụ."
    },
    {
        "code": "CRIT_03_DATA_SLA",
        "name": "Tiêu chí 3: Toàn vẹn Dữ liệu SQLite & Hiệu năng (DB & SLA)",
        "weight_pct": 30,
        "max_points": 30,
        "description": "Dữ liệu lưu chính xác vào SQLite, đồng bộ Log Server độc lập và độ trễ phản hồi đạt chuẩn."
    }
]

DEFECT_SEVERITY_LEVELS = {
    0: {
        "level": 0,
        "label": "Mức 0 - Không lỗi (Chuẩn 100%)",
        "verdict": "ĐẠT (PASS)",
        "color_bg": "rgb(220, 252, 231)",
        "color_fg": "rgb(22, 101, 52)",
        "criteria_desc": "Đạt 85% - 100% điểm tiêu chuẩn; giao diện hiển thị đúng và mã Server phản hồi chính xác."
    },
    1: {
        "level": 1,
        "label": "Lỗi Cấp 1 - Nhẹ (Minor / Cảnh báo UI hoặc Độ trễ)",
        "verdict": "CẦN XEM LẠI (REVIEW)",
        "color_bg": "rgb(254, 249, 195)",
        "color_fg": "rgb(161, 98, 7)",
        "criteria_desc": "Đạt 75% - 84% điểm; chức năng chạy đúng nhưng độ trễ cao hoặc người kiểm thử đánh dấu cần rà soát giao diện."
    },
    2: {
        "level": 2,
        "label": "Lỗi Cấp 2 - Trung bình (Major / Thiếu dữ liệu tiền điều kiện)",
        "verdict": "CẦN XEM LẠI (REVIEW)",
        "color_bg": "rgb(254, 240, 138)",
        "color_fg": "rgb(146, 64, 14)",
        "criteria_desc": "Đạt 60% - 74% điểm; nút bấm hoạt động nhưng thứ tự khởi tạo dữ liệu chưa khớp hoặc thiếu cảnh báo phụ."
    },
    3: {
        "level": 3,
        "label": "Lỗi Cấp 3 - Nghiêm trọng (Critical / Sai logic nghiệp vụ)",
        "verdict": "KHÔNG ĐẠT (FAIL)",
        "color_bg": "rgb(254, 226, 226)",
        "color_fg": "rgb(153, 27, 27)",
        "criteria_desc": "Đạt 30% - 59% điểm; sai lệch công thức tính tiền, không lưu vào SQLite hoặc trả sai mã HTTP."
    },
    4: {
        "level": 4,
        "label": "Lỗi Cấp 4 - Khẩn cấp (Blocker / Sập dịch vụ hoặc Mất kết nối)",
        "verdict": "KHÔNG ĐẠT (FAIL)",
        "color_bg": "rgb(254, 202, 202)",
        "color_fg": "rgb(127, 29, 29)",
        "criteria_desc": "Dưới 30% điểm; lỗi HTTP 500, sập luồng xử lý hoặc không kết nối được máy chủ Web."
    }
}

FONT_5X7 = {
    " ": [0, 0, 0, 0, 0, 0, 0],
    "A": [14, 17, 17, 31, 17, 17, 17],
    "B": [30, 17, 17, 30, 17, 17, 30],
    "C": [14, 17, 16, 16, 16, 17, 14],
    "D": [28, 18, 17, 17, 17, 18, 28],
    "E": [31, 16, 16, 30, 16, 16, 31],
    "F": [31, 16, 16, 30, 16, 16, 16],
    "G": [14, 17, 16, 23, 17, 17, 14],
    "H": [17, 17, 17, 31, 17, 17, 17],
    "I": [14, 4, 4, 4, 4, 4, 14],
    "J": [7, 2, 2, 2, 18, 18, 12],
    "K": [17, 18, 20, 24, 20, 18, 17],
    "L": [16, 16, 16, 16, 16, 16, 31],
    "M": [17, 27, 21, 21, 17, 17, 17],
    "N": [17, 25, 21, 19, 17, 17, 17],
    "O": [14, 17, 17, 17, 17, 17, 14],
    "P": [30, 17, 17, 30, 16, 16, 16],
    "Q": [14, 17, 17, 17, 21, 18, 13],
    "R": [30, 17, 17, 30, 20, 18, 17],
    "S": [15, 16, 16, 14, 1, 1, 30],
    "T": [31, 4, 4, 4, 4, 4, 4],
    "U": [17, 17, 17, 17, 17, 17, 14],
    "V": [17, 17, 17, 17, 17, 10, 4],
    "W": [17, 17, 17, 21, 21, 27, 17],
    "X": [17, 17, 10, 4, 10, 17, 17],
    "Y": [17, 17, 10, 4, 4, 4, 4],
    "Z": [31, 1, 2, 4, 8, 16, 31],
    "0": [14, 17, 19, 21, 25, 17, 14],
    "1": [4, 12, 4, 4, 4, 4, 14],
    "2": [14, 17, 1, 2, 4, 8, 31],
    "3": [30, 1, 1, 14, 1, 1, 30],
    "4": [2, 6, 10, 18, 31, 2, 2],
    "5": [31, 16, 30, 1, 1, 17, 14],
    "6": [6, 8, 16, 30, 17, 17, 14],
    "7": [31, 1, 2, 4, 8, 8, 8],
    "8": [14, 17, 17, 14, 17, 17, 14],
    "9": [14, 17, 17, 15, 1, 2, 12],
    "-": [0, 0, 0, 31, 0, 0, 0],
    "_": [0, 0, 0, 0, 0, 0, 31],
    ":": [0, 4, 4, 0, 4, 4, 0],
    ".": [0, 0, 0, 0, 0, 12, 12],
    "/": [1, 2, 4, 4, 8, 16, 0],
    "[": [14, 8, 8, 8, 8, 8, 14],
    "]": [14, 2, 2, 2, 2, 2, 14],
    "(": [2, 4, 8, 8, 8, 4, 2],
    ")": [8, 4, 2, 2, 2, 4, 8],
    "|": [4, 4, 4, 4, 4, 4, 4],
    "%": [25, 26, 4, 4, 8, 19, 19]
}


def strip_vietnamese_accents(text):
    s = str(text or "").strip()
    s = s.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def sanitize_name(text):
    no_accent = strip_vietnamese_accents(text)
    clean = re.sub(r"[^a-zA-Z0-9_\-]", "_", no_accent)
    return re.sub(r"_+", "_", clean).strip("_") or "Tester"


def resolve_visual_page_url(url):
    u = str(url or "").strip()
    base = "http://127.0.0.1:8000"
    if not u.startswith("http"):
        return f"{base}/services/home/index.html"
    if ".html" in u or "/receipt" in u:
        return u

    q_part = ""
    if "?" in u:
        q_part = "?" + u.split("?", 1)[1]

    if "/api/auth/register" in u:
        return f"{base}/services/auth/auth.html?tab=register"
    if "/api/auth" in u:
        return f"{base}/services/auth/auth.html"
    if "/api/settings/profile" in u or "/api/settings/wallet" in u:
        return f"{base}/services/settings/settings.html"
    if "/api/home/products" in u:
        return f"{base}/services/home/index.html{q_part}"
    if "/api/compare" in u:
        return f"{base}/services/compare/compare.html"
    if "/api/minigame/farm" in u:
        return f"{base}/services/minigame/farm.html"
    if "/api/minigame" in u:
        return f"{base}/services/minigame/minigame.html"
    if "/api/vouchers" in u:
        return f"{base}/services/vouchers_deals/vouchers.html"
    if "/api/seller/storefront/" in u:
        sid = u.split("/api/seller/storefront/", 1)[1].split("?")[0]
        return f"{base}/services/seller/store.html?seller_id={sid}"
    if "/api/products/" in u:
        pid = u.split("/api/products/", 1)[1].split("/")[0].split("?")[0]
        if pid.isdigit() and int(pid) < 900000:
            return f"{base}/services/product/product-detail.html?id={pid}"
        return f"{base}/services/seller/seller-dashboard.html"
    if "/api/seller" in u:
        return f"{base}/services/seller/seller-dashboard.html"
    if "/api/orders" in u:
        return f"{base}/services/cart_checkout/checkout.html"
    if "/api/tracking/lookup" in u:
        return f"{base}/services/order_tracking/tracking.html{q_part}"
    if "/api/tracking" in u:
        return f"{base}/services/order_tracking/tracking.html"
    if "/api/legal/clauses" in u:
        return f"{base}/services/legal/terms.html{q_part}"
    if "/api/legal" in u:
        return f"{base}/services/legal/terms.html"
    if "/api/admin-dispute" in u or "/api/settings/admin" in u or "/api/settings/json-file" in u:
        return f"{base}/services/admin_dispute/admin-center.html"
    return f"{base}/services/home/index.html"


def bring_browser_window_to_front():
    try:
        user32 = ctypes.windll.user32
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        found_hwnds = []
        browser_keywords = ("nivida", "chrome", "edge", "firefox", "brave", "cốc cốc", "127.0.0.1", "localhost")

        def enum_cb(hwnd, lparam):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buff = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buff, length + 1)
                    title = buff.value.lower()
                    if any(k in title for k in browser_keywords) and "công cụ kiểm thử" not in title:
                        found_hwnds.append(hwnd)
            return True

        user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
        if found_hwnds:
            target = found_hwnds[0]
            user32.keybd_event(0x12, 0, 0, 0)
            user32.ShowWindow(target, 9)
            user32.SetForegroundWindow(target)
            user32.keybd_event(0x12, 0, 2, 0)
            return True
    except Exception:
        pass
    return False


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", ctypes.c_uint32),
        ("biWidth", ctypes.c_int32),
        ("biHeight", ctypes.c_int32),
        ("biPlanes", ctypes.c_uint16),
        ("biBitCount", ctypes.c_uint16),
        ("biCompression", ctypes.c_uint32),
        ("biSizeImage", ctypes.c_uint32),
        ("biXPelsPerMeter", ctypes.c_int32),
        ("biYPelsPerMeter", ctypes.c_int32),
        ("biClrUsed", ctypes.c_uint32),
        ("biClrImportant", ctypes.c_uint32)
    ]


def capture_windows_screen_rgb(target_w=460, target_h=210):
    try:
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        sw = user32.GetSystemMetrics(0)
        sh = user32.GetSystemMetrics(1)
        if sw <= 0 or sh <= 0:
            sw, sh = 1366, 768

        hdc_screen = user32.GetDC(0)
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
        hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, target_w, target_h)
        old_obj = gdi32.SelectObject(hdc_mem, hbmp)

        gdi32.SetStretchBltMode(hdc_mem, 3)
        gdi32.StretchBlt(hdc_mem, 0, 0, target_w, target_h, hdc_screen, 0, 0, sw, sh, 0x00CC0020)

        bmi = BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.biWidth = target_w
        bmi.biHeight = -target_h
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        bmi.biCompression = 0

        buf_len = target_w * target_h * 4
        raw_bgra = ctypes.create_string_buffer(buf_len)
        gdi32.GetDIBits(hdc_mem, hbmp, 0, target_h, raw_bgra, ctypes.byref(bmi), 0)

        gdi32.SelectObject(hdc_mem, old_obj)
        gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(hdc_mem)
        user32.ReleaseDC(0, hdc_screen)

        raw_bytes = raw_bgra.raw
        rgb = bytearray(target_w * target_h * 3)
        j = 0
        for i in range(0, buf_len, 4):
            rgb[j] = raw_bytes[i + 2]
            rgb[j + 1] = raw_bytes[i + 1]
            rgb[j + 2] = raw_bytes[i]
            j += 3
        return rgb
    except Exception:
        fallback = bytearray(target_w * target_h * 3)
        for y in range(target_h):
            for x in range(target_w):
                idx = (y * target_w + x) * 3
                fallback[idx] = 20
                fallback[idx + 1] = 30 + (y % 40)
                fallback[idx + 2] = 48 + (x % 40)
        return fallback


def draw_rect_rgb(rgb_buf, img_w, img_h, x0, y0, x1, y1, color):
    r, g, b = color
    x0 = max(0, min(img_w, x0))
    x1 = max(0, min(img_w, x1))
    y0 = max(0, min(img_h, y0))
    y1 = max(0, min(img_h, y1))
    row_bytes = bytes((r, g, b)) * (x1 - x0)
    for y in range(y0, y1):
        start = (y * img_w + x0) * 3
        rgb_buf[start:start + len(row_bytes)] = row_bytes


def draw_bitmap_text_rgb(rgb_buf, img_w, img_h, x_start, y_start, text, color=(255, 255, 255), scale=1):
    clean = strip_vietnamese_accents(text).upper()
    cx = x_start
    r, g, b = color
    for ch in clean:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for row_idx in range(7):
            row_bits = glyph[row_idx]
            for col_idx in range(5):
                if (row_bits >> (4 - col_idx)) & 1:
                    for sy in range(scale):
                        for sx in range(scale):
                            px = cx + col_idx * scale + sx
                            py = y_start + row_idx * scale + sy
                            if 0 <= px < img_w and 0 <= py < img_h:
                                idx = (py * img_w + px) * 3
                                rgb_buf[idx] = r
                                rgb_buf[idx + 1] = g
                                rgb_buf[idx + 2] = b
        cx += 6 * scale
        if cx >= img_w - 6:
            break


def encode_rgb_to_png_bytes(width, height, rgb_bytes):
    raw_lines = bytearray()
    row_stride = width * 3
    for y in range(height):
        raw_lines.append(0)
        start = y * row_stride
        raw_lines.extend(rgb_bytes[start:start + row_stride])
    compressed = zlib.compress(bytes(raw_lines), level=6)

    def make_chunk(chunk_type, data):
        chunk = struct.pack(">I", len(data)) + chunk_type + data
        crc = zlib.crc32(chunk_type + data) & 0xffffffff
        return chunk + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + make_chunk(b"IHDR", ihdr)
        + make_chunk(b"IDAT", compressed)
        + make_chunk(b"IEND", b"")
    )


class QASessionManager:
    def __init__(self, tester_name="Nguyễn Hưng", mode="supervised"):
        self.tester_name = (tester_name or "Nguyễn Hưng").strip()
        self.clean_tester_slug = sanitize_name(self.tester_name)
        self.mode = mode
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_folder_name = f"Phien_{self.clean_tester_slug}_{self.session_id}"
        self.session_dir = ""
        self.screenshots_dir = ""
        self.independent_log_path = ""
        self.archived_count = 0
        self.last_opened_visual_url = ""
        self.gui_root = None
        self.init_session_directories()

    def init_session_directories(self):
        os.makedirs(ACTIVE_SESSIONS_DIR, exist_ok=True)
        os.makedirs(ARCHIVE_SESSIONS_DIR, exist_ok=True)

        existing_items = os.listdir(ACTIVE_SESSIONS_DIR)
        for item_name in existing_items:
            src_path = os.path.join(ACTIVE_SESSIONS_DIR, item_name)
            if os.path.isdir(src_path):
                dst_path = os.path.join(ARCHIVE_SESSIONS_DIR, item_name)
                if os.path.exists(dst_path):
                    dst_path = f"{dst_path}_{int(time.time())}"
                try:
                    shutil.move(src_path, dst_path)
                    self.archived_count += 1
                except Exception:
                    pass

        self.session_dir = os.path.join(ACTIVE_SESSIONS_DIR, self.session_folder_name)
        self.screenshots_dir = os.path.join(self.session_dir, "screenshots")
        os.makedirs(self.screenshots_dir, exist_ok=True)

        self.independent_log_path = os.path.join(self.session_dir, "independent_server_trace.log")
        with open(self.independent_log_path, "w", encoding="utf-8") as lf:
            lf.write("=== BAO CAO LOG DOC LAP (INDEPENDENT QA TRACE LOG) ===\n")
            lf.write(f"Nguoi kiem thu (Tester) : {self.tester_name} (Thu muc: {self.clean_tester_slug})\n")
            lf.write(f"Che do chay (Mode)      : {'Ban tu dong (Co giam sat tung buoc)' if self.mode == 'supervised' else 'Tu dong hoan toan'}\n")
            lf.write(f"Ma phien (Session ID)   : {self.session_folder_name}\n")
            lf.write(f"Thoi gian bat dau       : {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}\n")
            lf.write(f"So phien cu da luu tru  : {self.archived_count} phien (Da chuyen vao test_sessions/archive_lich_su/)\n")
            lf.write("=" * 78 + "\n\n")

    def write_independent_step_log(self, tc_id, step_num, step_title, url, status_code, elapsed_ms, visual_desc, code_resp, server_log_line):
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        entry = (
            f"[{ts}] [{tc_id} - BƯỚC {step_num}] {step_title}\n"
            f"  + URL / Endpoint     : {url}\n"
            f"  + Quan sát Giao diện : {visual_desc}\n"
            f"  + Mã phản hồi API    : HTTP {status_code} ({elapsed_ms} ms) -> {code_resp}\n"
            f"  + Dòng Log Server    : {server_log_line}\n"
            + ("-" * 74) + "\n"
        )
        try:
            with open(self.independent_log_path, "a", encoding="utf-8") as lf:
                lf.write(entry)
        except Exception:
            pass

    def capture_step_screenshot(self, tc_id, step_num, step_title, url, status_code, visual_summary, open_browser=False):
        filename = f"{tc_id}_Buoc_{step_num}.png"
        filepath = os.path.join(self.screenshots_dir, filename)
        rel_path = os.path.join("screenshots", filename)
        visual_page_url = resolve_visual_page_url(url)

        if open_browser:
            if visual_page_url != self.last_opened_visual_url:
                try:
                    webbrowser.open(visual_page_url, new=0, autoraise=True)
                    self.last_opened_visual_url = visual_page_url
                    time.sleep(0.75)
                except Exception:
                    pass
            else:
                time.sleep(0.2)
            bring_browser_window_to_front()
            time.sleep(0.15)

        if self.gui_root is not None and open_browser:
            try:
                self.gui_root.after(0, lambda: self.gui_root.attributes("-alpha", 0.02))
                time.sleep(0.12)
            except Exception:
                pass

        img_w, screen_h, total_h = 460, 210, 280
        screen_rgb = capture_windows_screen_rgb(img_w, screen_h)

        if self.gui_root is not None and open_browser:
            try:
                self.gui_root.after(0, lambda: self.gui_root.attributes("-alpha", 1.0))
            except Exception:
                pass

        canvas_rgb = bytearray(img_w * total_h * 3)

        header_bg = (22, 163, 74) if status_code in (200, 201, 400, 401, 404) else (220, 38, 38)
        draw_rect_rgb(canvas_rgb, img_w, total_h, 0, 0, img_w, 26, header_bg)
        draw_bitmap_text_rgb(
            canvas_rgb, img_w, total_h, 8, 9,
            f"[{tc_id} - BUOC {step_num}] HTTP {status_code} | TESTER: {self.clean_tester_slug}",
            color=(255, 255, 255), scale=1
        )

        start_mid = 26 * img_w * 3
        canvas_rgb[start_mid:start_mid + len(screen_rgb)] = screen_rgb

        draw_rect_rgb(canvas_rgb, img_w, total_h, 0, 236, img_w, total_h, (15, 23, 42))
        draw_bitmap_text_rgb(
            canvas_rgb, img_w, total_h, 8, 243,
            f"BUOC {step_num}: {str(step_title)[:64]}",
            color=(163, 230, 53), scale=1
        )
        draw_bitmap_text_rgb(
            canvas_rgb, img_w, total_h, 8, 255,
            f"TAB WEB: {str(visual_page_url)[:64]}",
            color=(56, 189, 248), scale=1
        )
        draw_bitmap_text_rgb(
            canvas_rgb, img_w, total_h, 8, 267,
            f"KQ: {str(visual_summary)[:68]}",
            color=(248, 250, 252), scale=1
        )

        png_bytes = encode_rgb_to_png_bytes(img_w, total_h, canvas_rgb)
        with open(filepath, "wb") as f:
            f.write(png_bytes)

        return filepath, rel_path


def evaluate_tc_score_and_severity(ui_ok, logic_ok, db_ok, elapsed_ms, tester_override=None):
    ui_pts = 30 if ui_ok else 10
    logic_pts = 40 if logic_ok else 0

    if not db_ok:
        db_pts = 10
    elif elapsed_ms <= 1500:
        db_pts = 30
    elif elapsed_ms <= 2800:
        db_pts = 22
    else:
        db_pts = 15

    total_pts = ui_pts + logic_pts + db_pts

    if tester_override == "review":
        total_pts = min(total_pts, 78)
        sev_level = 1 if total_pts >= 75 else 2
    elif tester_override == "fail":
        total_pts = min(total_pts, 45)
        sev_level = 3
    elif tester_override == "pass":
        total_pts = max(total_pts, 95)
        sev_level = 0
    else:
        if total_pts >= 85:
            sev_level = 0
        elif total_pts >= 75:
            sev_level = 1
        elif total_pts >= 60:
            sev_level = 2
        elif total_pts >= 30:
            sev_level = 3
        else:
            sev_level = 4

    sev_info = DEFECT_SEVERITY_LEVELS[sev_level]
    return {
        "score": total_pts,
        "percent_str": f"{total_pts}/100 ({total_pts}%)",
        "ui_pts": ui_pts,
        "logic_pts": logic_pts,
        "db_pts": db_pts,
        "severity_level": sev_level,
        "severity_label": sev_info["label"],
        "verdict": sev_info["verdict"],
        "color_bg": sev_info["color_bg"],
        "color_fg": sev_info["color_fg"]
    }


def build_native_xlsx_file(filepath, session_mgr, results):
    def col_letter(idx):
        letters = ""
        while idx > 0:
            idx, rem = divmod(idx - 1, 26)
            letters = chr(65 + rem) + letters
        return letters

    def make_cell(col_idx, row_idx, val, style_id=0):
        ref = f"{col_letter(col_idx)}{row_idx}"
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return f'<c r="{ref}" s="{style_id}"><v>{val}</v></c>'
        esc = saxutils.escape(str(val or ""))
        return f'<c r="{ref}" s="{style_id}" t="inlineStr"><is><t>{esc}</t></is></c>'

    rows_xml_s1 = []
    title_str = f"BAO CAO KIEM THU BAN TU DONG & CHAM DIEM QA - TESTER: {session_mgr.tester_name.upper()} ({session_mgr.session_folder_name})"
    rows_xml_s1.append(f'<row r="1" ht="26" customHeight="1">{make_cell(1, 1, title_str, 1)}</row>')

    headers_s1 = [
        "Mã TC", "Phân Nhóm", "Tên Kịch Bản & Nút Bấm Kiểm Thử",
        "Kết Quả Thực Tế Bước 1 (Giao Diện & Nút Bấm)",
        "Kết Quả Thực Tế Bước 2 (API & Đối Chiếu SQLite)",
        "Tệp Ảnh Chụp (Bước 1 & Bước 2)",
        "Điểm Tiêu Chuẩn (/100)", "Phân Cấp Lỗi", "Xếp Loại", "Độ Trễ (ms)", "Bản Ghi Log Độc Lập"
    ]
    h_cells = "".join(make_cell(i, 2, h, 1) for i, h in enumerate(headers_s1, start=1))
    rows_xml_s1.append(f'<row r="2" ht="24" customHeight="1">{h_cells}</row>')

    for idx_r, r in enumerate(results, start=3):
        st_id = 2
        if r["verdict"] == "CẦN XEM LẠI (REVIEW)":
            st_id = 3
        elif r["verdict"] == "KHÔNG ĐẠT (FAIL)":
            st_id = 4

        cells = [
            make_cell(1, idx_r, r["tc_id"], st_id),
            make_cell(2, idx_r, r["group_type"], st_id),
            make_cell(3, idx_r, r["title"], st_id),
            make_cell(4, idx_r, r["step1_actual"], st_id),
            make_cell(5, idx_r, r["step2_actual"], st_id),
            make_cell(6, idx_r, r["screenshots_label"], st_id),
            make_cell(7, idx_r, r["score"], st_id),
            make_cell(8, idx_r, r["severity_label"], st_id),
            make_cell(9, idx_r, r["verdict"], st_id),
            make_cell(10, idx_r, r["elapsed_ms"], st_id),
            make_cell(11, idx_r, " | ".join(r["server_logs"]), st_id)
        ]
        rows_xml_s1.append(f'<row r="{idx_r}" ht="36" customHeight="1">{"".join(cells)}</row>')

    sheet1_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
    <cols>
        <col min="1" max="1" width="14" customWidth="1"/>
        <col min="2" max="2" width="15" customWidth="1"/>
        <col min="3" max="3" width="34" customWidth="1"/>
        <col min="4" max="4" width="44" customWidth="1"/>
        <col min="5" max="5" width="46" customWidth="1"/>
        <col min="6" max="6" width="32" customWidth="1"/>
        <col min="7" max="7" width="16" customWidth="1"/>
        <col min="8" max="8" width="34" customWidth="1"/>
        <col min="9" max="9" width="18" customWidth="1"/>
        <col min="10" max="10" width="12" customWidth="1"/>
        <col min="11" max="11" width="55" customWidth="1"/>
    </cols>
    <sheetData>{"".join(rows_xml_s1)}</sheetData>
</worksheet>"""

    rows_xml_s2 = []
    rows_xml_s2.append(f'<row r="1" ht="24" customHeight="1">{make_cell(1, 1, "I. BO TIEU CHUAN CHAM DIEM TESTER (THANG 100 DIEM)", 1)}{make_cell(2, 1, "TRONG SO", 1)}{make_cell(3, 1, "PHUONG PHAP KIEM CHUNG", 1)}</row>')
    r_idx = 2
    for c in QA_RUBRIC_CRITERIA:
        weight_text = str(c["weight_pct"]) + "% (" + str(c["max_points"]) + " diem)"
        rows_xml_s2.append(
            f'<row r="{r_idx}" ht="22" customHeight="1">'
            f'{make_cell(1, r_idx, c["name"], 0)}'
            f'{make_cell(2, r_idx, weight_text, 0)}'
            f'{make_cell(3, r_idx, c["description"], 0)}'
            f'</row>'
        )
        r_idx += 1

    r_idx += 1
    rows_xml_s2.append(f'<row r="{r_idx}" ht="24" customHeight="1">{make_cell(1, r_idx, "II. BANG PHAN CAP MUC DO LOI (SEVERITY 0 -> 4)", 1)}{make_cell(2, r_idx, "XEP LOAI", 1)}{make_cell(3, r_idx, "TIEU CHI DANH GIA", 1)}</row>')
    r_idx += 1
    for lv, info in DEFECT_SEVERITY_LEVELS.items():
        st_lv = 2 if lv == 0 else (3 if lv in (1, 2) else 4)
        rows_xml_s2.append(
            f'<row r="{r_idx}" ht="22" customHeight="1">'
            f'{make_cell(1, r_idx, info["label"], st_lv)}'
            f'{make_cell(2, r_idx, info["verdict"], st_lv)}'
            f'{make_cell(3, r_idx, info["criteria_desc"], st_lv)}'
            f'</row>'
        )
        r_idx += 1

    sheet2_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
    <cols>
        <col min="1" max="1" width="46" customWidth="1"/>
        <col min="2" max="2" width="24" customWidth="1"/>
        <col min="3" max="3" width="75" customWidth="1"/>
    </cols>
    <sheetData>{"".join(rows_xml_s2)}</sheetData>
</worksheet>"""

    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
    <fonts count="3">
        <font><sz val="11"/><color rgb="FF0F172A"/><name val="Times New Roman"/></font>
        <font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Times New Roman"/></font>
        <font><b/><sz val="11"/><color rgb="FF0F172A"/><name val="Times New Roman"/></font>
    </fonts>
    <fills count="6">
        <fill><patternFill patternType="none"/></fill>
        <fill><patternFill patternType="gray125"/></fill>
        <fill><patternFill patternType="solid"><fgColor rgb="FF0F172A"/></patternFill></fill>
        <fill><patternFill patternType="solid"><fgColor rgb="FFDCFCE7"/></patternFill></fill>
        <fill><patternFill patternType="solid"><fgColor rgb="FFFEF08A"/></patternFill></fill>
        <fill><patternFill patternType="solid"><fgColor rgb="FFFEE2E2"/></patternFill></fill>
    </fills>
    <borders count="2">
        <border><left/><right/><top/><bottom/><diagonal/></border>
        <border>
            <left style="thin"><color rgb="FF64748B"/></left>
            <right style="thin"><color rgb="FF64748B"/></right>
            <top style="thin"><color rgb="FF64748B"/></top>
            <bottom style="thin"><color rgb="FF64748B"/></bottom>
            <diagonal/>
        </border>
    </borders>
    <cellStyleXfs count="1">
        <xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>
    </cellStyleXfs>
    <cellXfs count="5">
        <xf numFmtId="0" fontId="0" fillId="0" borderId="1" applyBorder="1"><alignment vertical="center" wrapText="1"/></xf>
        <xf numFmtId="0" fontId="1" fillId="2" borderId="1" applyFont="1" applyFill="1" applyBorder="1"><alignment vertical="center" wrapText="1"/></xf>
        <xf numFmtId="0" fontId="2" fillId="3" borderId="1" applyFont="1" applyFill="1" applyBorder="1"><alignment vertical="center" wrapText="1"/></xf>
        <xf numFmtId="0" fontId="2" fillId="4" borderId="1" applyFont="1" applyFill="1" applyBorder="1"><alignment vertical="center" wrapText="1"/></xf>
        <xf numFmtId="0" fontId="2" fillId="5" borderId="1" applyFont="1" applyFill="1" applyBorder="1"><alignment vertical="center" wrapText="1"/></xf>
    </cellXfs>
</styleSheet>"""

    workbook_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
    <sheets>
        <sheet name="1_Ket_Qua_40_TC" sheetId="1" r:id="rId1"/>
        <sheet name="2_Bo_Tieu_Chuan_QA" sheetId="2" r:id="rId2"/>
    </sheets>
</workbook>"""

    wb_rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
    <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
    <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>
    <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

    root_rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
    <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

    content_types_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
    <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
    <Default Extension="xml" ContentType="application/xml"/>
    <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
    <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
    <Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
    <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>"""

    with zipfile.ZipFile(filepath, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet1_xml)
        zf.writestr("xl/worksheets/sheet2.xml", sheet2_xml)
