from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from database.db_manager import query_db, execute_db

bp = Blueprint("legal_service", __name__)

def get_timestamps(delay_days=3):
    now = datetime.now()
    eff = now + timedelta(days=int(delay_days))
    return now.strftime("%H:%M %d/%m/%Y"), eff.strftime("%H:%M %d/%m/%Y")

@bp.route("/clauses", methods=["GET"])
def get_all_clauses():
    audience = request.args.get("audience", "").strip()
    chapter = request.args.get("chapter", "").strip()
    q = request.args.get("q", "").strip()

    sql = "SELECT * FROM legal_clauses WHERE 1=1"
    params = []
    if audience and audience != "all":
        sql += " AND (audience = ? OR audience = 'all')"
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

    chapters = [r["chapter"] for r in query_db("SELECT DISTINCT chapter FROM legal_clauses ORDER BY id ASC")]
    return jsonify({"clauses": clauses, "chapters": chapters})

@bp.route("/clauses", methods=["POST"])
def create_clause():
    data = request.get_json() or {}
    delay_days = int(data.get("delay_days", 3))
    now_str, eff_str = get_timestamps(delay_days)

    cid = execute_db(
        """INSERT INTO legal_clauses (doc_group, chapter, article_code, title, audience, content, version, updated_at, effective_date)
           VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)""",
        (
            data.get("doc_group", "terms"),
            data.get("chapter", "I. QUY ĐỊNH CHUNG").strip(),
            data.get("article_code", "Điều mới").strip(),
            data.get("title", "").strip(),
            data.get("audience", "all"),
            data.get("content", "").strip(),
            now_str,
            eff_str
        )
    )
    return jsonify({"message": f"Đã thêm điều khoản mới (Hiệu lực từ {eff_str})", "id": cid})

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

    execute_db(
        """INSERT INTO legal_clause_history (clause_id, version, old_title, old_content, modified_by, modified_at, effective_date, change_note)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            clause_id,
            old["version"],
            old["title"],
            old["content"],
            data.get("modified_by", "William Admin"),
            now_str,
            eff_str,
            data.get("change_note", "Cập nhật nội dung điều khoản")
        )
    )

    new_ver = int(old["version"]) + 1
    execute_db(
        """UPDATE legal_clauses
           SET chapter = ?, article_code = ?, title = ?, audience = ?, content = ?,
               version = ?, updated_at = ?, effective_date = ?
           WHERE id = ?""",
        (
            data.get("chapter", old["chapter"]).strip(),
            data.get("article_code", old["article_code"]).strip(),
            data.get("title", old["title"]).strip(),
            data.get("audience", old["audience"]),
            data.get("content", old["content"]).strip(),
            new_ver,
            now_str,
            eff_str,
            clause_id
        )
    )
    return jsonify({"message": f"Đã lưu phiên bản v{new_ver}. Bản sửa đổi sẽ có hiệu lực vào {eff_str} (sau {delay_days} ngày)."})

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
        execute_db(
            """INSERT INTO legal_clauses (doc_group, chapter, article_code, title, audience, content, version, updated_at, effective_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                "ethics" if c.get("audience") == "ethics" else "terms",
                c.get("chapter", "I. QUY ĐỊNH CHUNG"),
                c.get("code") or c.get("article_code") or f"Điều {count+1}",
                c.get("title", ""),
                c.get("audience", "all"),
                c.get("content", ""),
                int(c.get("version", 1)),
                c.get("updated_at", now_str),
                c.get("effective_date", eff_str)
            )
        )
        count += 1

    return jsonify({"message": f"Đã nạp thành công {count} điều khoản vào SQLite! Hiệu lực áp dụng từ {eff_str}."})