import json
import urllib.request
import urllib.error
from flask import Blueprint, request, jsonify
from database.db_manager import query_db, execute_db

bp = Blueprint("admin_dispute_service", __name__)

def call_groq_with_fallback(system_prompt, user_content, force_json=False):
    settings = query_db("SELECT * FROM ai_settings WHERE id = 1", one=True) or {}
    if int(settings.get("kill_switch") or 0) == 1:
        raise RuntimeError("Hệ thống AI đang tạm ngưng bởi Kill-Switch của Admin.")

    keys = [
        (settings.get("key_main") or "").strip(),
        (settings.get("key_backup1") or "").strip(),
        (settings.get("key_backup2") or "").strip()
    ]
    active_keys = [k for k in keys if k]
    if not active_keys:
        raise RuntimeError("Chưa cấu hình Groq API Key. Vui lòng bấm nút Cấu hình API Keys để nhập Key.")

    model_name = (settings.get("model_name") or "llama-3.3-70b-versatile").strip()
    last_err = None

    for key in active_keys:
        try:
            payload = {
                "model": model_name,
                "temperature": 0.15,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ]
            }
            if force_json:
                payload["response_format"] = {"type": "json_object"}

            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                    "User-Agent": "NvidiaStore-Microservice/1.0"
                },
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return body["choices"][0]["message"]["content"]
        except Exception as e:
            last_err = str(e)

    raise RuntimeError(f"Tất cả API Key đều lỗi: {last_err}")

@bp.route("/overview", methods=["GET"])
def get_admin_overview():
    users = query_db("SELECT role, COUNT(*) as cnt FROM users GROUP BY role")
    disputes = query_db("SELECT status, COUNT(*) as cnt FROM disputes GROUP BY status")
    accused = query_db("SELECT accused_party, COUNT(*) as cnt FROM disputes GROUP BY accused_party")
    orders_stat = query_db("SELECT COUNT(*) as total_orders, COALESCE(SUM(total_amount), 0) as total_revenue FROM orders", one=True)
    products_stat = query_db("SELECT COUNT(*) as total_products FROM products", one=True)
    ai_cfg = query_db("SELECT id, model_name, system_prompt, kill_switch, key_main, key_backup1, key_backup2 FROM ai_settings WHERE id = 1", one=True)
    logs = query_db("SELECT * FROM ai_logs ORDER BY id DESC LIMIT 30")

    return jsonify({
        "users_by_role": users,
        "disputes_by_status": disputes,
        "disputes_by_party": accused,
        "total_orders": orders_stat["total_orders"] if orders_stat else 0,
        "total_revenue": orders_stat["total_revenue"] if orders_stat else 0,
        "total_products": products_stat["total_products"] if products_stat else 0,
        "ai_settings": ai_cfg,
        "ai_logs": logs
    })

@bp.route("/ai-config", methods=["PUT"])
def update_ai_config():
    data = request.get_json() or {}
    execute_db(
        """UPDATE ai_settings
           SET key_main = ?, key_backup1 = ?, key_backup2 = ?,
               model_name = ?, system_prompt = ?, kill_switch = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = 1""",
        (
            data.get("key_main", "").strip(),
            data.get("key_backup1", "").strip(),
            data.get("key_backup2", "").strip(),
            data.get("model_name", "llama-3.3-70b-versatile").strip(),
            data.get("system_prompt", "").strip(),
            1 if data.get("kill_switch") else 0
        )
    )
    return jsonify({"message": "Đã lưu cấu hình AI hệ thống"})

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
        reply = "⚠️ Hệ thống Trợ lý AI hiện đang tạm khóa bởi Quản trị viên (Kill-Switch Active). Vui lòng để lại lời nhắn cho CSKH."
        execute_db(
            "INSERT INTO ai_logs (user_name, context_type, prompt_text, response_text, oversight_status) VALUES (?, 'chat', ?, ?, 'blocked')",
            (user_name, message, reply)
        )
        return jsonify({"reply": reply})

    sys_prompt = settings.get("system_prompt") or "Bạn là Trợ lý AI của Nvidia Store."
    try:
        reply = call_groq_with_fallback(sys_prompt, message, force_json=False)
    except Exception:
        lower = message.lower()
        if "gpu" in lower or "rtx" in lower or "cấu hình" in lower:
            reply = "Gợi ý từ Nvidia Store: Dòng RTX 4070 Super và RTX 5090 đang có sẵn với bảo hành 36 tháng chính hãng."
        elif "tranh chấp" in lower or "hoàn tiền" in lower or "khiếu nại" in lower:
            reply = "Bạn có thể vào mục Tài khoản -> Đơn mua & Trả hàng để mở hồ sơ tranh chấp. Trọng tài AI và Admin sẽ bảo vệ quyền lợi của bạn."
        else:
            reply = "Cảm ơn bạn đã liên hệ Nvidia Store! Bạn có thể hỏi về GPU, bảo hành hoặc mở yêu cầu hỗ trợ trong trang Hồ sơ."

    execute_db(
        "INSERT INTO ai_logs (user_name, context_type, prompt_text, response_text) VALUES (?, 'chat', ?, ?)",
        (user_name, message, reply)
    )
    return jsonify({"reply": reply})

@bp.route("/disputes", methods=["GET", "POST"])
def handle_disputes():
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
           (order_id, buyer_id, seller_id, accused_party, reason, description, refund_amount,
            buyer_evidence, seller_response, shipper_log, damage_rate, shipper_delay_hours, seller_Defect_history)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            int(data.get("order_id", 101)),
            int(data.get("buyer_id", 1)),
            int(data.get("seller_id", 1)),
            data.get("accused_party", "seller"),
            data.get("reason", "Sản phẩm lỗi kỹ thuật"),
            data.get("description", ""),
            float(data.get("refund_amount", 0)),
            data.get("buyer_evidence", "Có video mở hộp đầy đủ"),
            data.get("seller_response", "Đã đóng gói chống sốc 3 lớp"),
            data.get("shipper_log", "Giao đúng hẹn, kiện hàng nguyên vẹn"),
            int(data.get("damage_rate", 30)),
            int(data.get("shipper_delay_hours", 0)),
            int(data.get("seller_defect_history", 0))
        )
    )
    execute_db(
        "INSERT INTO dispute_messages (dispute_id, sender_role, sender_name, message) VALUES (?, 'buyer', ?, ?)",
        (did, data.get("buyer_name", "Khách hàng"), f"Mở tranh chấp: {data.get('reason')} - {data.get('description')}")
    )
    return jsonify({"message": "Đã tạo hồ sơ tranh chấp thành công", "dispute_id": did})

@bp.route("/disputes/seed-demo", methods=["POST"])
def seed_demo_disputes():
    demo_cases = [
        {
            "order_id": 1001,
            "buyer_id": 1,
            "seller_id": 1,
            "accused_party": "shipper",
            "reason": "Móp méo hộp GPU RTX 4070 Super & cong chân PCIe khi giao hàng",
            "description": "Khách quay video unbox nguyên seal thấy thùng carton bị rách ướt, tản nhiệt GPU bị cong vênh.",
            "refund_amount": 16890000,
            "buyer_evidence": "Video unbox 4K rõ mã vận đơn, biên bản đồng kiểm với bưu tá.",
            "seller_response": "Shop có camera kho lúc bàn giao cho bưu cục GtelPost hộp mới 100%, dán tem vỡ niêm phong.",
            "shipper_log": "Trạm trung chuyển báo va đập kiện hàng lúc phân loại, giao trễ 38 giờ.",
            "damage_rate": 85,
            "shipper_delay_hours": 38,
            "seller_defect_history": 0
        },
        {
            "order_id": 1002,
            "buyer_id": 1,
            "seller_id": 1,
            "accused_party": "seller",
            "reason": "Giao sai phiên bản Bàn phím cơ Custom (Thiếu mạch RGB Hotswap)",
            "description": "Đặt bản Pro RGB Wireless nhưng shop gửi bản thường 1 mode chỉ có LED đơn sắc.",
            "refund_amount": 1290000,
            "buyer_evidence": "Ảnh chụp tem đáy sản phẩm và ảnh chụp màn hình đơn đặt hàng.",
            "seller_response": "Nhân viên kho nhặt nhầm mã SKU trong đợt Flash Sale, xin hỗ trợ đổi mới hoặc hoàn tiền.",
            "shipper_log": "Giao đúng tiến độ trong 18 giờ, ngoại quan nguyên vẹn.",
            "damage_rate": 60,
            "shipper_delay_hours": 0,
            "seller_defect_history": 3
        },
        {
            "order_id": 1003,
            "buyer_id": 1,
            "seller_id": 1,
            "accused_party": "buyer",
            "reason": "Yêu cầu trả hàng hoàn tiền Tai nghe nhưng không có video mở hộp",
            "description": "Khách báo không thích màu tai nghe sau 6 ngày sử dụng, phụ kiện bị thiếu dây sạc.",
            "refund_amount": 1450000,
            "buyer_evidence": "Không cung cấp được video mở hộp, chỉ gửi 1 ảnh chụp mờ.",
            "seller_response": "Sản phẩm đúng mô tả 100%, khách đã bóc seal sử dụng làm trầy xước đệm tai.",
            "shipper_log": "Giao thành công đúng hẹn, khách ký nhận nguyên seal.",
            "damage_rate": 5,
            "shipper_delay_hours": 0,
            "seller_defect_history": 0
        }
    ]

    for c in demo_cases:
        did = execute_db(
            """INSERT INTO disputes
               (order_id, buyer_id, seller_id, accused_party, reason, description, refund_amount,
                buyer_evidence, seller_response, shipper_log, damage_rate, shipper_delay_hours, seller_Defect_history)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                c["order_id"], c["buyer_id"], c["seller_id"], c["accused_party"],
                c["reason"], c["description"], c["refund_amount"], c["buyer_evidence"],
                c["seller_response"], c["shipper_log"], c["damage_rate"],
                c["shipper_delay_hours"], c["seller_defect_history"]
            )
        )
        execute_db(
            "INSERT INTO dispute_messages (dispute_id, sender_role, sender_name, message) VALUES (?, 'buyer', 'Khách Hàng', ?)",
            (did, c["description"])
        )
        execute_db(
            "INSERT INTO dispute_messages (dispute_id, sender_role, sender_name, message) VALUES (?, 'seller', 'Đại diện Shop', ?)",
            (did, c["seller_response"])
        )
        execute_db(
            "INSERT INTO dispute_messages (dispute_id, sender_role, sender_name, message) VALUES (?, 'shipper', 'Đơn vị Vận chuyển', ?)",
            (did, c["shipper_log"])
        )

    return jsonify({"message": "Đã nạp 3 Hồ sơ Tranh chấp mẫu (Khách - Shop - Shipper)!"})

@bp.route("/disputes/<int:dispute_id>/message", methods=["POST"])
def add_dispute_message(dispute_id):
    data = request.get_json() or {}
    execute_db(
        "INSERT INTO dispute_messages (dispute_id, sender_role, sender_name, message) VALUES (?, ?, ?, ?)",
        (dispute_id, data.get("sender_role", "admin"), data.get("sender_name", "Trọng tài Admin"), data.get("message", ""))
    )
    return jsonify({"message": "Đã gửi phản hồi vào phòng phân xử"})

@bp.route("/disputes/<int:dispute_id>/evaluate-ai", methods=["POST"])
def evaluate_dispute_ai(dispute_id):
    d = query_db("SELECT * FROM disputes WHERE id = ?", (dispute_id,), one=True)
    if not d:
        return jsonify({"error": "Không tìm thấy hồ sơ tranh chấp"}), 404

    system_prompt = """Bạn là Trọng tài AI Đạo đức (tuân thủ chuẩn ACM & IEEE) phân xử tranh chấp Thương mại điện tử giữa 3 bên: Khách hàng (Buyer), Người bán (Seller) và Đơn vị vận chuyển (Shipper).
Dựa vào dữ liệu JSON, chấm điểm mức độ lỗi/rủi ro cần hoàn tiền cho khách (0-100) tuân thủ 5 quy tắc:
1. Hư hỏng nặng / Thất lạc (IEEE 3): Nếu damage_rate >= 70 hoặc hàng vỡ nát có video unbox -> Mức độ nghiêm trọng >= 80 (Báo động đỏ - Hoàn tiền 100% cho khách).
2. Lỗi Người bán (ACM 1.3): Giao sai mẫu, hàng lỗi kỹ thuật hoặc seller_defect_history >= 2 -> Nguy cơ cao (>= 70), buộc Shop hoàn tiền.
3. Lỗi Vận chuyển (IEEE 2): Nếu shipper_delay_hours >= 24 hoặc log vận chuyển ghi nhận va đập -> Yêu cầu bên Vận chuyển bồi thường.
4. Chặn trên bảo vệ Shop (ACM 1.4 Công bằng): Nếu buyer_evidence thiếu bằng chứng mở hộp VÀ damage_rate < 15 VÀ seller_defect_history == 0 -> Điểm rủi ro bắt buộc < 25 (An toàn cho Shop, bác bỏ hoàn tiền vô lý).
5. Minh bạch dữ liệu (ACM 1.6): Đưa ra phán quyết khách quan dựa trên chứng cứ.

Trả về đúng định dạng JSON:
{"score": <0-100>, "level": "<An toàn cho Shop|Cảnh báo trung gian|Nguy cơ cao|Báo động đỏ - Hoàn tiền ngay>", "rationale": "<Phân tích rõ lỗi thuộc về Khách, Shop hay Shipper>", "action_plan": "<Đề xuất phán quyết cụ thể cho Trọng tài Admin>", "violated_rules": [<mảng các số từ 1 đến 5>]}"""

    case_payload = {
        "order_id": d["order_id"],
        "accused_party": d["accused_party"],
        "reason": d["reason"],
        "description": d["description"],
        "refund_amount": d["refund_amount"],
        "buyer_evidence": d["buyer_evidence"],
        "seller_response": d["seller_response"],
        "shipper_log": d["shipper_log"],
        "damage_rate": d["damage_rate"],
        "shipper_delay_hours": d["shipper_delay_hours"],
        "seller_defect_history": d["seller_Defect_history"]
    }

    try:
        raw_resp = call_groq_with_fallback(system_prompt, json.dumps(case_payload, ensure_ascii=False), force_json=True)
        parsed = json.loads(raw_resp)
    except Exception:
        violated = []
        score = 20
        level = "An toàn cho Shop"
        if d["damage_rate"] >= 70:
            score = 90
            level = "Báo động đỏ - Hoàn tiền ngay"
            violated.extend([1, 3])
        elif d["seller_Defect_history"] >= 2 or d["damage_rate"] >= 50:
            score = 78
            level = "Nguy cơ cao"
            violated.extend([2, 5])
        else:
            violated.append(4)

        parsed = {
            "score": score,
            "level": level,
            "rationale": f"Đánh giá tự động theo tiêu chuẩn ACM/IEEE: Tỷ lệ hư hại {d['damage_rate']}%, trễ vận chuyển {d['shipper_delay_hours']}h. Bằng chứng: {d['buyer_evidence']}",
            "action_plan": "Hoàn tiền 100% vào Ví Nvidia của khách hàng" if score >= 70 else "Từ chối yêu cầu hoàn tiền, giải ngân cho Shop",
            "violated_rules": violated
        }

    execute_db(
        """UPDATE disputes
           SET ai_score = ?, ai_level = ?, ai_rationale = ?, ai_action_plan = ?, ai_violated_rules = ?
           WHERE id = ?""",
        (
            int(parsed.get("score", 50)),
            parsed.get("level", "Cảnh báo"),
            parsed.get("rationale", ""),
            parsed.get("action_plan", ""),
            json.dumps(parsed.get("violated_rules", [])),
            dispute_id
        )
    )

    execute_db(
        "INSERT INTO ai_logs (user_name, context_type, prompt_text, response_text) VALUES ('Admin Arbitrator', 'dispute_ai', ?, ?)",
        (f"Dispute #{dispute_id}: {d['reason']}", json.dumps(parsed, ensure_ascii=False))
    )

    updated = query_db("SELECT * FROM disputes WHERE id = ?", (dispute_id,), one=True)
    return jsonify(updated)

@bp.route("/disputes/<int:dispute_id>/verdict", methods=["POST"])
def submit_admin_verdict(dispute_id):
    data = request.get_json() or {}
    verdict = data.get("verdict", "refund_buyer")
    note = data.get("note", "")

    d = query_db("SELECT * FROM disputes WHERE id = ?", (dispute_id,), one=True)
    if not d:
        return jsonify({"error": "Không tồn tại hồ sơ"}), 404

    if verdict == "refund_buyer":
        status = "refunded"
        verdict_label = f"Hoàn tiền 100% ({int(d['refund_amount']):,}đ) vào Ví Khách hàng. {note}"
        execute_db("UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?", (d["refund_amount"], d["buyer_id"]))
        execute_db("UPDATE orders SET status = 'refunded' WHERE id = ?", (d["order_id"],))
    elif verdict == "shipper_compensate":
        status = "compensated"
        verdict_label = f"Đơn vị vận chuyển đền bù ({int(d['refund_amount']):,}đ) cho Khách & Shop. {note}"
        execute_db("UPDATE users SET wallet_balance = wallet_balance + ? WHERE id = ?", (d["refund_amount"], d["buyer_id"]))
    else:
        status = "rejected"
        verdict_label = f"Bác bỏ khiếu nại, bảo vệ quyền lợi Người bán. {note}"

    execute_db("UPDATE disputes SET status = ?, admin_verdict = ? WHERE id = ?", (status, verdict_label, dispute_id))
    execute_db(
        "INSERT INTO dispute_messages (dispute_id, sender_role, sender_name, message) VALUES (?, 'admin', '⚖️ Phán Quyết Trọng Tài', ?)",
        (dispute_id, verdict_label)
    )
    return jsonify({"message": "Đã ban hành phán quyết chính thức!", "status": status, "admin_verdict": verdict_label})

@bp.route("/users", methods=["GET"])
def list_all_users():
    rows = query_db("SELECT id, username, full_name, email, role, company_name, wallet_balance, is_locked, is_mall, created_at FROM users ORDER BY id ASC")
    return jsonify(rows)

@bp.route("/users/<int:uid>/status", methods=["PUT"])
def update_user_admin_status(uid):
    data = request.get_json() or {}
    execute_db(
        "UPDATE users SET role = ?, is_locked = ?, is_mall = ? WHERE id = ?",
        (data.get("role", "user"), int(data.get("is_locked", 0)), int(data.get("is_mall", 0)), uid)
    )
    return jsonify({"message": "Đã cập nhật quyền hạn và trạng thái tài khoản (Điều 5)!"})


def get_or_create_store_session(buyer_id, buyer_name, seller_id):
    seller = query_db("SELECT id, full_name, company_name FROM users WHERE id = ?", (seller_id,), one=True)
    store_name = (seller["company_name"] or seller["full_name"]) if seller else "NVIDIA Official Store"
    sess = query_db("SELECT * FROM store_chat_sessions WHERE buyer_id = ? AND seller_id = ?", (buyer_id, seller_id), one=True)
    if not sess:
        sid = execute_db(
            "INSERT INTO store_chat_sessions (buyer_id, buyer_name, seller_id, seller_store_name, chat_mode) VALUES (?, ?, ?, ?, 'ai')",
            (buyer_id, buyer_name, seller_id, store_name)
        )
        sess = query_db("SELECT * FROM store_chat_sessions WHERE id = ?", (sid,), one=True)
    return sess

@bp.route("/store-chat/history", methods=["GET"])
def get_store_chat_history():
    buyer_id = int(request.args.get("buyer_id") or 0)
    seller_id = int(request.args.get("seller_id") or 1)
    sess = get_or_create_store_session(buyer_id, "Khách mua hàng", seller_id)
    msgs = query_db("SELECT * FROM store_chat_messages WHERE session_id = ? ORDER BY id ASC", (sess["id"],))
    return jsonify({"session": sess, "messages": msgs})

@bp.route("/store-chat/sessions", methods=["GET"])
def list_seller_chat_sessions():
    seller_id = request.args.get("seller_id")
    role = request.args.get("role", "seller")
    if role == "admin":
        rows = query_db("SELECT * FROM store_chat_sessions ORDER BY updated_at DESC")
    else:
        rows = query_db("SELECT * FROM store_chat_sessions WHERE seller_id = ? ORDER BY updated_at DESC", (seller_id,))
    return jsonify(rows)

@bp.route("/store-chat/session/<int:session_id>", methods=["GET"])
def get_single_chat_session(session_id):
    sess = query_db("SELECT * FROM store_chat_sessions WHERE id = ?", (session_id,), one=True)
    msgs = query_db("SELECT * FROM store_chat_messages WHERE session_id = ? ORDER BY id ASC", (session_id,))
    return jsonify({"session": sess, "messages": msgs})

@bp.route("/store-chat/session/<int:session_id>/mode", methods=["PUT"])
def switch_chat_session_mode(session_id):
    data = request.get_json() or {}
    mode = data.get("chat_mode", "human")
    execute_db("UPDATE store_chat_sessions SET chat_mode = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (mode, session_id))
    notice = "Đã chuyển sang chế độ Người thật (Chủ Shop) trực tiếp trả lời." if mode == "human" else "Đã bật lại Trợ lý AI tự động hỗ trợ."
    execute_db(
        "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, is_error) VALUES (?, 'system', 'Hệ thống', ?, 0)",
        (session_id, notice)
    )
    return jsonify({"message": notice, "chat_mode": mode})

@bp.route("/store-chat/seller-reply", methods=["POST"])
def seller_human_reply():
    data = request.get_json() or {}
    session_id = int(data.get("session_id"))
    seller_name = data.get("seller_name", "Chủ Shop")
    message = data.get("message", "").strip()

    if message.lower().startswith("/ai"):
        execute_db("UPDATE store_chat_sessions SET chat_mode = 'ai', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (session_id,))
        execute_db(
            "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, is_error) VALUES (?, 'seller', ?, 'Đã chuyển quyền trả lời tự động lại cho AI.', 0)",
            (session_id, f"🏪 {seller_name}")
        )
        return jsonify({"message": "Đã bật lại AI"})

    execute_db("UPDATE store_chat_sessions SET chat_mode = 'human', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (session_id,))
    execute_db(
        "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, is_error) VALUES (?, 'seller', ?, ?, 0)",
        (session_id, f"🏪 {seller_name} (Người thật)", message)
    )
    return jsonify({"message": "Đã gửi phản hồi"})

@bp.route("/store-chat/send", methods=["POST"])
def send_store_chat_message():
    data = request.get_json() or {}
    buyer_id = int(data.get("buyer_id") or 0)
    buyer_name = data.get("buyer_name") or "Khách mua"
    seller_id = int(data.get("seller_id") or 1)
    message = data.get("message", "").strip()

    sess = get_or_create_store_session(buyer_id, buyer_name, seller_id)
    sid = sess["id"]

    execute_db(
        "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, is_error) VALUES (?, 'buyer', ?, ?, 0)",
        (sid, buyer_name, message)
    )

    lower = message.lower()
    if "/human" in lower or "chỉ nói chuyện với người" in lower or "gặp người thật" in lower or "chủ shop" in lower:
        execute_db("UPDATE store_chat_sessions SET chat_mode = 'human', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (sid,))
        handover_msg = f"Đã chuyển sang chế độ NGƯỜI THẬT. Tin nhắn của bạn đã được gửi thẳng tới Hộp thư Kênh Người Bán của [{sess['seller_store_name']}], Chủ Shop sẽ trực tiếp phản hồi!"
        execute_db(
            "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, is_error) VALUES (?, 'seller', '👤 Hệ Thống Chuyển Tiếp', ?, 0)",
            (sid, handover_msg)
        )
        return jsonify({"reply": handover_msg, "chat_mode": "human"})

    if sess["chat_mode"] == "human":
        wait_msg = f"Tin nhắn đã gửi tới người thật tại [{sess['seller_store_name']}]. Vui lòng chờ Chủ Shop phản hồi (hoặc gõ /ai nếu muốn bật lại AI)."
        execute_db(
            "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, is_error) VALUES (?, 'seller', '⏳ Chờ Chủ Shop', ?, 0)",
            (sid, wait_msg)
        )
        return jsonify({"reply": wait_msg, "chat_mode": "human"})

    if lower.startswith("/ai"):
        execute_db("UPDATE store_chat_sessions SET chat_mode = 'ai', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (sid,))

    shop_products = query_db("SELECT name, price, stock, sold_count FROM products WHERE seller_id = ? LIMIT 8", (seller_id,))
    shop_context = f"Bạn là Trợ lý AI của gian hàng '{sess['seller_store_name']}'. Danh sách sản phẩm hiện có của shop: {json.dumps(shop_products, ensure_ascii=False)}. Hãy tư vấn chính xác theo tồn kho và giá của shop."

    try:
        reply = call_groq_with_fallback(shop_context, message, force_json=False)
        execute_db(
            "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, is_error) VALUES (?, 'bot', ?, ?, 0)",
            (sid, f"🤖 AI ({sess['seller_store_name']})", reply)
        )
        return jsonify({"reply": reply, "chat_mode": "ai"})
    except Exception as e:
        err_text = f"Không thể gọi Groq API ({str(e)}). Vui lòng kiểm tra API Key trong Trung tâm Admin hoặc bấm 'Gặp Người Thật' để chat trực tiếp với Chủ Shop!"
        execute_db(
            "INSERT INTO store_chat_messages (session_id, sender_role, sender_name, message, is_error) VALUES (?, 'bot', '⚠️ Báo Lỗi API', ?, 1)",
            (sid, err_text)
        )
        return jsonify({"reply": err_text, "api_error": err_text, "chat_mode": "ai"}), 502