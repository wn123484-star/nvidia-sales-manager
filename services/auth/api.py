import os
import time
import random
import smtplib
from email.message import EmailMessage
from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from database.db_manager import query_db, execute_db

bp = Blueprint("auth_service", __name__)

def send_gmail_otp(recipient_email, otp_code):
    gmail_user = os.getenv("GMAIL_USER", "").strip()
    gmail_pass = os.getenv("GMAIL_APP_PASSWORD", "").strip()

    if not gmail_user or not gmail_pass:
        print(f"[OTP TERMINAL] Email: {recipient_email} | OTP: {otp_code}")
        return False

    try:
        msg = EmailMessage()
        msg["Subject"] = "Mã xác minh tài khoản Nvidia Store"
        msg["From"] = gmail_user
        msg["To"] = recipient_email
        msg.set_content(f"Mã xác minh OTP của bạn là: {otp_code}. Có hiệu lực 5 phút.")

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(gmail_user, gmail_pass)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"[SMTP ERROR] {e} | OTP: {otp_code}")
        return False

@bp.route("/send-otp", methods=["POST"])
def send_otp():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    if not email:
        return jsonify({"error": "Vui lòng nhập email"}), 400

    otp_code = f"{random.randint(100000, 999999)}"
    expires_at = time.time() + 300

    execute_db(
        "INSERT INTO otp_codes (email, otp_code, expires_at, used) VALUES (?, ?, ?, 0)",
        (email, otp_code, expires_at)
    )

    if send_gmail_otp(email, otp_code):
        return jsonify({"message": "Đã gửi mã OTP đến Gmail của bạn."})
    return jsonify({
        "message": "Chế độ Dev (chưa cấu hình SMTP): Mã OTP của bạn là",
        "dev_otp": otp_code
    })

@bp.route("/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    full_name = data.get("full_name", "").strip()
    role = data.get("role", "user")
    company_name = data.get("company_name", "").strip()
    location = data.get("location", "").strip()
    otp_code = data.get("otp_code", "").strip()

    if not email or not password or not full_name:
        return jsonify({"error": "Thiếu thông tin bắt buộc"}), 400

    existing = query_db("SELECT id FROM users WHERE email = ?", (email,), one=True)
    if existing:
        return jsonify({"error": "Email này đã được đăng ký"}), 400

    otp_row = query_db(
        "SELECT * FROM otp_codes WHERE email = ? AND otp_code = ? AND used = 0 ORDER BY id DESC LIMIT 1",
        (email, otp_code),
        one=True
    )
    if not otp_row or otp_row["expires_at"] < time.time():
        return jsonify({"error": "Mã OTP không hợp lệ hoặc đã hết hạn"}), 400

    execute_db("UPDATE otp_codes SET used = 1 WHERE id = ?", (otp_row["id"],))

    username = email.split("@")[0] + str(random.randint(10, 99))
    pw_hash = generate_password_hash(password)

    user_id = execute_db(
        """INSERT INTO users (username, full_name, email, password_hash, role, company_name, address)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (username, full_name, email, pw_hash, role, company_name, location)
    )

    user = query_db(
        "SELECT id, username, full_name, email, role, company_name, phone, address, wallet_balance FROM users WHERE id = ?",
        (user_id,),
        one=True
    )
    session.clear()
    session['user_id'] = user['id']
    return jsonify({"message": "Đăng ký thành công", "user": user})

@bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    user = query_db("SELECT * FROM users WHERE email = ?", (email,), one=True)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Sai email hoặc mật khẩu"}), 401

    user.pop("password_hash", None)
    session.clear()
    session['user_id'] = user['id']
    return jsonify({"message": "Đăng nhập thành công", "user": user})


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Đăng xuất thành công"})