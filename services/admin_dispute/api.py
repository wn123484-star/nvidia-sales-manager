import os
import json
import urllib.request
import urllib.error
from flask import Blueprint, request, jsonify
from database.db_manager import get_db, query_db, execute_db
from services.minigame.api import FARM_CROPS
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time

bp = Blueprint("admin_dispute_service", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_JSON_DIR = os.path.join(BASE_DIR, "data_json")

STANDARD_DISPUTE_WORKFLOWS = [
    {
        "workflow_code": "SOP_01_BOM_HANG",
        "title": "Quy Trình 1: Xử Lý Bom Hàng / Từ Chối Nhận Hàng COD Không Lý Do",
        "scenario_group": "Bom hàng (COD Refusal)",
        "trigger_condition": "Khách đặt COD nhưng bưu tá gọi quá 3 lần không nghe máy hoặc tự ý từ chối nhận hàng khi kiện hàng nguyên vẹn.",
        "escrow_rule": "Trích Quỹ Bảo Hiểm Vận Chuyển hỗ trợ 100% phí hoàn kho 2 chiều cho Shop; tạm khóa phương thức COD của tài khoản vi phạm từ lần thứ 2.",
        "resolution_steps": "Bước 1: Ghi nhận log 3 cuộc gọi nhỡ/từ chối từ đơn vị vận chuyển -> Bước 2: Hoàn hàng nguyên trạng về kho Shop -> Bước 3: Trừ điểm tín nhiệm người mua & yêu cầu thanh toán trước ở đơn sau.",
        "legal_ref": "Điều 14 (Nghĩa vụ Nhận hàng) & Chuẩn ACM 1.4 (Công bằng Bảo vệ Người Bán)",
        "sla_hours": 12
    },
    {
        "workflow_code": "SOP_02_TRA_HANG",
        "title": "Quy Trình 2: Trả Hàng & Hoàn Xu Do Lỗi Kỹ Thuật Hoặc Vỡ Hỏng Vận Chuyển",
        "scenario_group": "Trả hàng & Hoàn tiền (Return & Refund)",
        "trigger_condition": "Sản phẩm phát sinh lỗi kỹ thuật hoặc móp vỡ (>= 30%) trong vòng 7 ngày kể từ khi nhận hàng, có video đồng kiểm/mở hộp.",
        "escrow_rule": "Tạm giữ khoản tiền thanh toán; hoàn trả 100% Xu + khôi phục mã Voucher vào Ví người mua ngay khi xác nhận hàng lỗi trả về.",
        "resolution_steps": "Bước 1: Khách gửi yêu cầu kèm Video mở hộp -> Bước 2: Đóng băng khoản thanh toán -> Bước 3: Thu hồi hàng lỗi miễn phí ship -> Bước 4: Hoàn 100% Xu về Ví người mua.",
        "legal_ref": "Điều 13 (Bảo vệ Thanh toán) & Chuẩn IEEE 3 (Bảo vệ Người tiêu dùng)",
        "sla_hours": 24
    },
    {
        "workflow_code": "SOP_03_SAI_MAU",
        "title": "Quy Trình 3: Giao Sai Mẫu Mã / Thiếu Định Lượng (Chiếc, Cái, Set, Bộ, Hộp)",
        "scenario_group": "Giao sai mẫu / Thiếu phụ kiện Set",
        "trigger_condition": "Khách đặt đơn vị tính 'Set / Bộ / Combo' nhưng Shop chỉ giao lẻ 'Chiếc / Cái', hoặc giao sai màu sắc/phiên bản.",
        "escrow_rule": "Giữ nguyên tiền đơn hàng; buộc Shop gửi bù phụ kiện thiếu bằng phí của Shop trong 24h hoặc hoàn Xu 100% kèm tặng Voucher 30.000 Xu.",
        "resolution_steps": "Bước 1: AI đối chiếu nhãn Đơn vị tính (Set/Bộ vs Chiếc/Cái) trên đơn hàng -> Bước 2: Xác nhận lỗi soạn hàng từ Camera kho -> Bước 3: Giao bù miễn phí hoặc hoàn Xu 100%.",
        "legal_ref": "Điều 9 (Cam kết Chất lượng & Định lượng) & Chuẩn ACM 1.3 (Trung thực Minh bạch)",
        "sla_hours": 24
    },
    {
        "workflow_code": "SOP_04_GIAN_LAN",
        "title": "Quy Trình 4: Người Mua Gian Lận / Tráo Hàng Cũ Khác Serial Khi Hoàn Trả",
        "scenario_group": "Khách hàng gian lận / Tráo hàng",
        "trigger_condition": "Người mua yêu cầu hoàn tiền nhưng không có video mở hộp nguyên niêm phong, hoặc gửi trả sản phẩm khác mã Serial xuất kho.",
        "escrow_rule": "Bác bỏ yêu cầu hoàn tiền của người mua; giải ngân 100% giá trị đơn hàng cho Shop ngay lập tức và cảnh cáo tài khoản gian lận.",
        "resolution_steps": "Bước 1: Đối chiếu mã Serial NV-SN và video đóng gói của Shop -> Bước 2: Xác minh sản phẩm khách chụp không trùng khớp -> Bước 3: Bác đơn khiếu nại & chuyển tiền cho Shop.",
        "legal_ref": "Điều 18 (Chống Gian lận Thương mại) & Chuẩn ACM 1.4 / 1.6",
        "sla_hours": 12
    },
    {
        "workflow_code": "SOP_05_GIAO_CHAM",
        "title": "Quy Trình 5: Đơn Hàng Giao Chậm Quá Hạn Dự Kiến (ETA Âm) & Đền Bù Hỏa Tốc",
        "scenario_group": "Giao hàng chậm trễ (Late Delivery)",
        "trigger_condition": "Thời gian dự kiến nhận hàng (ETA) bị âm do Shop bàn giao bưu cục muộn hoặc trạm trung chuyển quá tải làm trễ hẹn của khách.",
        "escrow_rule": "Sàn tự động kích hoạt gói đền bù giao chậm: Tặng ngay Voucher Miễn phí Ship Hỏa Tốc & Giảm 50.000 Xu (Mã HOATOC50K) + 15.000 Xu vào Ví người mua.",
        "resolution_steps": "Bước 1: Hệ thống phát hiện ETA < 0 giờ -> Bước 2: Điều tra nguyên nhân tại bưu cục/Shop -> Bước 3: Phát hành mã HOATOC50K + 15.000 Xu cho khách & nhắc nhở đơn vị gây trễ.",
        "legal_ref": "Điều 6 (Cam kết Thời gian Giao hàng) & Chuẩn IEEE 2 (Trách nhiệm Dịch vụ)",
        "sla_hours": 6
    },
    {
        "workflow_code": "SOP_06_BAO_HANH_SHOP",
        "title": "Quy Trình 6: Tranh Chấp Chế Độ Bảo Hành Riêng Của Gian Hàng",
        "scenario_group": "Vi phạm cam kết bảo hành Shop",
        "trigger_condition": "Sản phẩm phát sinh lỗi kỹ thuật trong thời hạn bảo hành mà Shop đã cam kết (VD: 12-36 tháng tại Shop) nhưng Shop chậm trễ tiếp nhận.",
        "escrow_rule": "Trích quỹ ký quỹ của Gian hàng để hoàn Xu hoặc đổi mới sản phẩm tương đương cho khách nếu Shop không phản hồi bảo hành sau 48 giờ.",
        "resolution_steps": "Bước 1: Kiểm tra nhãn Chính sách bảo hành lưu trên đơn hàng -> Bước 2: Yêu cầu Shop tiếp nhận bảo hành trong 24h -> Bước 3: Khấu trừ quỹ Shop hoàn tiền nếu Shop từ chối sai quy định.",
        "legal_ref": "Điều 15 (Nghĩa vụ Bảo hành Hậu mãi của Gian hàng) & Chuẩn ACM 1.3",
        "sla_hours": 24
    },
    {
        "workflow_code": "SOP_07_HANG_GIA",
        "title": "Quy Trình 7: Phát Hiện Hàng Giả / Hàng Nhái & Thu Hồi Tích Xanh / Hạng Mall",
        "scenario_group": "Hàng giả / Vi phạm bản quyền",
        "trigger_condition": "Khách hàng hoặc hệ thống phát hiện sản phẩm không đúng thương hiệu công bố, giả mạo thông số kỹ thuật (GPU/Đồng hồ/Tai nghe nhái).",
        "escrow_rule": "Hoàn 100% Xu đơn hàng + Bồi thường gấp đôi (200%) bằng Voucher từ quỹ phạt Gian hàng; tước ngay Huy hiệu Tích Xanh và giáng cấp khỏi Shop Mall.",
        "resolution_steps": "Bước 1: Giám định thông số & hóa đơn nguồn gốc của Shop -> Bước 2: Hoàn Xu ngay cho người mua -> Bước 3: Thu hồi Tích xanh, khóa sản phẩm vi phạm & phạt quỹ Shop.",
        "legal_ref": "Điều 10 (Chống Hàng giả & Bảo vệ Sở hữu Trí tuệ) & Chuẩn IEEE 1",
        "sla_hours": 12
    },
    {
        "workflow_code": "SOP_08_THAT_LAC_HANG",
        "title": "Quy Trình 8: Đơn Vị Vận Chuyển Làm Thất Lạc / Mất Kiện Hàng Trên Tuyến Giao",
        "scenario_group": "Thất lạc kiện hàng (Lost in Transit)",
        "trigger_condition": "Kiện hàng đã được Shop bàn giao cho đơn vị vận chuyển nhưng quá 72 giờ không cập nhật hành trình hoặc xác nhận thất lạc tại kho phân loại.",
        "escrow_rule": "Đơn vị vận chuyển bồi thường 100% giá trị kiện hàng cho Shop; đồng thời hoàn 100% Xu + Voucher đã dùng về Ví cho người mua đặt lại đơn mới.",
        "resolution_steps": "Bước 1: Xác nhận biên bản bàn giao bưu cục của Shop -> Bước 2: Chốt biên bản thất lạc với đơn vị vận chuyển -> Bước 3: Hoàn Xu cho người mua & đền bù 100% tiền hàng cho Shop.",
        "legal_ref": "Điều 16 (Trách nhiệm Bồi thường Vận chuyển) & Chuẩn IEEE 2",
        "sla_hours": 24
    },
    {
        "workflow_code": "SOP_09_LOI_THANH_TOAN",
        "title": "Quy Trình 9: Sự Cố Khấu Trừ Ví Xu / Chuyển Khoản Trước & Hoàn Mã Voucher",
        "scenario_group": "Sự cố Thanh toán & Khôi phục Voucher",
        "trigger_condition": "Khách đã xác nhận chuyển khoản hoặc bị trừ Ví Xu/Voucher nhưng đơn hàng bị hủy do hết tồn kho đột xuất hoặc lỗi kết nối.",
        "escrow_rule": "Tự động hoàn trả 100% số Xu đã khấu trừ về Ví người dùng và khôi phục lại lượt dùng của mã Voucher trong vòng 5 phút.",
        "resolution_steps": "Bước 1: Đối soát lịch sử trừ Xu và mã Voucher trên đơn -> Bước 2: Cộng trả nguyên trạng số dư Ví Xu -> Bước 3: Khôi phục mã Voucher vào Ví người mua.",
        "legal_ref": "Điều 12 (An toàn Giao dịch Tài chính & Ví Xu) & Chuẩn ACM 1.6",
        "sla_hours": 4
    },
    {
        "workflow_code": "SOP_10_SPAM_VOUCHER",
        "title": "Quy Trình 10: Chặn Trục Lợi / Spam Nhận Voucher & Xu Bất Thường Từ Mini Game",
        "scenario_group": "Chống gian lận Khuyến mãi & Game",
        "trigger_condition": "Tài khoản dùng công cụ tự động tạo hàng loạt nick ảo không xác thực định danh hoặc spam request nhận quá hạn mức 3 mã khởi đầu.",
        "escrow_rule": "Yêu cầu xác thực định danh (CCCD) trước khi nhận gói 100.000 Xu; khóa tính năng nhận trùng mã và thu hồi các Voucher thu thập qua hành vi spam.",
        "resolution_steps": "Bước 1: Hệ thống chặn tự động ở ngưỡng 3 mã khởi đầu trang chủ -> Bước 2: Kiểm tra trạng thái xác thực định danh -> Bước 3: Thu hồi mã gian lận để bảo vệ quỹ khuyến mãi chung.",
        "legal_ref": "Điều 18 (Công bằng Khuyến mãi & Chống Trục lợi) & Chuẩn ACM 1.2 / 1.4",
        "sla_hours": 6
    }
]

CATEGORY_DISPLAY_NAMES = {
    "gpu": "Card đồ họa & Linh kiện PC (GPU)",
    "cpu": "Vi xử lý máy tính (CPU)",
    "mainboard": "Bo mạch chủ (Mainboard)",
    "ram": "Bộ nhớ trong (RAM DDR5)",
    "keyboard": "Bàn phím, Chuột & Gaming Gear",
    "watch": "Đồng hồ thông minh & Thiết bị Sức khỏe",
    "bag": "Balo Laptop & Phụ kiện Đời sống",
    "speaker": "Đèn bàn Decor & Thiết bị Gia dụng",
    "headphones": "Tai nghe & Thiết bị Âm thanh",
    "mouse": "Chuột máy tính không dây"
}


def map_voucher_code_to_category(code):
    c = (code or "").upper()
    if "TECH" in c or "GPU" in c:
        return "gpu"
    if "GEAR" in c:
        return "keyboard"
    if "LADY" in c or "2010" in c or "WATCH" in c:
        return "watch"
    if "15K" in c or "TRIAN" in c or "BAG" in c:
        return "bag"
    if "1111" in c:
        return "speaker"
    return "gpu"


def ensure_dispute_workflows_seeded():
    os.makedirs(DATA_JSON_DIR, exist_ok=True)
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE IF NOT EXISTS dispute_workflows (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workflow_code TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            scenario_group TEXT NOT NULL,
            trigger_condition TEXT NOT NULL,
            escrow_rule TEXT NOT NULL,
            resolution_steps TEXT NOT NULL,
            legal_ref TEXT NOT NULL,
            sla_hours INTEGER DEFAULT 24
        )"""
    )
    cur.execute("PRAGMA table_info(disputes)")
    d_cols = {r["name"] for r in cur.fetchall()}
    if "workflow_code" not in d_cols:
        cur.execute("ALTER TABLE disputes ADD COLUMN workflow_code TEXT DEFAULT 'SOP_03_SAI_MAU'")

    cur.execute("DELETE FROM dispute_workflows WHERE workflow_code IN ('SOP_BOM_HANG', 'SOP_TRA_HANG', 'SOP_SAI_MAU', 'SOP_GIAN_LAN')")

    for wf in STANDARD_DISPUTE_WORKFLOWS:
        cur.execute(
            """INSERT OR REPLACE INTO dispute_workflows
               (workflow_code, title, scenario_group, trigger_condition, escrow_rule, resolution_steps, legal_ref, sla_hours)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                wf["workflow_code"],
                wf["title"],
                wf["scenario_group"],
                wf["trigger_condition"],
                wf["escrow_rule"],
                wf["resolution_steps"],
                wf["legal_ref"],
                wf["sla_hours"]
            )
        )
    conn.commit()
    conn.close()

    sop_json_path = os.path.join(DATA_JSON_DIR, "4_danh_sach_quy_trinh_sop.json")
    if not os.path.isfile(sop_json_path):
        with open(sop_json_path, "w", encoding="utf-8") as f:
            json.dump({"workflows": STANDARD_DISPUTE_WORKFLOWS}, f, ensure_ascii=False, indent=2)


def call_groq_with_fallback(system_prompt, user_content, force_json=False):
    conn = get_db()
    cursor = conn.cursor()
    for col_def in [
        "gemini_api_key TEXT DEFAULT ''",
        "google_mail_sender TEXT DEFAULT ''",
        "google_app_password TEXT DEFAULT ''",
        "enable_legal_email_notify INTEGER DEFAULT 1"
    ]:
        try:
            cursor.execute(f"ALTER TABLE ai_settings ADD COLUMN {col_def}")
        except Exception:
            pass
    conn.commit()
    cursor.execute("SELECT * FROM ai_settings WHERE id = 1")
    row = cursor.fetchone()
    settings = dict(row) if row else {}
    raw_key = (settings.get("groq_api_key") or "").strip()
    gemini_key = (settings.get("gemini_api_key") or "").strip()
    model_name = (settings.get("model_name") or "llama-3.3-70b-versatile").strip()
    active_key = gemini_key if gemini_key else raw_key
    if not active_key:
        conn.close()
        return None, "NO_API_KEY"
    started = time.perf_counter()
    reply_text = None
    err_reason = None
    used_provider = "Groq"
    if active_key.startswith("AIza"):
        used_provider = "GoogleGemini"
        gemini_model = model_name if "gemini" in model_name.lower() else "gemini-2.5-flash"
        url = "https:" + "//generativelanguage.googleapis.com/v1beta/models/" + gemini_model + ":generateContent?key=" + active_key
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_content}]}],
            "generationConfig": {"temperature": 0.25}
        }
        if force_json:
            payload["generationConfig"]["responseMimeType"] = "application/json"
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=18) as resp:
                resp_data = json.loads(resp.read().decode("utf-8"))
                candidates = resp_data.get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts") or []
                    if parts:
                        reply_text = parts[0].get("text", "").strip()
        except Exception as ex:
            err_reason = str(ex)
    else:
        url = "https:" + "//api.groq.com/openai/v1/chat/completions"
        groq_model = model_name if "gemini" not in model_name.lower() else "llama-3.3-70b-versatile"
        payload = {
            "model": groq_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.25
        }
        if force_json:
            payload["response_format"] = {"type": "json_object"}
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {active_key}",
                    "User-Agent": "NividaStore-AIEngine/6.5"
                },
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=18) as resp:
                resp_data = json.loads(resp.read().decode("utf-8"))
                choices = resp_data.get("choices") or []
                if choices:
                    reply_text = choices[0].get("message", {}).get("content", "").strip()
        except Exception as ex:
            err_reason = str(ex)
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    try:
        cursor.execute(
            """
            INSERT INTO ai_logs (endpoint, prompt_summary, response_summary, latency_ms, status, oversight_status)
            VALUES (?, ?, ?, ?, ?, 'pending')
            """,
            (
                f"{used_provider}:{model_name}",
                (user_content or "")[:220],
                (reply_text or err_reason or "FALLBACK")[:260],
                elapsed_ms,
                "success" if reply_text else "fallback"
            )
        )
        conn.commit()
    except Exception:
        pass
    conn.close()
    return reply_text, err_reason


def compute_voucher_and_tree_intelligence():
    vouchers_raw = query_db(
        """SELECT v.id, v.code, v.title, v.discount_value, v.min_order_value, v.total_limit, v.used_count,
                  (SELECT COUNT(*) FROM user_vouchers uv WHERE UPPER(uv.voucher_code) = UPPER(v.code)) as wallet_holders,
                  (SELECT COUNT(*) FROM orders o WHERE UPPER(o.voucher_code) = UPPER(v.code)) as orders_applied,
                  (SELECT COUNT(*) FROM user_behavior_logs b WHERE b.action_type = 'claim_voucher' AND UPPER(b.item_ref) = UPPER(v.code)) as manual_claims
           FROM vouchers v
           ORDER BY wallet_holders DESC, v.used_count DESC, v.id ASC"""
    )
    voucher_analytics = []
    cat_voucher_score = {}

    for v in vouchers_raw:
        cat_key = map_voucher_code_to_category(v["code"])
        cat_label = CATEGORY_DISPLAY_NAMES.get(cat_key, cat_key.upper())
        holders = int(v.get("wallet_holders") or 0)
        used = int(v.get("used_count") or 0)
        orders_cnt = int(v.get("orders_applied") or 0)
        limit_val = max(1, int(v.get("total_limit") or 1000))
        claim_signal = max(holders, used)

        cat_voucher_score[cat_key] = cat_voucher_score.get(cat_key, 0) + claim_signal * 15 + orders_cnt * 25
        voucher_analytics.append({
            "code": v["code"],
            "title": v["title"],
            "discount_value": v["discount_value"],
            "min_order_value": v["min_order_value"],
            "total_limit": limit_val,
            "used_count": used,
            "wallet_holders": holders,
            "orders_applied": orders_cnt,
            "manual_claims": int(v.get("manual_claims") or 0),
            "usage_rate_pct": round(min(100.0, (claim_signal / limit_val) * 100.0), 1),
            "category_tag": cat_key,
            "category_label": cat_label
        })

    tree_analytics = []
    cat_tree_score = {}

    for crop_id, crop_info in FARM_CROPS.items():
        v_code = crop_info["voucher_code"]
        c_tag = crop_info["category_tag"]

        active_row = query_db("SELECT COUNT(*) as c FROM farm_plots WHERE crop_id = ?", (crop_id,), one=True) or {}
        seed_row = query_db("SELECT COALESCE(SUM(quantity), 0) as c FROM farm_seed_inventory WHERE crop_id = ?", (crop_id,), one=True) or {}
        buy_row = query_db(
            "SELECT COUNT(*) as c FROM user_behavior_logs WHERE action_type = 'buy_voucher_seed' AND item_ref = ?",
            (crop_id,),
            one=True
        ) or {}
        plant_row = query_db(
            "SELECT COUNT(*) as c FROM user_behavior_logs WHERE action_type = 'plant_voucher_tree' AND (item_ref = ? OR item_ref = ?)",
            (crop_id, v_code),
            one=True
        ) or {}
        harvest_row = query_db(
            "SELECT COUNT(*) as c FROM user_behavior_logs WHERE action_type = 'harvest_voucher_tree' AND (item_ref = ? OR item_ref = ?)",
            (crop_id, v_code),
            one=True
        ) or {}

        active_plots = int(active_row.get("c") or 0)
        seed_stock = int(seed_row.get("c") or 0)
        bought_seeds = int(buy_row.get("c") or 0)
        planted_cnt = int(plant_row.get("c") or 0)
        harvested_cnt = int(harvest_row.get("c") or 0)
        popularity_pts = active_plots * 25 + planted_cnt * 20 + harvested_cnt * 30 + bought_seeds * 10

        cat_tree_score[c_tag] = cat_tree_score.get(c_tag, 0) + popularity_pts
        tree_analytics.append({
            "crop_id": crop_id,
            "name": crop_info["name"],
            "emoji": crop_info["emoji"],
            "seed_price": crop_info["seed_price"],
            "voucher_code": v_code,
            "voucher_discount": crop_info["voucher_discount"],
            "category_tag": c_tag,
            "category_label": CATEGORY_DISPLAY_NAMES.get(c_tag, c_tag.upper()),
            "active_plots": active_plots,
            "seed_stock": seed_stock,
            "bought_seeds": bought_seeds,
            "planted_count": planted_cnt,
            "harvested_count": harvested_cnt,
            "popularity_score": popularity_pts
        })

    tree_analytics.sort(key=lambda x: (x["planted_count"] + x["active_plots"] + x["harvested_count"]), reverse=True)

    cat_behavior_rows = query_db(
        """SELECT category_tag, COUNT(*) as cnt
           FROM user_behavior_logs
           WHERE category_tag IS NOT NULL AND category_tag != 'all'
           GROUP BY category_tag"""
    )
    cat_beh_map = {r["category_tag"]: int(r["cnt"] or 0) for r in cat_behavior_rows}

    cat_sales_rows = query_db(
        """SELECT category, COALESCE(SUM(sold_count), 0) as sold_sum, COUNT(*) as prod_cnt
           FROM products
           GROUP BY category"""
    )
    cat_sales_map = {r["category"]: int(r["sold_sum"] or 0) for r in cat_sales_rows}

    all_cat_keys = set(CATEGORY_DISPLAY_NAMES.keys()) | set(cat_beh_map.keys()) | set(cat_sales_map.keys())
    trend_forecast = []

    for ck in all_cat_keys:
        v_pts = cat_voucher_score.get(ck, 0)
        t_pts = cat_tree_score.get(ck, 0)
        b_cnt = cat_beh_map.get(ck, 0)
        s_cnt = cat_sales_map.get(ck, 0)
        total_trend_score = v_pts + t_pts + b_cnt * 12 + s_cnt * 2

        if total_trend_score >= 120:
            demand_level = "🔥 Rất Cao (Đang Bùng Nổ)"
            badge_class = "bg-danger"
        elif total_trend_score >= 40:
            demand_level = "📈 Cao (Đang Tăng Trưởng)"
            badge_class = "bg-warning text-dark"
        else:
            demand_level = "📊 Ổn Định (Tiềm Năng)"
            badge_class = "bg-secondary"

        matching_trees = [t["name"] for t in tree_analytics if t["category_tag"] == ck and (t["planted_count"] > 0 or t["active_plots"] > 0)]
        matching_vouchers = [v["code"] for v in voucher_analytics if v["category_tag"] == ck and (v["wallet_holders"] > 0 or v["used_count"] > 0)]

        reason_parts = []
        if matching_trees:
            reason_parts.append(f"Người chơi chọn trồng {', '.join(matching_trees)}")
        if matching_vouchers:
            reason_parts.append(f"Tích cực săn mã {', '.join(matching_vouchers)}")
        if b_cnt > 0:
            reason_parts.append(f"{b_cnt} tín hiệu tương tác SQL")
        if not reason_parts:
            reason_parts.append("Dựa trên doanh số thực tế trên sàn")

        trend_forecast.append({
            "category": ck,
            "category_label": CATEGORY_DISPLAY_NAMES.get(ck, ck.upper()),
            "voucher_points": v_pts,
            "tree_points": t_pts,
            "behavior_signals": b_cnt,
            "sold_units": s_cnt,
            "total_trend_score": total_trend_score,
            "demand_level": demand_level,
            "badge_class": badge_class,
            "prediction_summary": " • ".join(reason_parts) + f" -> Dự báo nhu cầu mua nhóm '{CATEGORY_DISPLAY_NAMES.get(ck, ck.upper())}' sẽ tăng mạnh."
        })

    trend_forecast.sort(key=lambda x: x["total_trend_score"], reverse=True)
    return voucher_analytics, tree_analytics, trend_forecast


@bp.route("/workflows", methods=["GET"])
def get_dispute_workflows():
    ensure_dispute_workflows_seeded()
    rows = query_db("SELECT * FROM dispute_workflows ORDER BY id ASC")
    return jsonify({"workflows": rows})


@bp.route("/workflows/seed-json", methods=["POST"])
def seed_workflows_from_json():
    ensure_dispute_workflows_seeded()
    data = request.get_json(silent=True) or {}
    workflows = data.get("workflows")
    if not isinstance(workflows, list) or not workflows:
        workflows = STANDARD_DISPUTE_WORKFLOWS

    count = 0
    for wf in workflows:
        if not isinstance(wf, dict) or not wf.get("workflow_code"):
            continue
        execute_db(
            """INSERT OR REPLACE INTO dispute_workflows
               (workflow_code, title, scenario_group, trigger_condition, escrow_rule, resolution_steps, legal_ref, sla_hours)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                str(wf.get("workflow_code")).strip(),
                str(wf.get("title", "")).strip(),
                str(wf.get("scenario_group", "Quy trình chuẩn")).strip(),
                str(wf.get("trigger_condition", "")).strip(),
                str(wf.get("escrow_rule", "")).strip(),
                str(wf.get("resolution_steps", "")).strip(),
                str(wf.get("legal_ref", "Điều khoản Sàn Nivida")).strip(),
                int(wf.get("sla_hours", 24))
            )
        )
        count += 1

    all_wfs = query_db("SELECT * FROM dispute_workflows ORDER BY id ASC")
    sop_json_path = os.path.join(DATA_JSON_DIR, "4_danh_sach_quy_trinh_sop.json")
    with open(sop_json_path, "w", encoding="utf-8") as f:
        json.dump({"workflows": all_wfs}, f, ensure_ascii=False, indent=2)

    return jsonify({
        "message": f"Đã cập nhật thành công {count} Quy trình xử lý tình huống (SOP) vào SQLite và lưu file data_json/4_danh_sach_quy_trinh_sop.json!",
        "workflows": all_wfs
    })


@bp.route("/overview", methods=["GET"])
def get_admin_overview():
    ensure_dispute_workflows_seeded()
    users = query_db("SELECT role, COUNT(*) as cnt FROM users GROUP BY role")
    shop_tiers = query_db(
        """SELECT COALESCE(shop_tier, 'normal') as shop_tier, COUNT(*) as cnt
           FROM users
           WHERE role IN ('seller', 'admin')
           GROUP BY COALESCE(shop_tier, 'normal')"""
    )
    disputes = query_db("SELECT status, COUNT(*) as cnt FROM disputes GROUP BY status")
    accused = query_db("SELECT accused_party, COUNT(*) as cnt FROM disputes GROUP BY accused_party")

    orders_stat = query_db(
        """SELECT COUNT(*) as total_orders,
                  COALESCE(SUM(total_amount), 0) as total_revenue,
                  COALESCE(SUM(subtotal_amount), 0) as total_gmv,
                  COALESCE(SUM(voucher_discount), 0) as total_voucher_discount,
                  COALESCE(SUM(xu_used), 0) as total_xu_used,
                  SUM(CASE WHEN escrow_status = 'holding' THEN 1 ELSE 0 END) as escrow_holding_count,
                  SUM(CASE WHEN escrow_status = 'released' THEN 1 ELSE 0 END) as escrow_released_count,
                  SUM(CASE WHEN escrow_status = 'refunded' THEN 1 ELSE 0 END) as escrow_refunded_count
           FROM orders""",
        one=True
    ) or {}

    products_stat = query_db(
        """SELECT COUNT(*) as total_products,
                  COALESCE(SUM(stock), 0) as total_stock,
                  COALESCE(SUM(sold_count), 0) as total_sold_units,
                  ROUND(COALESCE(AVG(rating), 0), 2) as avg_rating
           FROM products""",
        one=True
    ) or {}

    wallet_stat = query_db(
        """SELECT COUNT(*) as total_users,
                  COALESCE(SUM(wallet_balance), 0) as total_xu_in_wallets,
                  COALESCE(SUM(spin_tickets), 0) as total_spin_tickets
           FROM users""",
        one=True
    ) or {}

    voucher_stat = query_db(
        """SELECT (SELECT COUNT(*) FROM vouchers) as voucher_types,
                  (SELECT COUNT(*) FROM user_vouchers) as total_claimed_vouchers,
                  (SELECT COALESCE(SUM(used_count), 0) FROM vouchers) as total_used_vouchers""",
        one=True
    ) or {}

    behavior_by_action = query_db(
        """SELECT action_type, COUNT(*) as cnt
           FROM user_behavior_logs
           GROUP BY action_type
           ORDER BY cnt DESC"""
    )

    category_metrics = query_db(
        """SELECT p.category,
                  COUNT(p.id) as product_count,
                  COALESCE(SUM(p.stock), 0) as stock_sum,
                  COALESCE(SUM(p.sold_count), 0) as sold_sum,
                  ROUND(COALESCE(AVG(p.price), 0), 0) as avg_price,
                  (SELECT COUNT(*) FROM user_behavior_logs b WHERE b.category_tag = p.category) as behavior_signals
           FROM products p
           GROUP BY p.category
           ORDER BY sold_sum DESC, product_count DESC"""
    )

    stores_metrics = query_db(
        """SELECT u.id, u.company_name, u.full_name, u.email,
                  COALESCE(u.shop_tier, 'normal') as shop_tier,
                  COALESCE(u.verified_tick, 0) as verified_tick,
                  COALESCE(u.shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                  COUNT(p.id) as product_count,
                  COALESCE(SUM(p.sold_count), 0) as total_sold
           FROM users u
           LEFT JOIN products p ON p.seller_id = u.id
           WHERE u.role IN ('seller', 'admin')
           GROUP BY u.id
           ORDER BY total_sold DESC, u.id ASC"""
    )

    voucher_analytics, tree_analytics, trend_forecast = compute_voucher_and_tree_intelligence()

    ai_cfg = query_db("SELECT id, model_name, system_prompt, kill_switch, key_main, key_backup1, key_backup2 FROM ai_settings WHERE id = 1", one=True)
    logs = query_db("SELECT * FROM ai_logs ORDER BY id DESC LIMIT 30")
    workflows = query_db("SELECT * FROM dispute_workflows ORDER BY id ASC")

    return jsonify({
        "users_by_role": users,
        "shop_tiers": shop_tiers,
        "disputes_by_status": disputes,
        "disputes_by_party": accused,
        "total_orders": int(orders_stat.get("total_orders") or 0),
        "total_revenue": float(orders_stat.get("total_revenue") or 0),
        "total_gmv": float(orders_stat.get("total_gmv") or 0),
        "total_voucher_discount": float(orders_stat.get("total_voucher_discount") or 0),
        "total_xu_used": float(orders_stat.get("total_xu_used") or 0),
        "escrow_holding_count": int(orders_stat.get("escrow_holding_count") or 0),
        "escrow_released_count": int(orders_stat.get("escrow_released_count") or 0),
        "escrow_refunded_count": int(orders_stat.get("escrow_refunded_count") or 0),
        "total_products": int(products_stat.get("total_products") or 0),
        "total_stock": int(products_stat.get("total_stock") or 0),
        "total_sold_units": int(products_stat.get("total_sold_units") or 0),
        "avg_rating": float(products_stat.get("avg_rating") or 0),
        "total_users": int(wallet_stat.get("total_users") or 0),
        "total_xu_in_wallets": float(wallet_stat.get("total_xu_in_wallets") or 0),
        "total_spin_tickets": int(wallet_stat.get("total_spin_tickets") or 0),
        "voucher_types": int(voucher_stat.get("voucher_types") or 0),
        "total_claimed_vouchers": int(voucher_stat.get("total_claimed_vouchers") or 0),
        "total_used_vouchers": int(voucher_stat.get("total_used_vouchers") or 0),
        "behavior_by_action": behavior_by_action,
        "category_metrics": category_metrics,
        "stores_metrics": stores_metrics,
        "voucher_analytics": voucher_analytics,
        "tree_analytics": tree_analytics,
        "trend_forecast": trend_forecast,
        "ai_settings": ai_cfg,
        "ai_logs": logs,
        "workflows": workflows
    })


@bp.route("/ai-config", methods=["POST"])
def update_ai_config():
    data = request.get_json(silent=True) or {}
    conn = get_db()
    cursor = conn.cursor()
    for col_def in [
        "gemini_api_key TEXT DEFAULT ''",
        "google_mail_sender TEXT DEFAULT ''",
        "google_app_password TEXT DEFAULT ''",
        "enable_legal_email_notify INTEGER DEFAULT 1"
    ]:
        try:
            cursor.execute(f"ALTER TABLE ai_settings ADD COLUMN {col_def}")
        except Exception:
            pass
    cursor.execute("SELECT * FROM ai_settings WHERE id = 1")
    curr = dict(cursor.fetchone() or {})
    groq_key = data.get("groq_api_key", curr.get("groq_api_key", "")).strip()
    gemini_key = data.get("gemini_api_key", curr.get("gemini_api_key", "")).strip()
    if groq_key.startswith("AIza") and not gemini_key:
        gemini_key = groq_key
    model_name = data.get("model_name", curr.get("model_name", "llama-3.3-70b-versatile")).strip()
    system_prompt = data.get("system_prompt", curr.get("system_prompt", "")).strip()
    auto_triage = 1 if data.get("auto_triage", curr.get("auto_triage", 1)) else 0
    human_in_loop = 1 if data.get("human_in_loop", curr.get("human_in_loop", 1)) else 0
    google_mail_sender = data.get("google_mail_sender", curr.get("google_mail_sender", "")).strip()
    google_app_password = data.get("google_app_password", curr.get("google_app_password", "")).strip()
    enable_legal_email = 1 if data.get("enable_legal_email_notify", curr.get("enable_legal_email_notify", 1)) else 0
    cursor.execute(
        """
        UPDATE ai_settings
        SET groq_api_key = ?,
            gemini_api_key = ?,
            model_name = ?,
            system_prompt = ?,
            auto_triage = ?,
            human_in_loop = ?,
            google_mail_sender = ?,
            google_app_password = ?,
            enable_legal_email_notify = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = 1
        """,
        (
            groq_key,
            gemini_key,
            model_name,
            system_prompt,
            auto_triage,
            human_in_loop,
            google_mail_sender,
            google_app_password,
            enable_legal_email
        )
    )
    conn.commit()
    conn.close()
    return jsonify({
        "ok": True,
        "message": "Đã lưu cấu hình AI Engine (Groq/Gemini) & Google Email thông báo Điều khoản thành công!",
        "has_ai_key": bool(groq_key or gemini_key),
        "has_google_email_key": bool(google_mail_sender and google_app_password)
    }), 200


@bp.route("/ai-logs/<int:log_id>/oversight", methods=["PUT"])
def update_log_oversight(log_id):
    data = request.get_json() or {}
    status = data.get("oversight_status", "confirmed")
    execute_db("UPDATE ai_logs SET oversight_status = ? WHERE id = ?", (status, log_id))
    return jsonify({"message": "Đã cập nhật trạng thái giám sát con người"})


@bp.route("/chat-ai", methods=["POST"])
def chat_with_ai():
    data = request.get_json() or {}
    user_name = data.get("user_name", "Khách")
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Tin nhắn trống"}), 400

    settings = query_db("SELECT * FROM ai_settings WHERE id = 1", one=True) or {}
    if int(settings.get("kill_switch") or 0) == 1:
        reply = "Hệ thống Trợ lý AI hiện đang tạm khóa bởi Quản trị viên (Kill-Switch Active). Vui lòng để lại lời nhắn cho CSKH."
        execute_db(
            "INSERT INTO ai_logs (user_name, context_type, prompt_text, response_text, oversight_status) VALUES (?, 'chat', ?, ?, 'blocked')",
            (user_name, message, reply)
        )
        return jsonify({"reply": reply})

    sys_prompt = settings.get("system_prompt") or "Bạn là Trợ lý AI của sàn Nivida."
    try:
        reply = call_groq_with_fallback(sys_prompt, message, force_json=False)
    except Exception:
        reply = "Chào mừng bạn đến với Nivida! Hệ thống hỗ trợ so sánh chỉ số sản phẩm, săn Voucher và theo dõi đơn hàng trực tuyến."

    execute_db(
        "INSERT INTO ai_logs (user_name, context_type, prompt_text, response_text) VALUES (?, 'chat', ?, ?)",
        (user_name, message, reply)
    )
    return jsonify({"reply": reply})


@bp.route("/disputes", methods=["GET", "POST"])
def handle_disputes():
    ensure_dispute_workflows_seeded()
    if request.method == "GET":
        rows = query_db(
            """SELECT d.*, u.full_name as buyer_name, s.company_name as seller_store
               FROM disputes d
               LEFT JOIN users u ON d.buyer_id = u.id
               LEFT JOIN users s ON d.seller_id = s.id
               ORDER BY d.id DESC"""
        )
        for r in rows:
            r["messages"] = query_db("SELECT * FROM dispute_messages WHERE dispute_id = ? ORDER BY id ASC", (r["id"],))
        return jsonify(rows)

    data = request.get_json() or {}
    did = execute_db(
        """INSERT INTO disputes
           (order_id, buyer_id, seller_id, accused_party, workflow_code, reason, description, refund_amount,
            buyer_evidence, seller_response, shipper_log, damage_rate, shipper_delay_hours, seller_Defect_history)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            int(data.get("order_id", 101)),
            int(data.get("buyer_id", 1)),
            int(data.get("seller_id", 1)),
            data.get("accused_party", "seller"),
            data.get("workflow_code", "SOP_03_SAI_MAU"),
            data.get("reason", "Sản phẩm giao sai mẫu / lỗi kỹ thuật"),
            data.get("description", ""),
            float(data.get("refund_amount", 0)),
            data.get("buyer_evidence", "Có video mở hộp nguyên vẹn niêm phong"),
            data.get("seller_response", "Shop đã đóng gói chống sốc 3 lớp"),
            data.get("shipper_log", "Giao đúng hạn, kiện hàng nguyên vẹn"),
            int(data.get("damage_rate", 30)),
            int(data.get("shipper_delay_hours", 0)),
            int(data.get("seller_defect_history", 0))
        )
    )
    execute_db(
        "INSERT INTO dispute_messages (dispute_id, sender_role, sender_name, message) VALUES (?, 'buyer', ?, ?)",
        (did, data.get("buyer_name", "Khách hàng"), f"Khởi tạo hồ sơ tranh chấp [{data.get('workflow_code', 'SOP_03_SAI_MAU')}]: {data.get('reason')} - {data.get('description')}")
    )
    return jsonify({"message": "Đã tạo hồ sơ tranh chấp thành công", "dispute_id": did})


@bp.route("/disputes/seed-demo", methods=["POST"])
def seed_demo_disputes():
    ensure_dispute_workflows_seeded()
    execute_db("DELETE FROM dispute_messages")
    execute_db("DELETE FROM disputes")

    cases = [
        {
            "order_id": 2010,
            "buyer_id": 1,
            "seller_id": 1,
            "accused_party": "seller",
            "workflow_code": "SOP_03_SAI_MAU",
            "reason": "[Kịch bản 1 - Giao sai mẫu / Thiếu Set] Đặt phân loại 'Set' nhưng chỉ giao lẻ 1 'Chiếc'",
            "description": "Khách đặt đơn vị tính là 'Set' nhưng khi mở hộp chỉ có 1 chiếc lẻ, thiếu phụ kiện đi kèm.",
            "refund_amount": 1850000,
            "buyer_evidence": "Video mở hộp 4K liên tục từ lúc cắt băng keo niêm phong cho thấy chỉ có sản phẩm lẻ.",
            "seller_response": "Nhân viên kho nhìn nhầm nhãn đơn vị từ 'Set' sang 'Chiếc'. Shop xin gửi bù hoặc hoàn Xu 100%.",
            "shipper_log": "Giao đúng hẹn, hộp nguyên niêm phong của Shop.",
            "damage_rate": 75,
            "shipper_delay_hours": 0,
            "seller_defect_history": 2,
            "chats": [
                ("buyer", "Khách mua", "Tôi đặt theo phân loại 'Set' nhưng mở ra lại thiếu phụ kiện đi kèm!"),
                ("seller", "Chủ Shop", "Shop xin lỗi bạn, do kho soạn nhầm mã 'Chiếc' thay vì 'Set'."),
                ("admin", "Trọng tài Nivida", "Kích hoạt Quy trình SOP_03_SAI_MAU (Điều 9 & ACM 1.3), tạm giữ 1.850.000 Xu để phân xử.")
            ]
        },
        {
            "order_id": 2011,
            "buyer_id": 1,
            "seller_id": 1,
            "accused_party": "shipper",
            "workflow_code": "SOP_02_TRA_HANG",
            "reason": "[Kịch bản 2 - Trả hàng & Hoàn Xu] Sản phẩm bị vỡ mặt cảm ứng do va đập khi vận chuyển",
            "description": "Khách yêu cầu trả hàng hoàn Xu vì kiện hàng bị móp góc nặng trong quá trình giao.",
            "refund_amount": 760000,
            "buyer_evidence": "Video đồng kiểm cùng bưu tá quay rõ thùng carton bị rách góc, mặt kính vỡ nát.",
            "seller_response": "Camera tại bàn đóng gói của Shop chứng minh hàng nguyên vẹn và đã bọc xốp nổ 3 lớp.",
            "shipper_log": "Biên bản trạm trung chuyển ghi nhận kiện hàng bị va chạm trong quá trình phân loại, trễ 28 giờ.",
            "damage_rate": 90,
            "shipper_delay_hours": 28,
            "seller_defect_history": 0,
            "chats": [
                ("buyer", "Khách mua", "Hàng vỡ nát mặt cảm ứng ngay lúc mở hộp cùng shipper, tôi yêu cầu hoàn 760.000 Xu."),
                ("shipper", "Đại diện Vận chuyển", "Trạm trung chuyển xác nhận có sự cố va chạm kiện hàng trên băng chuyền."),
                ("admin", "Trọng tài Nivida", "Áp dụng Quy trình SOP_02_TRA_HANG: Đơn vị vận chuyển đền bù, hoàn 100% Xu cho khách.")
            ]
        },
        {
            "order_id": 2012,
            "buyer_id": 1,
            "seller_id": 1,
            "accused_party": "buyer",
            "workflow_code": "SOP_04_GIAN_LAN",
            "reason": "[Kịch bản 3 - Khách gian lận / Tráo hàng] Yêu cầu hoàn tiền nhưng không có video mở hộp & gửi trả hàng khác Serial",
            "description": "Khách báo hỏng nhưng không cung cấp video mở hộp, mã Serial trên ảnh không trùng khớp với kho.",
            "refund_amount": 1450000,
            "buyer_evidence": "Chỉ gửi 1 ảnh chụp sản phẩm cũ bị trầy xước, không có video mở hộp.",
            "seller_response": "Shop xuất trình video xuất kho quét mã Serial NV-SN-201204 mới 100%, ảnh của khách là mẫu cũ.",
            "shipper_log": "Giao thành công đúng giờ, kiện hàng nguyên vẹn.",
            "damage_rate": 10,
            "shipper_delay_hours": 0,
            "seller_defect_history": 0,
            "chats": [
                ("buyer", "Khách mua", "Sản phẩm lỗi, yêu cầu hoàn 1.450.000 Xu cho tôi ngay."),
                ("seller", "Chủ Shop", "Mã Serial bạn chụp không phải hàng của Shop xuất đi, bạn cũng không có video mở hộp."),
                ("admin", "Trọng tài Nivida", "Kích hoạt Quy trình SOP_04_GIAN_LAN: Bảo vệ Người bán trước hành vi tráo hàng.")
            ]
        },
        {
            "order_id": 2013,
            "buyer_id": 1,
            "seller_id": 1,
            "accused_party": "buyer",
            "workflow_code": "SOP_01_BOM_HANG",
            "reason": "[Kịch bản 4 - Bom hàng COD] Khách đặt COD Chuột Gaming 890.000 Xu nhưng 3 lần bưu tá giao đều tắt máy từ chối nhận",
            "description": "Shop khiếu nại khách hàng bom đơn COD làm phát sinh phí vận chuyển 2 chiều.",
            "refund_amount": 890000,
            "buyer_evidence": "Khách phản hồi do bận đột xuất nên không nhận hàng được.",
            "seller_response": "Shop đề nghị sàn hỗ trợ phí hoàn hàng từ Quỹ Bảo Hiểm Vận Chuyển và tạm khóa tính năng COD của tài khoản này.",
            "shipper_log": "Log cuộc gọi: Ngày 1 gọi 3 cuộc thuê bao, Ngày 2 gọi 2 cuộc từ chối nhận hàng, kiện hàng đang hoàn về kho Shop.",
            "damage_rate": 15,
            "shipper_delay_hours": 48,
            "seller_defect_history": 0,
            "chats": [
                ("seller", "Chủ Shop", "Khách đặt COD xong tắt máy 3 ngày liền khiến hàng bị hoàn về, đề nghị sàn xử lý theo quy trình chống Bom hàng."),
                ("shipper", "Bưu tá", "Đã lưu log 5 cuộc gọi và biên bản hoàn hàng nguyên trạng về cho Shop."),
                ("admin", "Trọng tài Nivida", "Áp dụng Quy trình SOP_01_BOM_HANG: Quỹ Bảo hiểm hỗ trợ phí ship hoàn cho Shop, cảnh cáo khách mua.")
            ]
        },
        {
            "order_id": 2014,
            "buyer_id": 1,
            "seller_id": 1,
            "accused_party": "shipper",
            "workflow_code": "SOP_05_GIAO_CHAM",
            "reason": "[Kịch bản 5 - Giao hàng chậm trễ ETA Âm] Đơn hàng trễ 24 giờ so với thời gian dự kiến nhận hàng",
            "description": "Khách khiếu nại đơn hàng quá hạn dự kiến 24 giờ chưa giao tới, yêu cầu điều tra và kích hoạt đền bù giao chậm.",
            "refund_amount": 65000,
            "buyer_evidence": "Ảnh chụp màn hình trang Tra cứu đơn hàng hiển thị thời gian dự kiến bị âm (-24 giờ).",
            "seller_response": "Shop đã đóng gói và bàn giao cho bưu cục đúng giờ quy định.",
            "shipper_log": "Trạm trung chuyển khu vực bị quá tải đơn sự kiện dẫn đến giao chậm 24 giờ.",
            "damage_rate": 40,
            "shipper_delay_hours": 24,
            "seller_defect_history": 0,
            "chats": [
                ("buyer", "Khách mua", "Đơn hàng của tôi đã quá hạn dự kiến 24 giờ, đề nghị sàn kiểm tra."),
                ("admin", "Trọng tài Nivida", "Kích hoạt Quy trình SOP_05_GIAO_CHAM: Tặng ngay mã HOATOC50K (Ship Hỏa Tốc + Giảm 50K Xu) và 15.000 Xu vào Ví khách hàng.")
            ]
        },
        {
            "order_id": 2015,
            "buyer_id": 1,
            "seller_id": 1,
            "accused_party": "seller",
            "workflow_code": "SOP_06_BAO_HANH_SHOP",
            "reason": "[Kịch bản 6 - Từ chối bảo hành Shop] Sản phẩm còn hạn bảo hành 12 tháng tại Shop nhưng Shop chậm tiếp nhận",
            "description": "Máy massage cổ vai gáy bị lỗi pin sau 2 tháng sử dụng (còn trong hạn bảo hành 18 tháng tại Shop) nhưng Shop chưa phản hồi.",
            "refund_amount": 680000,
            "buyer_evidence": "Mã đơn hàng kèm cam kết 'Bảo hành 18 tháng tại Shop' và video máy không sạc vào điện.",
            "seller_response": "Do bộ phận kỹ thuật của Shop đang quá tải nên phản hồi chậm, Shop đồng ý đổi máy mới.",
            "shipper_log": "Đơn hàng đã giao thành công trước đó 60 ngày.",
            "damage_rate": 70,
            "shipper_delay_hours": 0,
            "seller_defect_history": 1,
            "chats": [
                ("buyer", "Khách mua", "Sản phẩm cam kết bảo hành 18 tháng tại Shop, tôi nhắn bảo hành 2 ngày chưa thấy Shop xử lý."),
                ("admin", "Trọng tài Nivida", "Áp dụng Quy trình SOP_06_BAO_HANH_SHOP: Buộc Shop đổi mới bảo hành trong 24h hoặc trích quỹ Shop hoàn 100% Xu.")
            ]
        }
    ]

    for c in cases:
        did = execute_db(
            """INSERT INTO disputes
               (order_id, buyer_id, seller_id, accused_party, workflow_code, reason, description, refund_amount,
                buyer_evidence, seller_response, shipper_log, damage_rate, shipper_delay_hours, seller_Defect_history)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                c["order_id"], c["buyer_id"], c["seller_id"], c["accused_party"], c["workflow_code"],
                c["reason"], c["description"], c["refund_amount"], c["buyer_evidence"],
                c["seller_response"], c["shipper_log"], c["damage_rate"],
                c["shipper_delay_hours"], c["seller_defect_history"]
            )
        )
        for role, name, msg in c["chats"]:
            execute_db(
                "INSERT INTO dispute_messages (dispute_id, sender_role, sender_name, message) VALUES (?, ?, ?, ?)",
                (did, role, name, msg)
            )
    return jsonify({"message": "Đã nạp 6 Kịch bản Tranh chấp mẫu đối chiếu với Bộ 10 Quy trình SOP!"})


@bp.route("/disputes/<int:dispute_id>/message", methods=["POST"])
def add_dispute_message(dispute_id):
    data = request.get_json() or {}
    execute_db(
        "INSERT INTO dispute_messages (dispute_id, sender_role, sender_name, message) VALUES (?, ?, ?, ?)",
        (dispute_id, data.get("sender_role", "admin"), data.get("sender_name", "Admin"), data.get("message", ""))
    )
    return jsonify({"message": "Đã thêm biên bản đối chất"})


@bp.route("/disputes/<int:dispute_id>/evaluate-ai", methods=["POST"])
def evaluate_dispute_ai(dispute_id):
    ensure_dispute_workflows_seeded()
    d = query_db("SELECT * FROM disputes WHERE id = ?", (dispute_id,), one=True)
    if not d:
        return jsonify({"error": "Không tìm thấy vụ tranh chấp"}), 404

    wf = query_db("SELECT * FROM dispute_workflows WHERE workflow_code = ?", (d.get("workflow_code") or "SOP_03_SAI_MAU",), one=True)
    clauses = query_db("SELECT article_code, title FROM legal_clauses LIMIT 6")
    clauses_summary = ", ".join(f"{c['article_code']} ({c['title']})" for c in clauses) if clauses else "Điều 6, Điều 9, Điều 13, Điều 14, Điều 15, Điều 18"

    wf_code = d.get("workflow_code") or "SOP_03_SAI_MAU"
    dmg = int(d.get("damage_rate") or 0)
    delay = int(d.get("shipper_delay_hours") or 0)
    accused = (d.get("accused_party") or "seller").lower()

    if "SAI_MAU" in wf_code or "BAO_HANH" in wf_code or "HANG_GIA" in wf_code or (accused == "seller" and dmg >= 60):
        score = 84
        level = f"Vi Phạm Nghĩa Vụ Shop ({wf_code})"
        violated = [1, 2, 5]
        rationale = (
            f"Đối chiếu [{wf['title'] if wf else wf_code}] và ({clauses_summary}): "
            f"Bằng chứng của người mua xác nhận lỗi thuộc về Gian hàng (Mức độ ảnh hưởng {dmg}%)."
        )
        action_plan = f"Hoàn trả 100% ({int(d['refund_amount']):,} Xu) vào Ví Người mua hoặc buộc Shop đổi mới/giao bù trong 24h."
    elif "TRA_HANG" in wf_code or "GIAO_CHAM" in wf_code or "THAT_LAC" in wf_code or accused == "shipper" or delay >= 24:
        score = 91
        level = f"Sự Cố Vận Chuyển & Giao Hàng ({wf_code})"
        violated = [1, 3, 5]
        rationale = (
            f"Đối chiếu [{wf['title'] if wf else wf_code}] và ({clauses_summary}): "
            f"Xác nhận sự cố trong khâu vận chuyển (Trễ {delay}h / Hư hại {dmg}%). Shop đã đóng gói đúng quy chuẩn."
        )
        action_plan = f"Đơn vị vận chuyển chịu trách nhiệm bồi thường; Hoàn trả ({int(d['refund_amount']):,} Xu) và tặng Voucher HOATOC50K cho Người mua."
    elif "BOM_HANG" in wf_code:
        score = 18
        level = "Vi Phạm Bom Hàng COD - Bảo Vệ Shop (ACM 1.4)"
        violated = [4, 5]
        rationale = (
            f"Đối chiếu [{wf['title'] if wf else wf_code}] và Điều 14: "
            f"Bưu tá đã liên hệ giao hàng nhiều lần nhưng người mua từ chối nhận hàng COD không có lý do chính đáng."
        )
        action_plan = "Bác khiếu nại của người mua; Quỹ Bảo hiểm Sàn tài trợ 100% phí hoàn kho cho Shop và khóa quyền đặt COD của khách vi phạm."
    else:
        score = 14
        level = "Bác Đơn Gian Lận - Bảo Vệ Shop (ACM 1.4)"
        violated = [4, 5]
        rationale = (
            f"Đối chiếu [{wf['title'] if wf else wf_code}] và Điều 18: "
            f"Người mua không có video mở hộp nguyên niêm phong, mã Serial không khớp với video xuất kho của Shop."
        )
        action_plan = f"Bác bỏ yêu cầu hoàn tiền; Giải ngân 100% ({int(d['refund_amount']):,} Xu) cho Shop."

    sys_prompt = (
        "Bạn là Trọng tài AI của sàn Nivida. Hãy trả về JSON gồm: score (0-100), level, rationale, action_plan, violated_rules (mảng số từ 1-5) "
        f"dựa trên Quy trình {wf_code} và các điều khoản {clauses_summary}."
    )
    try:
        raw_ai = call_groq_with_fallback(sys_prompt, json.dumps(d, ensure_ascii=False), force_json=True)
        parsed = json.loads(raw_ai)
        score = int(parsed.get("score", score))
        level = parsed.get("level", level)
        rationale = parsed.get("rationale", rationale)
        action_plan = parsed.get("action_plan", action_plan)
        violated = parsed.get("violated_rules", violated)
    except Exception:
        pass

    execute_db(
        """UPDATE disputes
           SET ai_score = ?, ai_level = ?, ai_rationale = ?, ai_action_plan = ?, ai_violated_rules = ?
           WHERE id = ?""",
        (score, level, rationale, action_plan, json.dumps(violated), dispute_id)
    )
    execute_db(
        "INSERT INTO ai_logs (user_name, context_type, prompt_text, response_text) VALUES ('Trọng tài AI', 'dispute_eval', ?, ?)",
        (f"Vụ {dispute_id} ({wf_code}): {d['reason']}", f"Điểm rủi ro {score}% - {action_plan}")
    )
    return jsonify({
        "dispute_id": dispute_id,
        "ai_score": score,
        "ai_level": level,
        "ai_rationale": rationale,
        "ai_action_plan": action_plan,
        "ai_violated_rules": violated
    })


@bp.route("/disputes/<int:dispute_id>/verdict", methods=["POST"])
def submit_admin_verdict(dispute_id):
    data = request.get_json() or {}
    verdict = data.get("verdict", "refund_buyer")
    d = query_db("SELECT * FROM disputes WHERE id = ?", (dispute_id,), one=True)
    if not d:
        return jsonify({"error": "Không tìm thấy hồ sơ tranh chấp"}), 404

    refund_xu = float(d.get("refund_amount") or 0)
    if verdict == "refund_buyer":
        execute_db("UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?", (refund_xu, d["buyer_id"]))
        execute_db("UPDATE disputes SET status = 'resolved_refund' WHERE id = ?", (dispute_id,))
        execute_db("UPDATE orders SET status = 'refunded', escrow_status = 'refunded' WHERE id = ?", (d["order_id"],))
        verdict_msg = f"PHÁN QUYẾT CUỐI CÙNG: Hoàn trả 100% ({int(refund_xu):,} Xu) về Ví Xu của Khách hàng!"
    elif verdict == "shipper_compensate":
        execute_db("UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?", (refund_xu, d["buyer_id"]))
        execute_db("UPDATE disputes SET status = 'resolved_shipper' WHERE id = ?", (dispute_id,))
        execute_db("UPDATE orders SET status = 'completed', escrow_status = 'released' WHERE id = ?", (d["order_id"],))
        verdict_msg = f"PHÁN QUYẾT CUỐI CÙNG: Đơn vị vận chuyển bồi thường 100% ({int(refund_xu):,} Xu) cho Khách hàng & Thanh toán cho Shop!"
    else:
        execute_db("UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?", (refund_xu, d["seller_id"]))
        execute_db("UPDATE disputes SET status = 'rejected_claim' WHERE id = ?", (dispute_id,))
        execute_db("UPDATE orders SET status = 'completed', escrow_status = 'released' WHERE id = ?", (d["order_id"],))
        verdict_msg = f"PHÁN QUYẾT CUỐI CÙNG: Bác khiếu nại / Xử lý Bom hàng - Bảo vệ quyền lợi hợp pháp ({int(refund_xu):,} Xu) của Shop!"

    execute_db(
        "INSERT INTO dispute_messages (dispute_id, sender_role, sender_name, message) VALUES (?, 'admin', 'Phán Quyết Trọng Tài Admin', ?)",
        (dispute_id, verdict_msg)
    )
    return jsonify({"message": verdict_msg})


@bp.route("/users", methods=["GET"])
def list_all_users():
    return jsonify(query_db("SELECT id, username, full_name, email, role, wallet_balance FROM users ORDER BY id ASC"))


@bp.route("/users/<int:uid>/role", methods=["PUT"])
def update_user_admin_status(uid):
    data = request.get_json() or {}
    role = data.get("role", "user")
    execute_db("UPDATE users SET role = ? WHERE id = ?", (role, uid))
    return jsonify({"message": "Đã cập nhật quyền người dùng"})


def get_or_create_store_session(buyer_id, buyer_name, seller_id):
    row = query_db(
        "SELECT * FROM store_chat_sessions WHERE buyer_id = ? AND seller_id = ?",
        (buyer_id, seller_id),
        one=True
    )
    if row:
        return row
    sid = execute_db(
        "INSERT INTO store_chat_sessions (buyer_id, buyer_name, seller_id, chat_mode) VALUES (?, ?, ?, 'ai')",
        (buyer_id, buyer_name, seller_id)
    )
    return query_db("SELECT * FROM store_chat_sessions WHERE id = ?", (sid,), one=True)


@bp.route("/store-chat/history", methods=["GET"])
def get_store_chat_history():
    buyer_id = int(request.args.get("buyer_id", 1))
    buyer_name = request.args.get("buyer_name", "Khách hàng")
    seller_id = int(request.args.get("seller_id", 1))
    sess = get_or_create_store_session(buyer_id, buyer_name, seller_id)
    msgs = query_db("SELECT * FROM store_chat_messages WHERE session_id = ? ORDER BY id ASC", (sess["id"],))
    return jsonify({"session": sess, "messages": msgs})


@bp.route("/store-chat/sessions", methods=["GET"])
def list_seller_chat_sessions():
    seller_id = request.args.get("seller_id", "1")
    role = request.args.get("role", "seller")
    if role == "admin":
        rows = query_db(
            """SELECT s.*, COALESCE(u.company_name, u.full_name, 'Shop') as seller_store_name
               FROM store_chat_sessions s
               LEFT JOIN users u ON s.seller_id = u.id
               ORDER BY s.updated_at DESC"""
        )
    else:
        rows = query_db(
            """SELECT s.*, COALESCE(u.company_name, u.full_name, 'Shop') as seller_store_name
               FROM store_chat_sessions s
               LEFT JOIN users u ON s.seller_id = u.id
               WHERE s.seller_id = ?
               ORDER BY s.updated_at DESC""",
            (seller_id,)
        )
    return jsonify(rows)


@bp.route("/store-chat/session/<int:session_id>", methods=["GET"])
def get_single_chat_session(session_id):
    sess = query_db(
        """SELECT s.*, COALESCE(u.company_name, u.full_name, 'Shop') as seller_store_name
           FROM store_chat_sessions s
           LEFT JOIN users u ON s.seller_id = u.id
           WHERE s.id = ?""",
        (session_id,),
        one=True
    )
    msgs = query_db("SELECT * FROM store_chat_messages WHERE session_id = ? ORDER BY id ASC", (session_id,))
    return jsonify({"session": sess, "messages": msgs})


@bp.route("/store-chat/session/<int:session_id>/mode", methods=["PUT"])
def switch_chat_session_mode(session_id):
    data = request.get_json() or {}
    mode = data.get("chat_mode", "ai")
    execute_db("UPDATE store_chat_sessions SET chat_mode = ? WHERE id = ?", (mode, session_id))
    return jsonify({"message": "Đã chuyển chế độ hội thoại"})


@bp.route("/store-chat/seller-reply", methods=["POST"])
def seller_human_reply():
    data = request.get_json() or {}
    session_id = data.get("session_id")
    seller_name = data.get("seller_name", "Chủ Shop")
    message = data.get("message", "").strip()
    if not session_id or not message:
        return jsonify({"error": "Thiếu thông tin"}), 400
    execute_db(
        "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message) VALUES (?, 'seller', ?, ?)",
        (session_id, seller_name, message)
    )
    execute_db("UPDATE store_chat_sessions SET chat_mode = 'human', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (session_id,))
    return jsonify({"message": "Đã gửi phản hồi"})


@bp.route("/store-chat/send", methods=["POST"])
def send_store_chat_message():
    data = request.get_json() or {}
    buyer_id = int(data.get("buyer_id", 1))
    buyer_name = data.get("buyer_name", "Khách hàng")
    seller_id = int(data.get("seller_id", 1))
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Tin nhắn trống"}), 400

    sess = get_or_create_store_session(buyer_id, buyer_name, seller_id)
    execute_db(
        "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message) VALUES (?, 'buyer', ?, ?)",
        (sess["id"], buyer_name, message)
    )

    if sess["chat_mode"] == "human":
        return jsonify({"mode": "human", "reply": None})

    seller_info = query_db("SELECT company_name, full_name FROM users WHERE id = ?", (seller_id,), one=True) or {}
    store_name = seller_info.get("company_name") or seller_info.get("full_name") or "Gian hàng Nivida"
    try:
        reply = call_groq_with_fallback(
            f"Bạn là trợ lý CSKH của {store_name} trên sàn Nivida. Tư vấn lịch sự bằng đơn vị Xu.",
            message,
            force_json=False
        )
    except Exception:
        reply = f"Chào {buyer_name}, {store_name} đã nhận tin nhắn của bạn! Sản phẩm có sẵn theo đơn vị Chiếc/Set và được bảo hành chính hãng tại Shop!"

    execute_db(
        "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message) VALUES (?, 'ai', ?, ?)",
        (sess["id"], f"🤖 AI {store_name}", reply)
    )
    return jsonify({"mode": "ai", "reply": reply})


DEFAULT_21_QA_BUGS = [
    ("BUG-01", "TC-01", "Minigame Vòng Quay", "Hết lượt quay (spins_left = 0) nhưng bấm Quay vẫn nhận được quà và Xu", "Đã chặn kiểm tra spins_left <= 0 tại API /api/minigame/wheel/spin trước khi quay"),
    ("BUG-02", "TC-02", "Nông Trại Voucher", "Thu hoạch cây Voucher khi tiến độ chăm sóc chưa đạt 100%", "Đã khóa điều kiện growth_stage >= 100 mới cấp mã Voucher về ví"),
    ("BUG-03", "TC-03", "Kho Voucher", "Một tài khoản bấm Lưu trùng lặp 1 mã Voucher khởi nghiệp nhiều lần", "Đã thêm ràng buộc UNIQUE(user_id, voucher_code) trong bảng user_vouchers"),
    ("BUG-04", "TC-04", "Thanh Toán Voucher", "Áp dụng được Voucher khi tổng tiền giỏ hàng thấp hơn đơn tối thiểu (min_order_value)", "Đã kiểm tra subtotal >= min_order_value ở cả Checkout JS và Backend API"),
    ("BUG-05", "TC-05", "VietQR & Hóa Đơn", "Chọn chuyển khoản ngân hàng nhưng chưa quét QR/Hóa đơn vẫn tạo đơn thành công", "Đã bắt buộc cờ xác nhận __bankTransferConfirmed hoặc mã biên lai QR hợp lệ"),
    ("BUG-06", "TC-06", "Giỏ Hàng", "Cho phép chỉnh số lượng sản phẩm âm hoặc bằng 0 làm sai lệch tổng tiền", "Đã ép Math.max(1, qty) ở Frontend và kiểm tra quantity >= 1 tại Backend"),
    ("BUG-07", "TC-07", "Tồn Kho (Stock)", "Khách đặt mua số lượng lớn hơn số lượng tồn kho thực tế của Shop", "Đã đối chiếu stock hiện hành trong giao dịch SQLite trước khi trừ kho"),
    ("BUG-08", "TC-08", "Cam Kết Giao Hàng SLA", "Đơn hàng giao trễ hạn cam kết nhưng không tự động cấp Voucher đền bù HOATOC50K", "Đã tự động sinh mã HOATOC50K vào ví khách hàng ngay khi phát hiện trễ SLA"),
    ("BUG-09", "TC-09", "Đánh Giá Sản Phẩm", "Không hiển thị lịch sử thay đổi giá và chính sách bảo hành trên trang chi tiết", "Đã tích hợp bảng product_policy_history và 6 tiêu chí minh bạch 100%"),
    ("BUG-10", "TC-10", "Kênh Người Bán", "Chủ Shop sửa Giá / Đơn vị tính / Bảo hành nhưng không ghi log phiên bản", "Đã tự động tăng version và lưu vết cũ -> mới trong hàm update_product"),
    ("BUG-11", "TC-11", "Yêu Thích (Wishlist)", "Khi Shop giảm giá sản phẩm đang nằm trong Wishlist nhưng không báo cho người mua", "Đã kích hoạt trigger_wishlist_price_drop_notifications khi new_price < old_price"),
    ("BUG-12", "TC-12", "PC Builder (Socket)", "Chọn CPU Intel LGA1700 ghép với Mainboard AMD AM5 nhưng không cảnh báo xung đột", "Đã đối chiếu cpu.socket !== mainboard.socket ở cả UI và API /check-bottleneck"),
    ("BUG-13", "TC-13", "PC Builder (Nguồn PSU)", "Tổng TDP cấu hình vượt quá công suất nguồn PSU nhưng không cảnh báo nâng cấp", "Đã tính recommended_psu = total_tdp * 1.35 và cảnh báo trực tiếp"),
    ("BUG-14", "TC-14", "Trọng Tài AI (Dispute)", "AI tự động giải ngân hoàn tiền đơn giá trị cao mà không qua Admin phê duyệt", "Đã áp dụng cơ chế Human-in-the-loop bắt buộc Admin duyệt phán quyết cuối"),
    ("BUG-15", "TC-15", "Pháp Lý & Điều Khoản", "Admin cập nhật Điều khoản sàn nhưng không gửi thông báo & email cho thành viên", "Đã tích hợp broadcast_legal_update_notification qua Google SMTP & Hộp thư sàn"),
    ("BUG-16", "TC-16", "Bảo Mật Khóa AI", "Không lưu được đồng thời Google Gemini API Key (AIza...) và Google Email App Password", "Đã mở rộng bảng ai_settings hỗ trợ song song Groq, Gemini và Gmail SMTP Key"),
    ("BUG-17", "TC-17", "Trợ Lý Mèo AI", "Mèo AI chỉ phản hồi chữ mà không lao tới bắt thẻ sản phẩm thực tế trên màn hình vào giỏ", "Đã lập trình hiệu ứng Mèo AI phóng tới tọa độ .nv-product-card và gắp vào Giỏ hàng"),
    ("BUG-18", "TC-18", "Bộ Lọc Trang Chủ", "Lọc theo phân hạng Shop Mall / Yêu Thích hoặc Khoảng giá trả về sai danh sách", "Đã đồng bộ tham số shop_tier, min_price, max_price, min_rating trong loadProducts"),
    ("BUG-19", "TC-19", "So Sánh 2 Luồng", "Khay so sánh không tách biệt rõ nguồn từ Giỏ hàng và nguồn từ Danh sách Yêu thích", "Đã đồng bộ khay đối chiếu 2 luồng (Yêu thích & Giỏ hàng) trực quan"),
    ("BUG-20", "TC-20", "Nhiệm Vụ 30 Giây", "Bộ đếm 30 giây xem sản phẩm vẫn chạy ngầm khi người dùng chuyển sang tab khác", "Đã kiểm tra if (document.hidden) return; trong bộ đếm initBrowse30sMissionTracker"),
    ("BUG-21", "TC-21", "Nhật Ký Kiểm Thử QA", "Server không ghi nhận mã vết X-QA-TC-ID để đội QA đối chiếu log HTTP thực tế", "Đã tích hợp capture_server_request_log lưu đầy đủ X-QA-TC-ID và thời gian ms")
]

def ensure_qa_bug_matrix_table():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS qa_bug_matrix (
            bug_code TEXT PRIMARY KEY,
            tc_id TEXT,
            module_name TEXT,
            bug_title TEXT,
            fix_description TEXT,
            is_bug_active INTEGER DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute("SELECT COUNT(*) FROM qa_bug_matrix")
    if int(cursor.fetchone()[0] or 0) == 0:
        for b_code, tc_id, mod_name, b_title, fix_desc in DEFAULT_21_QA_BUGS:
            cursor.execute(
                """
                INSERT INTO qa_bug_matrix (bug_code, tc_id, module_name, bug_title, fix_description, is_bug_active)
                VALUES (?, ?, ?, ?, ?, 0)
                """,
                (b_code, tc_id, mod_name, b_title, fix_desc)
            )
    conn.commit()
    conn.close()

@bp.route("/qa-bug-matrix", methods=["GET"])
def get_qa_bug_matrix():
    ensure_qa_bug_matrix_table()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM qa_bug_matrix ORDER BY bug_code ASC")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    fixed_count = sum(1 for r in rows if int(r.get("is_bug_active") or 0) == 0)
    return jsonify({
        "ok": True,
        "total_bugs": len(rows),
        "fixed_count": fixed_count,
        "active_bug_count": len(rows) - fixed_count,
        "bugs": rows
    }), 200

@bp.route("/qa-bug-matrix/toggle", methods=["POST"])
def toggle_qa_bug_matrix():
    ensure_qa_bug_matrix_table()
    data = request.get_json(silent=True) or {}
    mode = (data.get("mode") or "").strip()
    bug_code = (data.get("bug_code") or "").strip()
    conn = get_db()
    cursor = conn.cursor()
    if mode == "fix_all":
        cursor.execute("UPDATE qa_bug_matrix SET is_bug_active = 0, updated_at = CURRENT_TIMESTAMP")
    elif mode == "reproduce_all":
        cursor.execute("UPDATE qa_bug_matrix SET is_bug_active = 1, updated_at = CURRENT_TIMESTAMP")
    elif bug_code:
        cursor.execute("SELECT is_bug_active FROM qa_bug_matrix WHERE bug_code = ?", (bug_code,))
        r = cursor.fetchone()
        if r:
            new_val = 0 if int(r[0] or 0) == 1 else 1
            if "is_bug_active" in data:
                new_val = 1 if data.get("is_bug_active") else 0
            cursor.execute(
                "UPDATE qa_bug_matrix SET is_bug_active = ?, updated_at = CURRENT_TIMESTAMP WHERE bug_code = ?",
                (new_val, bug_code)
            )
    conn.commit()
    conn.close()
    return get_qa_bug_matrix()


@bp.route("/disputes/<int:dispute_id>/ai-triage", methods=["POST"])
def ai_triage_single_dispute(dispute_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM disputes WHERE id = ?", (dispute_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Không tìm thấy hồ sơ khiếu nại"}), 404
    disp = dict(row)
    sys_prompt = "Bạn là Trọng tài AI công tâm của sàn Nivida Store. Hãy đối chiếu khiếu nại với 10 SOP và đề xuất phán quyết ngắn gọn."
    ai_verdict, _ = call_groq_with_fallback(sys_prompt, json.dumps(disp, ensure_ascii=False), force_json=False)
    if not ai_verdict:
        ai_verdict = f"🤖 [Trọng Tài AI - SOP #04]: Đề xuất bảo vệ quyền lợi người mua cho hồ sơ #{dispute_id}, yêu cầu Admin phê duyệt cuối."
    try:
        cursor.execute("UPDATE disputes SET ai_suggestion = ? WHERE id = ?", (ai_verdict, dispute_id))
        conn.commit()
    except Exception:
        pass
    conn.close()
    return jsonify({"ok": True, "dispute_id": dispute_id, "ai_suggestion": ai_verdict, "message": "Đã chạy Trọng tài AI phân tích khiếu nại!"}), 200


@bp.route("/disputes/<int:dispute_id>/resolve", methods=["POST"])
def resolve_single_dispute(dispute_id):
    data = request.get_json(silent=True) or {}
    decision = (data.get("decision") or "resolved").strip()
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE disputes SET status = 'resolved' WHERE id = ?", (dispute_id,))
        conn.commit()
    except Exception:
        pass
    conn.close()
    return jsonify({"ok": True, "dispute_id": dispute_id, "decision": decision, "message": f"Đã phê duyệt phán quyết [{decision}]!"}), 200

