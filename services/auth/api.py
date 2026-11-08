import random
from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from database.db_manager import get_db, query_db, execute_db, ensure_admin_account

bp = Blueprint("auth_service", __name__)

VERIFY_BONUS_XU = 100000
WELCOME_SPIN_TICKETS = 3


def ensure_auth_schema():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(users)")
    cols = {row["name"] for row in cur.fetchall()}
    if "gender" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN gender TEXT DEFAULT 'other'")
    if "dob" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN dob TEXT DEFAULT ''")
    if "spin_tickets" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN spin_tickets INTEGER DEFAULT 3")
    if "browse_seconds" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN browse_seconds INTEGER DEFAULT 0")
    if "is_verified" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN is_verified INTEGER DEFAULT 0")
    if "identity_code" not in cols:
        cur.execute("ALTER TABLE users ADD COLUMN identity_code TEXT DEFAULT ''")

    cur.execute("SELECT id FROM vouchers WHERE code = 'WELCOME100K'")
    if not cur.fetchone():
        cur.execute(
            """INSERT INTO vouchers (code, title, discount_value, min_order_value, total_limit, used_count, expires_at)
               VALUES ('WELCOME100K', 'Voucher Xác Thực Tài Khoản Giảm 100.000 Xu', 100000, 200000, 99999, 0, '31/12/2026')"""
        )
    conn.commit()
    ensure_admin_account(conn)
    conn.close()


@bp.route("/send-otp", methods=["POST"])
def send_otp():
    return jsonify({
        "message": "Hệ thống không yêu cầu OTP. Bạn có thể đăng ký trực tiếp!",
        "dev_otp": "000000"
    })


@bp.route("/register", methods=["POST"])
def register():
    ensure_auth_schema()
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    full_name = data.get("full_name", "").strip()
    role = data.get("role", "user").strip()
    gender = data.get("gender", "other").strip().lower()
    dob = data.get("dob", "").strip()
    company_name = data.get("company_name", "").strip()
    location = data.get("location", "").strip()

    if not email or not password or not full_name:
        return jsonify({"error": "Vui lòng nhập đầy đủ Họ tên, Email và Mật khẩu"}), 400

    existing = query_db("SELECT id FROM users WHERE LOWER(email) = ?", (email,), one=True)
    if existing:
        return jsonify({"error": "Email này đã được đăng ký. Vui lòng chuyển sang tab Đăng nhập!"}), 400

    username = email.split("@")[0] + str(random.randint(10, 99))
    pw_hash = generate_password_hash(password)
    user_id = execute_db(
        """INSERT INTO users
           (username, full_name, email, password_hash, role, company_name, address, gender, dob, wallet_balance, spin_tickets, is_verified, identity_code)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, 0, '')""",
        (
            username,
            full_name,
            email,
            pw_hash,
            role if role in ("user", "seller") else "user",
            company_name,
            location,
            gender if gender in ("male", "female", "other") else "other",
            dob,
            WELCOME_SPIN_TICKETS
        )
    )
    user = query_db(
        """SELECT id, username, full_name, email, role, company_name, phone, address,
                  wallet_balance, gender, dob, spin_tickets, COALESCE(is_verified, 0) as is_verified,
                  COALESCE(identity_code, '') as identity_code
           FROM users WHERE id = ?""",
        (user_id,),
        one=True
    )
    session.clear()
    session["user_id"] = user["id"]
    return jsonify({
        "message": "Tạo tài khoản thành công! Bạn có thể xác minh định danh ngay để nhận 100.000 Xu + Voucher 100K hoặc bấm Để sau.",
        "user": user
    })


@bp.route("/verify-identity", methods=["POST"])
def verify_identity():
    ensure_auth_schema()
    data = request.get_json() or {}
    user_id = data.get("user_id") or session.get("user_id")
    identity_code = str(data.get("identity_code", "")).strip().upper()

    if not user_id:
        return jsonify({"error": "Vui lòng đăng nhập tài khoản trước khi xác minh!"}), 401
    if len(identity_code) < 4:
        return jsonify({"error": "Vui lòng nhập mã định danh hợp lệ (VD: CCCD09090)!"}), 400

    u = query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)
    if not u:
        return jsonify({"error": "Không tìm thấy tài khoản!"}), 404

    if int(u.get("is_verified") or 0) == 1:
        return jsonify({"error": "Tài khoản của bạn đã xác minh và nhận gói thưởng 100.000 Xu trước đó rồi!"}), 400

    execute_db(
        """UPDATE users
           SET is_verified = 1,
               identity_code = ?,
               wallet_balance = COALESCE(wallet_balance, 0) + ?
           WHERE id = ?""",
        (identity_code, VERIFY_BONUS_XU, user_id)
    )
    execute_db(
        "INSERT OR IGNORE INTO user_vouchers (user_id, voucher_code) VALUES (?, 'WELCOME100K')",
        (user_id,)
    )
    updated_user = query_db(
        """SELECT id, username, full_name, email, role, company_name, phone, address,
                  wallet_balance, gender, dob, spin_tickets, COALESCE(is_verified, 0) as is_verified,
                  COALESCE(identity_code, '') as identity_code
           FROM users WHERE id = ?""",
        (user_id,),
        one=True
    )
    return jsonify({
        "message": f"Xác minh mã [{identity_code}] thành công! Bạn đã nhận +100.000 Xu vào Ví và Voucher WELCOME100K (Giảm 100.000 Xu)!",
        "user": updated_user
    })


@bp.route("/login", methods=["POST"])
def login():
    ensure_auth_schema()
    data = request.get_json() or {}
    ident = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()

    user = query_db(
        "SELECT * FROM users WHERE LOWER(email) = ? OR LOWER(username) = ?",
        (ident, ident),
        one=True
    )
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Sai Email/Tên đăng nhập hoặc Mật khẩu"}), 401
    user.pop("password_hash", None)
    session.clear()
    session["user_id"] = user["id"]
    return jsonify({"message": "Đăng nhập thành công", "user": user})


@bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    return jsonify({"message": "Đăng xuất thành công"})
