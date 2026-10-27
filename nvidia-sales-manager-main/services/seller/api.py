import os
import uuid
import requests
from flask import Blueprint, request, jsonify, current_app, session
from database.db_manager import get_db_connection

seller_bp = Blueprint('seller_api', __name__)

UPLOAD_FOLDER = os.path.join('assets', 'uploads', 'products')

def allowed_file(filename):
    allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

# --- 1. Xử lý Upload Ảnh & Thêm Sản Phẩm ---
@seller_bp.route('/api/seller/products', methods=['POST'])
def add_product():
    seller_id = session.get('user_id')
    if not seller_id:
        return jsonify({'error': 'Unauthorized'}), 401

    name = request.form.get('name')
    price = request.form.get('price')
    stock = request.form.get('stock')
    category = request.form.get('category')
    description = request.form.get('description', '')

    file = request.files.get('image')
    image_url = '/assets/icons/icon.png' # Ảnh mặc định

    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        
        # Đảm bảo thư mục lưu trữ tồn tại
        full_upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        os.makedirs(full_upload_path, exist_ok=True)
        
        file_path = os.path.join(full_upload_path, unique_name)
        file.save(file_path)
        image_url = f"/assets/uploads/products/{unique_name}"

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO products (seller_id, name, price, stock, category, description, image_url)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (seller_id, name, price, stock, category, description, image_url))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': 'Thêm sản phẩm thành công', 'image_url': image_url})

# --- 2. Cập nhật trạng thái đơn hàng ---
@seller_bp.route('/api/seller/orders/<int:order_id>/status', methods=['PUT'])
def update_order_status(order_id):
    data = request.get_json()
    new_status = data.get('status') # Chờ xử lý -> Đang giao -> Hoàn thành
    
    valid_statuses = ['Chờ xử lý', 'Đang giao', 'Hoàn thành', 'Đã hủy']
    if new_status not in valid_statuses:
        return jsonify({'error': 'Trạng thái không hợp lệ'}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': 'Cập nhật trạng thái đơn hàng thành công'})

# --- 3. AI Phân Tích Hàng Hóa (Tích hợp Groq AI) ---
@seller_bp.route('/api/seller/ai-analysis', methods=['POST'])
def ai_inventory_analysis():
    seller_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor()

    # Lấy dữ liệu tồn kho, số lượng đã bán, giá bán
    cursor.execute("""
        SELECT p.name, p.price, p.stock, COALESCE(SUM(oi.quantity), 0) AS sold
        FROM products p
        LEFT JOIN order_items oi ON p.id = oi.product_id
        WHERE p.seller_id = ?
        GROUP BY p.id
    """, (seller_id,))
    products_data = cursor.fetchall()
    conn.close()

    if not products_data:
        return jsonify({'analysis': 'Chưa có sản phẩm nào để phân tích.'})

    # Dựng thông tin dữ liệu để đưa vào Prompt Groq AI
    items_summary = []
    for item in products_data:
        items_summary.append(f"- {item['name']}: Giá {item['price']} VNĐ | Tồn kho: {item['stock']} | Đã bán: {item['sold']}")
    
    products_text = "\n".join(items_summary)
    
    prompt = f"""Bạn là một chuyên gia tư vấn chiến lược bán hàng thương mại điện tử.
Dưới đây là dữ liệu kinh doanh hiện tại của cửa hàng:
{products_text}

Hãy phân tích tình hình kinh doanh, chỉ ra sản phẩm bán chạy/bán chậm, đưa ra gợi ý nhập hàng/xả hàng và khuyến nghị chiến lược giá hoặc khuyến mãi cụ thể cho Shop."""

    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        return jsonify({'analysis': 'Lỗi: GROQ_API_KEY chưa được cấu hình trên hệ thống.'}), 500

    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {groq_api_key}", "Content-Type": "application/json"},
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7
            },
            timeout=15
        )
        res_data = response.json()
        ai_suggestion = res_data['choices'][0]['message']['content']
        return jsonify({'success': True, 'analysis': ai_suggestion})
    except Exception as e:
        return jsonify({'error': f'Lỗi gọi Groq AI API: {str(e)}'}), 500

# --- 4. API Chỉnh sửa nhanh sản phẩm (Quick Edit) ---
@seller_bp.route('/api/seller/products/<int:product_id>', methods=['PUT'])
def quick_edit_product(product_id):
    data = request.get_json()
    name = data.get('name')
    price = data.get('price')
    stock = data.get('stock')
    category = data.get('category')

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE products 
        SET name = ?, price = ?, stock = ?, category = ? 
        WHERE id = ?
    """, (name, price, stock, category, product_id))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': 'Cập nhật thông tin nhanh thành công'})