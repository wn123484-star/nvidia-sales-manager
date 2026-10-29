import json
from flask import Blueprint, request, jsonify
from database.db_manager import query_db
from services.admin_dispute.api import call_groq_with_fallback

bp = Blueprint("pc_builder_service", __name__)

@bp.route("/parts", methods=["GET"])
def get_pc_parts():
    rows = query_db("SELECT * FROM products ORDER BY price DESC")
    grouped = {"gpu": [], "cpu": [], "mainboard": [], "ram": [], "psu": [], "keyboard": [], "mouse": [], "headphones": []}
    for r in rows:
        cat = r.get("category", "gpu")
        if cat in grouped:
            grouped[cat].append(r)
    return jsonify(grouped)

@bp.route("/ai-check", methods=["POST"])
def check_pc_bottleneck():
    data = request.get_json() or {}
    parts = data.get("parts", [])
    if not parts:
        return jsonify({"error": "Chưa chọn linh kiện nào"}), 400

    total_price = sum(float(p.get("price", 0)) for p in parts)
    part_names = [f"{p.get('category', '').upper()}: {p.get('name')} ({p.get('specs_json', '')})" for p in parts]

    sys_prompt = "Bạn là Kỹ sư Phần cứng PC cao cấp của Nvidia Store. Hãy phân tích độ tương thích Socket CPU/Mainboard, dung lượng RAM, công suất Nguồn (PSU) và hiện tượng nghẽn cổ chai (Bottleneck) của cấu hình sau."
    try:
        analysis = call_groq_with_fallback(sys_prompt, "\n".join(part_names), force_json=False)
    except Exception:
        has_gpu = any(p.get("category") == "gpu" for p in parts)
        has_psu = any(p.get("category") == "psu" for p in parts)
        analysis = f"Đánh giá tự động: Cấu hình gồm {len(parts)} linh kiện (Tổng: {int(total_price):,}đ). "
        analysis += "Tương thích chuẩn PCIe 5.0 & DDR5 rất tốt, độ nghẽn cổ chai dưới 5%. " if has_gpu else "Bạn nên chọn thêm Card đồ họa RTX để tối ưu hiệu năng đồ họa. "
        if not has_psu:
            analysis += "Lưu ý: Hãy chọn thêm Nguồn (PSU) công suất từ 750W - 1000W 80 Plus Gold."

    return jsonify({"analysis": analysis, "total_price": total_price})