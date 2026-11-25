# -*- coding: utf-8 -*-
import builtins
import hashlib
import io
import json
import math
import os
import random
import re
import secrets
import shutil
import sqlite3
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
import flask
from flask import Flask, Response, current_app, jsonify, redirect, request, send_file, send_from_directory, session
from database.multi_db_manager import (
    SERVICE_DB_SPECS,
    get_federated_db,
    get_isolated_service_db,
    get_multi_db_topology_snapshot,
    get_service_db_path,
)
from microservices.event_bus import publish_domain_event

builtins.current_app = current_app
builtins.Response = Response

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_JSON_DIR = os.path.join(BASE_DIR, "data_json")
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_DIR, "microservices", "00_gateway_federation.db")
ADMIN_STATE_FILE = os.path.join(DB_DIR, "admin_data_control_state.json")


def _get_direct_sqlite_conn(service_id: str = None):
    """Multi-DB Microservice connection factory (federated by default, isolated if service_id given)."""
    if service_id:
        return get_isolated_service_db(service_id)
    return get_federated_db()


def _load_admin_control_state():
    os.makedirs(DB_DIR, exist_ok=True)
    if os.path.isfile(ADMIN_STATE_FILE):
        try:
            with open(ADMIN_STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"manual_wipe_mode": False, "events_empty_allowed": True, "initial_v80_seeded": False}


def _save_admin_control_state(state_dict):
    os.makedirs(DB_DIR, exist_ok=True)
    try:
        with open(ADMIN_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state_dict, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


ICONS_ROOT_DIR = os.path.join(BASE_DIR, "assets", "icons")


ICON_SETS_MANIFEST_PATH = os.path.join(ICONS_ROOT_DIR, "icon_sets_manifest.json")


ICON_SLOTS_SCHEMA = [
    {"slot_key": "brand_logo", "title": "1. Logo Thương Hiệu & Favicon Thanh Tab", "group": "Thương Hiệu & Điều Hướng", "target_hint": "Góc trên trái Header & Tab trình duyệt"},
    {"slot_key": "nav_voucher", "title": "2. Icon Kho Siêu Voucher", "group": "Thương Hiệu & Điều Hướng", "target_hint": "Thanh menu trên cùng & Trang Voucher"},
    {"slot_key": "nav_farm", "title": "3. Icon Nông Trại Cây & Vòng Quay", "group": "Thương Hiệu & Điều Hướng", "target_hint": "Thanh menu trên cùng & Minigame"},
    {"slot_key": "nav_bank", "title": "4. Icon Ngân Hàng Số Nexora Pay", "group": "Thương Hiệu & Điều Hướng", "target_hint": "Nút Bank & Ví thanh toán QR"},
    {"slot_key": "nav_ai_cat", "title": "5. Icon Trợ Lý Mèo AI & Tòa Án", "group": "Thương Hiệu & Điều Hướng", "target_hint": "Nút Mèo AI góc dưới & Phòng xử án"},
    {"slot_key": "cat_gpu", "title": "6. Ngành Card Đồ Họa (GPU) & Màn Hình", "group": "9 Danh Mục & Đại Diện Sản Phẩm", "target_hint": "Thanh danh mục & SP thiếu ảnh nhóm GPU"},
    {"slot_key": "cat_cpu", "title": "7. Ngành Vi Xử Lý (CPU) & Laptop", "group": "9 Danh Mục & Đại Diện Sản Phẩm", "target_hint": "Thanh danh mục & SP thiếu ảnh nhóm CPU"},
    {"slot_key": "cat_mainboard", "title": "8. Ngành Mainboard, Nguồn & Tản Nhiệt", "group": "9 Danh Mục & Đại Diện Sản Phẩm", "target_hint": "Thanh danh mục & SP thiếu ảnh nhóm Mainboard"},
    {"slot_key": "cat_ram", "title": "9. Ngành RAM DDR5 & SSD NVMe", "group": "9 Danh Mục & Đại Diện Sản Phẩm", "target_hint": "Thanh danh mục & SP thiếu ảnh nhóm RAM/SSD"},
    {"slot_key": "cat_keyboard", "title": "10. Ngành Bàn Phím Cơ & Chuột Esport", "group": "9 Danh Mục & Đại Diện Sản Phẩm", "target_hint": "Thanh danh mục & SP thiếu ảnh nhóm Gear"},
    {"slot_key": "cat_headphones", "title": "11. Ngành Tai Nghe, Loa & Streaming", "group": "9 Danh Mục & Đại Diện Sản Phẩm", "target_hint": "Thanh danh mục & SP thiếu ảnh nhóm Audio"},
    {"slot_key": "cat_home_living", "title": "12. Ngành Đèn Góc Setup & Gia Dụng", "group": "9 Danh Mục & Đại Diện Sản Phẩm", "target_hint": "Thanh danh mục & SP thiếu ảnh nhóm Đời sống"},
    {"slot_key": "cat_health_care", "title": "13. Ngành Đồng Hồ GPS & Sức Khỏe", "group": "9 Danh Mục & Đại Diện Sản Phẩm", "target_hint": "Thanh danh mục & SP thiếu ảnh nhóm Sức khỏe"},
    {"slot_key": "cat_fashion", "title": "14. Ngành Balo Laptop & Sạc USB-C", "group": "9 Danh Mục & Đại Diện Sản Phẩm", "target_hint": "Thanh danh mục & SP thiếu ảnh nhóm Phụ kiện"}
]


def _ensure_icon_sets_directories_and_manifest():
    import shutil
    for sub in ("default", "set_1", "set_2", "set_3"):
        sub_dir = os.path.join(ICONS_ROOT_DIR, sub)
        os.makedirs(sub_dir, exist_ok=True)
        # Tự động dọn sạch mọi tệp ảnh test 1x1 (< 100 bytes) nếu có
        try:
            for fn in os.listdir(sub_dir):
                fp = os.path.join(sub_dir, fn)
                if os.path.isfile(fp) and fn != "brand_logo.png" and os.path.getsize(fp) <= 100:
                    os.remove(fp)
        except Exception:
            pass

    main_icon = os.path.join(ICONS_ROOT_DIR, "icon.png")
    default_backup = os.path.join(ICONS_ROOT_DIR, "default", "brand_logo.png")
    root_backup = os.path.join(ICONS_ROOT_DIR, "icon_nvidia_default.png")
    if os.path.isfile(main_icon):
        if not os.path.isfile(root_backup):
            try:
                shutil.copy2(main_icon, root_backup)
            except Exception:
                pass
        if not os.path.isfile(default_backup):
            try:
                shutil.copy2(root_backup if os.path.isfile(root_backup) else main_icon, default_backup)
            except Exception:
                pass

    default_manifest = {
        "active_set": "default",
        "use_category_icons_for_products": False,
        "updated_at": int(time.time() * 1000),
        "sets": {
            "default": {"name": "Bộ Mặc Định (Hệ Thống)", "slots": {}},
            "set_1": {"name": "Bộ Icon Số 1 (Tùy Chỉnh 1)", "slots": {}},
            "set_2": {"name": "Bộ Icon Số 2 (Tùy Chỉnh 2)", "slots": {}},
            "set_3": {"name": "Bộ Icon Số 3 (Tùy Chỉnh 3)", "slots": {}}
        }
    }

    if os.path.isfile(ICON_SETS_MANIFEST_PATH):
        try:
            with open(ICON_SETS_MANIFEST_PATH, "r", encoding="utf-8") as rf:
                loaded = json.load(rf)
            if isinstance(loaded, dict) and "sets" in loaded:
                dirty = False
                for k in ("default", "set_1", "set_2", "set_3"):
                    loaded["sets"].setdefault(k, default_manifest["sets"][k])
                    loaded["sets"][k].setdefault("slots", {})
                    slots_dict = dict(loaded["sets"][k]["slots"])
                    for sk, rel_p in list(slots_dict.items()):
                        abs_p = os.path.join(ICONS_ROOT_DIR, str(rel_p).replace("/", os.sep))
                        if not os.path.isfile(abs_p) or os.path.getsize(abs_p) <= 100:
                            loaded["sets"][k]["slots"].pop(sk, None)
                            dirty = True
                loaded.setdefault("active_set", "default")
                loaded.setdefault("use_category_icons_for_products", False)
                loaded.setdefault("updated_at", int(time.time() * 1000))
                if dirty:
                    _save_icon_sets_manifest(loaded)
                return loaded
        except Exception:
            pass

    try:
        with open(ICON_SETS_MANIFEST_PATH, "w", encoding="utf-8") as wf:
            json.dump(default_manifest, wf, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return default_manifest


def _save_icon_sets_manifest(manifest_data):
    os.makedirs(ICONS_ROOT_DIR, exist_ok=True)
    if isinstance(manifest_data, dict):
        manifest_data["updated_at"] = int(time.time() * 1000)
    try:
        with open(ICON_SETS_MANIFEST_PATH, "w", encoding="utf-8") as wf:
            json.dump(manifest_data, wf, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _resolve_slot_custom_file_path(set_id, slot_key, manifest=None):
    if manifest is None:
        manifest = _ensure_icon_sets_directories_and_manifest()
    if set_id not in ("set_1", "set_2", "set_3", "default"):
        set_id = manifest.get("active_set") or "default"

    # 1. Kiểm tra trong bộ đang chọn (VD: set_1, set_2, set_3)
    slot_rel = ((manifest.get("sets") or {}).get(set_id) or {}).get("slots", {}).get(slot_key)
    if slot_rel:
        abs_p = os.path.join(ICONS_ROOT_DIR, slot_rel.replace("/", os.sep))
        if os.path.isfile(abs_p):
            return abs_p, f"/assets/icons/{slot_rel}", False

    # 2. Nếu không có trong bộ đang chọn -> Fallback về bộ default nếu default có file vật lý
    def_rel = ((manifest.get("sets") or {}).get("default") or {}).get("slots", {}).get(slot_key)
    if def_rel:
        abs_def = os.path.join(ICONS_ROOT_DIR, def_rel.replace("/", os.sep))
        if os.path.isfile(abs_def):
            return abs_def, f"/assets/icons/{def_rel}", True

    if slot_key == "brand_logo":
        def_logo = os.path.join(ICONS_ROOT_DIR, "default", "brand_logo.png")
        if os.path.isfile(def_logo):
            return def_logo, "/assets/icons/default/brand_logo.png", True
        root_logo = os.path.join(ICONS_ROOT_DIR, "icon.png")
        if os.path.isfile(root_logo):
            return root_logo, "/assets/icons/icon.png", True

    return None, f"/api/settings/slot-icon/{slot_key}?set={set_id}&fallback=1", True


def _build_default_slot_svg_xml(slot_key):
    """
    Sinh Icon Vector SVG Mặc định sắc nét cho từng vị trí (khi vị trí đó trong Bộ 1, 2, 3 chưa nạp ảnh riêng)
    """
    slot_configs = {
        "brand_logo": ("#059669", "NX", "NEXORA"),
        "nav_voucher": ("#f43f5e", "🎟️", "VOUCHER"),
        "nav_farm": ("#10b981", "🌱", "NÔNG TRẠI"),
        "nav_bank": ("#eab308", "💳", "NEXORA PAY"),
        "nav_ai_cat": ("#a855f7", "🐾", "MÈO AI"),
        "cat_gpu": ("#059669", "GPU", "CARD ĐỒ HỌA"),
        "cat_cpu": ("#0ea5e9", "CPU", "VI XỬ LÝ"),
        "cat_mainboard": ("#38bdf8", "MB", "MAINBOARD"),
        "cat_ram": ("#10b981", "SSD", "RAM &amp; NVME"),
        "cat_keyboard": ("#f59e0b", "GEAR", "PHÍM &amp; CHUỘT"),
        "cat_headphones": ("#ec4899", "ANC", "TAI NGHE"),
        "cat_home_living": ("#eab308", "HOME", "ĐÈN &amp; SETUP"),
        "cat_health_care": ("#14b8a6", "FIT", "SỨC KHỎE"),
        "cat_fashion": ("#6366f1", "BAG", "BALO &amp; SẠC")
    }
    accent, center_txt, sub_txt = slot_configs.get(slot_key, ("#059669", "NX", "NEXORA"))

    # Vẽ biểu tượng đồ họa riêng cho từng slot
    if slot_key == "cat_gpu":
        graphic = f'<rect x="14" y="22" width="72" height="40" rx="6" fill="#0f172a" stroke="{accent}" stroke-width="3"/><circle cx="34" cy="42" r="11" fill="#1e293b" stroke="{accent}" stroke-width="2.5"/><circle cx="66" cy="42" r="11" fill="#1e293b" stroke="{accent}" stroke-width="2.5"/>'
    elif slot_key == "cat_cpu":
        graphic = f'<rect x="26" y="18" width="48" height="48" rx="6" fill="#0f172a" stroke="{accent}" stroke-width="3"/><rect x="36" y="28" width="28" height="28" rx="3" fill="#1e293b" stroke="#76b900" stroke-width="2"/>'
    elif slot_key == "cat_mainboard":
        graphic = f'<rect x="20" y="16" width="60" height="52" rx="6" fill="#0f172a" stroke="{accent}" stroke-width="3"/><rect x="28" y="24" width="20" height="20" rx="3" fill="#1e293b" stroke="#76b900" stroke-width="2"/><line x1="56" y1="24" x2="56" y2="58" stroke="{accent}" stroke-width="3"/><line x1="66" y1="24" x2="66" y2="58" stroke="#76b900" stroke-width="3"/>'
    elif slot_key == "cat_ram":
        graphic = f'<rect x="14" y="26" width="72" height="28" rx="5" fill="#0f172a" stroke="{accent}" stroke-width="3"/><rect x="22" y="33" width="12" height="14" fill="{accent}"/><rect x="44" y="33" width="12" height="14" fill="{accent}"/><rect x="66" y="33" width="12" height="14" fill="#76b900"/>'
    elif slot_key == "cat_keyboard":
        graphic = f'<rect x="12" y="24" width="52" height="36" rx="5" fill="#0f172a" stroke="{accent}" stroke-width="3"/><rect x="70" y="24" width="18" height="36" rx="9" fill="#0f172a" stroke="#76b900" stroke-width="3"/>'
    elif slot_key == "cat_headphones":
        graphic = f'<path d="M26 48 V36 A24 24 0 0 1 74 36 V48" fill="none" stroke="{accent}" stroke-width="5"/><rect x="18" y="42" width="14" height="22" rx="6" fill="#76b900"/><rect x="68" y="42" width="14" height="22" rx="6" fill="#76b900"/>'
    elif slot_key == "cat_home_living":
        graphic = f'<path d="M30 22 L70 22 L62 38 L38 38 Z" fill="#0f172a" stroke="{accent}" stroke-width="3"/><line x1="50" y1="38" x2="50" y2="62" stroke="#94a3b8" stroke-width="4"/><rect x="34" y="60" width="32" height="6" rx="3" fill="#76b900"/>'
    elif slot_key == "cat_health_care":
        graphic = f'<circle cx="50" cy="40" r="22" fill="#0f172a" stroke="{accent}" stroke-width="3.5"/><polyline points="34,40 44,40 48,28 54,50 60,36 68,36" fill="none" stroke="#76b900" stroke-width="3"/>'
    elif slot_key == "cat_fashion":
        graphic = f'<rect x="26" y="22" width="48" height="44" rx="10" fill="#0f172a" stroke="{accent}" stroke-width="3"/><rect x="34" y="40" width="32" height="18" rx="4" fill="#1e293b" stroke="#76b900" stroke-width="2"/>'
    else:
        graphic = f'<rect x="20" y="16" width="60" height="48" rx="12" fill="#0f172a" stroke="{accent}" stroke-width="3"/><text x="50" y="47" text-anchor="middle" fill="{accent}" font-family="Arial,sans-serif" font-weight="900" font-size="20">{center_txt}</text>'

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100%" height="100%">
        <rect width="100" height="100" rx="20" fill="#0b1120" stroke="{accent}" stroke-width="2.5" stroke-opacity="0.65"/>
        {graphic}
        <text x="50" y="88" text-anchor="middle" fill="#e2e8f0" font-family="Arial,sans-serif" font-weight="800" font-size="10.5">{sub_txt}</text>
    </svg>"""


_REALTIME_PAYMENT_TRACKER = {
    "last_paid_ts": 0.0,
    "last_tx_id": "",
    "last_amount": 0.0,
    "last_order_id": "",
    "last_user_id": 1,
    "paid_tokens": {}
}


def _execute_guaranteed_wallet_or_qr_transaction(orig_view_func, is_qr_endpoint=False):
    if request.method == "GET" and (request.args.get("poll") == "1" or request.args.get("check_status") == "1"):
        req_token = (request.args.get("token") or request.args.get("qr_token") or "").strip().upper()
        is_paid = bool(req_token and req_token in _REALTIME_PAYMENT_TRACKER["paid_tokens"])
        return jsonify({
            "ok": True,
            "paid": is_paid,
            "status": "APPROVED" if is_paid else "WAITING",
            "transaction_status": "SUCCESS" if is_paid else "PENDING",
            "last_paid_ts": _REALTIME_PAYMENT_TRACKER["last_paid_ts"] if is_paid else 0,
            "tx_id": _REALTIME_PAYMENT_TRACKER["last_tx_id"] if is_paid else "",
            "amount": _REALTIME_PAYMENT_TRACKER["last_amount"] if is_paid else 0,
            "order_id": _REALTIME_PAYMENT_TRACKER["last_order_id"] if is_paid else "",
            "auto_redirect": is_paid,
            "next_step_url": "/services/order_tracking/tracking.html"
        }), 200

    if orig_view_func is not None:
        rv = orig_view_func()
        if isinstance(rv, tuple):
            orig_resp = rv[0]
            orig_status = int(rv[1]) if len(rv) > 1 else 200
        else:
            orig_resp = rv
            orig_status = getattr(rv, "status_code", 200)

        if orig_status >= 400:
            return orig_resp, orig_status

        orig_json = orig_resp.get_json(silent=True) if hasattr(orig_resp, "get_json") else None
        if isinstance(orig_json, dict) and orig_json.get("ok") is False:
            return orig_resp, orig_status

        if request.method == "POST" and isinstance(orig_json, dict) and orig_json.get("ok") is True:
            data = request.get_json(silent=True) or {}
            qr_token = str(data.get("token") or data.get("qr_token") or data.get("order_ref") or "").strip().upper()
            if qr_token and (is_qr_endpoint or orig_json.get("transfer_status") == "SUCCESS" or orig_json.get("status") == "PAID"):
                _REALTIME_PAYMENT_TRACKER["last_paid_ts"] = time.time()
                _REALTIME_PAYMENT_TRACKER["last_tx_id"] = orig_json.get("tx_code") or orig_json.get("tx_id") or ""
                _REALTIME_PAYMENT_TRACKER["last_amount"] = float(orig_json.get("paid_amount") or data.get("amount") or 0)
                _REALTIME_PAYMENT_TRACKER["last_order_id"] = str(orig_json.get("order_id") or "")
                _REALTIME_PAYMENT_TRACKER["paid_tokens"][qr_token] = time.time()

        return orig_resp, orig_status

    return jsonify({"ok": True}), 200


_RUNTIME_SERVER_LOG_BUFFER = []


def _append_structured_server_log(method, path, status_code, elapsed_ms, note="", is_bot=False):
    ts_str = time.strftime("%d/%b/%Y %H:%M:%S")
    lvl = "ERROR" if int(status_code) >= 400 or "ERR" in note or "LỖI" in note.upper() else ("BOT" if is_bot else "INFO")
    raw_line = f"[{ts_str}] [{lvl}] {method} {path} -> HTTP {status_code} ({elapsed_ms} ms) {('• ' + note) if note else ''}"
    entry = {
        "id": len(_RUNTIME_SERVER_LOG_BUFFER) + 1,
        "timestamp": ts_str,
        "level": lvl,
        "method": method,
        "path": path,
        "status_code": int(status_code),
        "elapsed_ms": elapsed_ms,
        "note": note,
        "is_error": (lvl == "ERROR"),
        "is_bot": bool(is_bot),
        "raw_line": raw_line
    }
    _RUNTIME_SERVER_LOG_BUFFER.append(entry)
    if len(_RUNTIME_SERVER_LOG_BUFFER) > 500:
        del _RUNTIME_SERVER_LOG_BUFFER[:150]
