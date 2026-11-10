import re
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from database.db_manager import get_db, query_db, execute_db
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

bp = Blueprint("legal_service", __name__)


def get_timestamps(delay_days=3):
    now = datetime.now()
    eff = now + timedelta(days=int(delay_days))
    return now.strftime("%H:%M %d/%m/%Y"), eff.strftime("%H:%M %d/%m/%Y")


def ensure_legal_notification_table():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS user_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            notif_type TEXT DEFAULT 'legal_update',
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            product_id INTEGER DEFAULT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS legal_email_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            article_code TEXT,
            recipient_email TEXT,
            audience TEXT,
            delivery_mode TEXT,
            status TEXT,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


@bp.route("/email-logs", methods=["GET"])
def get_legal_email_audit_logs():
    ensure_legal_notification_table()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM legal_email_logs ORDER BY id DESC LIMIT 50")
    logs = [dict(r) for r in cursor.fetchall()]
    cursor.execute("SELECT COUNT(*) FROM user_notifications WHERE notif_type = 'legal_update'")
    notif_count = int(cursor.fetchone()[0] or 0)
    conn.close()
    return jsonify({
        "ok": True,
        "email_logs": logs,
        "total_broadcast_notifications": notif_count
    }), 200


def broadcast_legal_update_notification(article_code, title, audience, version, effective_date, change_note):
    ensure_legal_notification_table()
    conn = get_db()
    cursor = conn.cursor()
    if audience == "seller":
        cursor.execute("SELECT id, email, full_name FROM users WHERE role IN ('seller', 'admin')")
        aud_label = "Người Bán (Shop)"
    elif audience == "buyer":
        cursor.execute("SELECT id, email, full_name FROM users WHERE role IN ('buyer', 'admin')")
        aud_label = "Người Mua Hàng"
    else:
        cursor.execute("SELECT id, email, full_name FROM users")
        aud_label = "Toàn bộ Thành viên & Đạo đức AI"
    users = [dict(r) for r in cursor.fetchall()]
    notif_title = f"⚖️ Cập nhật Điều khoản {article_code} (v{version}) - Hiệu lực: {effective_date}"
    notif_msg = (
        f"Điều khoản [{article_code}: {title}] dành cho {aud_label} vừa được cập nhật lên phiên bản v{version}. "
        f"Ghi chú sửa đổi: {change_note or 'Chuẩn hóa quy định minh bạch sàn'}. "
        f"Thời điểm có hiệu lực: {effective_date}."
    )
    for u in users:
        cursor.execute(
            """
            INSERT INTO user_notifications (user_id, notif_type, title, message, is_read)
            VALUES (?, 'legal_update', ?, ?, 0)
            """,
            (u["id"], notif_title, notif_msg)
        )
    cursor.execute("SELECT * FROM ai_settings WHERE id = 1")
    ai_row = cursor.fetchone()
    ai_cfg = dict(ai_row) if ai_row else {}
    sender_email = (ai_cfg.get("google_mail_sender") or "").strip()
    app_password = (ai_cfg.get("google_app_password") or "").strip()
    enable_email = int(ai_cfg.get("enable_legal_email_notify", 1) or 1)
    if enable_email:
        smtp_ready = bool(sender_email and app_password and "@" in sender_email)
        for u in users:
            recipient = (u.get("email") or "").strip()
            if not recipient or "@" not in recipient:
                continue
            delivery_mode = "GOOGLE_SMTP_KEY" if smtp_ready else "SIMULATED_EMAIL_QUEUE"
            delivery_status = "sent"
            if smtp_ready:
                try:
                    mime_msg = MIMEMultipart("alternative")
                    mime_msg["Subject"] = notif_title
                    mime_msg["From"] = sender_email
                    mime_msg["To"] = recipient
                    html_body = f"""
                    <div style="font-family:Arial,sans-serif;padding:18px;border:2px solid rgb(118,185,0);border-radius:10px;">
                        <h3 style="color:rgb(118,185,0);margin-top:0;">THÔNG BÁO CẬP NHẬT ĐIỀU KHOẢN - NVIDIA STORE</h3>
                        <p>Xin chào <strong>{u.get('full_name') or recipient}</strong>,</p>
                        <p>{notif_msg}</p>
                        <p style="font-size:12px;color:rgb(100,116,139);">Email tự động từ hệ thống Pháp lý & Minh bạch Nivida Store.</p>
                    </div>
                    """
                    mime_msg.attach(MIMEText(html_body, "html", "utf-8"))
                    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=6) as server:
                        server.login(sender_email, app_password)
                        server.sendmail(sender_email, [recipient], mime_msg.as_string())
                except Exception:
                    delivery_mode = "GOOGLE_KEY_FALLBACK_LOG"
                    delivery_status = "logged_fallback"
            cursor.execute(
                """
                INSERT INTO legal_email_logs (article_code, recipient_email, audience, delivery_mode, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (article_code, recipient, audience, delivery_mode, delivery_status)
            )
    conn.commit()
    conn.close()
    return len(users)


def classify_clause_audience(chapter, article_code, title, content):
    combined = f"{chapter} {article_code} {title} {content}".lower()

    if any(k in combined for k in ("acm", "ieee", "đạo đức", "nguyên tắc")):
        return "ethics"

    m = re.search(r"điều\s+(\d+)", f"{article_code} {title}".lower())
    art_num = int(m.group(1)) if m else 0

    seller_title_kws = (
        "người bán", "gian hàng", "nhà bán", "seller", "thuế", "khấu trừ",
        "hàng giả", "đăng bán", "xuất kho", "đối tác bán hàng", "kyc"
    )
    buyer_title_kws = (
        "người mua", "khách hàng", "người tiêu dùng", "buyer", "đặt hàng",
        "thanh toán", "nhận hàng", "đổi trả", "hoàn tiền", "bảo hành", "đồng kiểm"
    )

    title_lower = f"{chapter} {title}".lower()
    if any(k in title_lower for k in seller_title_kws) and "người mua" not in title_lower:
        return "seller"
    if any(k in title_lower for k in buyer_title_kws) and "người bán" not in title_lower:
        return "buyer"

    if art_num in (4, 7, 8, 9, 10, 11, 16, 17):
        return "seller"
    if art_num in (3, 5, 6, 12, 13, 14, 15, 18):
        return "buyer"

    seller_score = sum(1 for k in seller_title_kws if k in combined)
    buyer_score = sum(1 for k in buyer_title_kws if k in combined)
    if seller_score > buyer_score and seller_score >= 2:
        return "seller"
    if buyer_score > seller_score and buyer_score >= 2:
        return "buyer"

    return "all"


def ensure_legal_clauses_classified():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, chapter, article_code, title, audience, content FROM legal_clauses ORDER BY id ASC")
    rows = cur.fetchall()

    now_str, eff_str = get_timestamps(3)

    if not rows:
        default_clauses = [
            ("I. PHẦN MỞ ĐẦU & ĐỊNH NGHĨA", "Điều 1", "Chấp thuận và Phạm vi áp dụng", "all",
             "Chào mừng bạn đến với Nền tảng Thương mại điện tử Nivida. Khi truy cập và sử dụng dịch vụ, bạn xác nhận đã đọc, hiểu và đồng ý với các quy định của Nền tảng."),
            ("I. PHẦN MỞ ĐẦU & ĐỊNH NGHĨA", "Điều 2", "Giải thích thuật ngữ", "all",
             "Đơn vị Xu trên sàn được dùng để khấu trừ trực tiếp vào giá trị đơn hàng cùng với Mã giảm giá Voucher."),
            ("II. QUY ĐỊNH DÀNH CHO NGƯỜI MUA", "Điều 3", "Quyền lợi và Nghĩa vụ của Người Mua", "buyer",
             "Người mua được tự do xem sản phẩm, thêm vào giỏ hàng, tham gia Nông trại Cây Voucher và được bảo vệ 100% giá trị thanh toán cho đến khi nhận hàng thành công."),
            ("II. QUY ĐỊNH DÀNH CHO NGƯỜI MUA", "Điều 5", "Chính sách Kiểm tra hàng, Đổi trả & Hoàn Xu cho Người Mua", "buyer",
             "Người mua có quyền đồng kiểm khi nhận hàng và yêu cầu đổi trả / hoàn 100% Xu trong vòng 07 ngày nếu sản phẩm lỗi kỹ thuật, vỡ hỏng hoặc giao sai đơn vị tính (Chiếc/Cái/Set/Bộ)."),
            ("II. QUY ĐỊNH DÀNH CHO NGƯỜI MUA", "Điều 6", "Chính sách Đền bù Giao hàng Chậm cho Người Mua", "buyer",
             "Trường hợp đơn hàng giao trễ hơn thời gian dự kiến, Sàn sẽ tiến hành điều tra nguyên nhân với đơn vị vận chuyển và tặng ngay Voucher Ship Hỏa Tốc (HOATOC50K) cho đơn tiếp theo của Người mua."),
            ("III. QUY ĐỊNH DÀNH CHO NGƯỜI BÁN (GIAN HÀNG)", "Điều 4", "Điều kiện Mở Gian hàng & Phân hạng Shop", "seller",
             "Người bán được phép tùy chỉnh màu sắc thương hiệu, khẩu hiệu, chính sách bảo hành riêng của Shop và đăng ký nâng hạng lên Shop Yêu Thích hoặc Shop Mall chính hãng."),
            ("III. QUY ĐỊNH DÀNH CHO NGƯỜI BÁN (GIAN HÀNG)", "Điều 7", "Nghĩa vụ Đóng gói Đúng Định lượng & Bàn giao Vận chuyển của Người Bán", "seller",
             "Người bán phải xác nhận nhận đơn, đóng gói đúng phân loại đơn vị tính (Chiếc, Cái, Set, Bộ, Hộp) và bàn giao cho đơn vị vận chuyển kèm Mã vận đơn đúng thời hạn cam kết."),
            ("III. QUY ĐỊNH DÀNH CHO NGƯỜI BÁN (GIAN HÀNG)", "Điều 9", "Bảo vệ Người Bán trước hành vi Bom hàng COD & Tráo hàng", "seller",
             "Nền tảng bảo vệ quyền lợi hợp pháp của Người bán: hỗ trợ 100% phí hoàn kho nếu khách bom hàng COD và từ chối hoàn tiền nếu người mua gian lận tráo hàng khác mã Serial."),
            ("IV. BỘ QUY TẮC ĐẠO ĐỨC AI & MINH BẠCH (ACM / IEEE)", "Nguyên tắc 1", "Công bằng, Minh bạch và Không thiên vị (ACM 1.4)", "ethics",
             "Hệ thống gợi ý sản phẩm và hỗ trợ phân xử tranh chấp hoạt động dựa trên dữ liệu thực tế, không thiên vị và luôn đặt dưới sự giám sát cuối cùng của Quản trị viên con người."),
            ("IV. BỘ QUY TẮC ĐẠO ĐỨC AI & MINH BẠCH (ACM / IEEE)", "Nguyên tắc 2", "Bảo vệ Dữ liệu và Quyền riêng tư người dùng (IEEE 3)", "ethics",
             "Mọi thông tin tài khoản, sổ địa chỉ và lịch sử giao dịch của người dùng đều được bảo mật tuyệt đối trên hệ thống.")
        ]
        for ch, code, title, aud, content in default_clauses:
            cur.execute(
                """INSERT INTO legal_clauses (doc_group, chapter, article_code, title, audience, content, version, updated_at, effective_date)
                   VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)""",
                ("ethics" if aud == "ethics" else "terms", ch, code, title, aud, content, now_str, eff_str)
            )
        conn.commit()
        conn.close()
        return

    for r in rows:
        new_content = (r["content"] or "").replace("Nvidia Sales Manager", "Nivida").replace("Nvidia Store", "Nivida")
        new_title = (r["title"] or "").replace("Nvidia Sales Manager", "Nivida").replace("Nvidia Store", "Nivida")
        cur_aud = (r["audience"] or "all").strip().lower()
        inferred_aud = classify_clause_audience(r["chapter"] or "", r["article_code"] or "", new_title, new_content)
        final_aud = inferred_aud if cur_aud == "all" and inferred_aud != "all" else cur_aud

        if new_content != r["content"] or new_title != r["title"] or final_aud != r["audience"]:
            cur.execute(
                "UPDATE legal_clauses SET title = ?, content = ?, audience = ? WHERE id = ?",
                (new_title, new_content, final_aud, r["id"])
            )

    conn.commit()
    conn.close()


@bp.route("/clauses", methods=["GET"])
def get_all_clauses():
    ensure_legal_clauses_classified()
    audience = request.args.get("audience", "all").strip().lower()
    chapter = request.args.get("chapter", "").strip()
    q = request.args.get("q", "").strip()

    sql = "SELECT * FROM legal_clauses WHERE 1=1"
    params = []

    if audience and audience != "all":
        sql += " AND audience = ?"
        params.append(audience)
    if chapter:
        sql += " AND chapter = ?"
        params.append(chapter)
    if q:
        sql += " AND (article_code LIKE ? OR title LIKE ? OR content LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])

    sql += " ORDER BY id ASC"
    clauses = query_db(sql, params)
    for c in clauses:
        c["history"] = query_db(
            "SELECT * FROM legal_clause_history WHERE clause_id = ? ORDER BY id DESC",
            (c["id"],)
        )

    if audience and audience != "all":
        ch_rows = query_db(
            "SELECT DISTINCT chapter FROM legal_clauses WHERE audience = ? ORDER BY id ASC",
            (audience,)
        )
    else:
        ch_rows = query_db("SELECT DISTINCT chapter FROM legal_clauses ORDER BY id ASC")

    chapters = [r["chapter"] for r in ch_rows]
    counts_raw = query_db("SELECT audience, COUNT(*) as cnt FROM legal_clauses GROUP BY audience")
    audience_counts = {r["audience"]: r["cnt"] for r in counts_raw}

    return jsonify({
        "clauses": clauses,
        "chapters": chapters,
        "audience_counts": audience_counts
    })


@bp.route("/clauses", methods=["POST"])
def create_clause():
    data = request.get_json() or {}
    delay_days = int(data.get("delay_days", 3))
    now_str, eff_str = get_timestamps(delay_days)
    chapter = data.get("chapter", "I. QUY ĐỊNH CHUNG").strip()
    article_code = data.get("article_code", "Điều mới").strip()
    title = data.get("title", "").strip()
    content = data.get("content", "").strip()
    audience = data.get("audience", "").strip().lower()
    if not audience or audience == "auto":
        audience = classify_clause_audience(chapter, article_code, title, content)

    cid = execute_db(
        """INSERT INTO legal_clauses (doc_group, chapter, article_code, title, audience, content, version, updated_at, effective_date)
           VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)""",
        (
            "ethics" if audience == "ethics" else data.get("doc_group", "terms"),
            chapter,
            article_code,
            title,
            audience,
            content,
            now_str,
            eff_str
        )
    )
    notified_users = broadcast_legal_update_notification(
        article_code, title, audience, 1, eff_str, data.get("change_note", "Ban hành điều khoản mới")
    )
    return jsonify({
        "message": f"Đã thêm {article_code} (Có hiệu lực từ {eff_str}) & Phát thông báo đặc biệt tới {notified_users} tài khoản!",
        "id": cid,
        "notified_users": notified_users
    })


@bp.route("/clauses/<int:clause_id>", methods=["PUT", "DELETE"])
def modify_clause(clause_id):
    if request.method == "DELETE":
        execute_db("DELETE FROM legal_clause_history WHERE clause_id = ?", (clause_id,))
        execute_db("DELETE FROM legal_clauses WHERE id = ?", (clause_id,))
        return jsonify({"message": "Đã xóa điều khoản"})

    data = request.get_json() or {}
    old = query_db("SELECT * FROM legal_clauses WHERE id = ?", (clause_id,), one=True)
    if not old:
        return jsonify({"error": "Không tìm thấy điều khoản"}), 404

    delay_days = int(data.get("delay_days", 3))
    now_str, eff_str = get_timestamps(delay_days)
    change_note = data.get("change_note", "Cập nhật nội dung điều khoản").strip() or "Cập nhật nội dung điều khoản"

    execute_db(
        """INSERT INTO legal_clause_history (clause_id, version, old_title, old_content, modified_by, modified_at, effective_date, change_note)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            clause_id,
            old["version"],
            old["title"],
            old["content"],
            data.get("modified_by", "Quản trị viên"),
            now_str,
            eff_str,
            change_note
        )
    )

    new_ver = int(old["version"]) + 1
    new_code = data.get("article_code", old["article_code"]).strip()
    new_title = data.get("title", old["title"]).strip()
    new_aud = data.get("audience", old["audience"]).strip().lower()

    execute_db(
        """UPDATE legal_clauses
           SET chapter = ?, article_code = ?, title = ?, audience = ?, content = ?,
               version = ?, updated_at = ?, effective_date = ?
           WHERE id = ?""",
        (
            data.get("chapter", old["chapter"]).strip(),
            new_code,
            new_title,
            new_aud,
            data.get("content", old["content"]).strip(),
            new_ver,
            now_str,
            eff_str,
            clause_id
        )
    )
    notified_users = broadcast_legal_update_notification(
        new_code, new_title, new_aud, new_ver, eff_str, change_note
    )
    return jsonify({
        "message": f"Đã lưu phiên bản v{new_ver} (Hiệu lực vào {eff_str}) & Gửi thông báo pháp lý đặc biệt tới {notified_users} tài khoản!",
        "version": new_ver,
        "notified_users": notified_users
    })


@bp.route("/import-bulk", methods=["POST"])
def import_bulk_clauses():
    data = request.get_json() or {}
    items = data.get("clauses", [])
    delay_days = int(data.get("delay_days", 3))
    now_str, eff_str = get_timestamps(delay_days)

    if not items:
        return jsonify({"error": "Danh sách điều khoản trống"}), 400

    execute_db("DELETE FROM legal_clause_history")
    execute_db("DELETE FROM legal_clauses")

    count = 0
    for c in items:
        ch = c.get("chapter", "I. QUY ĐỊNH CHUNG")
        code = c.get("code") or c.get("article_code") or f"Điều {count + 1}"
        title = c.get("title", "")
        content = c.get("content", "")
        raw_aud = (c.get("audience") or "").strip().lower()
        aud = raw_aud if raw_aud in ("buyer", "seller", "ethics") else classify_clause_audience(ch, code, title, content)

        execute_db(
            """INSERT INTO legal_clauses (doc_group, chapter, article_code, title, audience, content, version, updated_at, effective_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                "ethics" if aud == "ethics" else "terms",
                ch,
                code,
                title,
                aud,
                content,
                int(c.get("version", 1)),
                c.get("updated_at", now_str),
                c.get("effective_date", eff_str)
            )
        )
        count += 1

    notified_users = broadcast_legal_update_notification(
        f"Bộ {count} Điều khoản", "Cập nhật Bộ Điều Khoản Dịch Vụ Toàn Sàn", "all", 1, eff_str, "Đồng bộ văn bản pháp lý mới"
    )
    return jsonify({
        "message": f"Đã nạp thành công {count} điều khoản & Phát thông báo đặc biệt tới {notified_users} người dùng!",
        "notified_users": notified_users
    })
