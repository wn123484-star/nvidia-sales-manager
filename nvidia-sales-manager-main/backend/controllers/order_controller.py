from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List
from backend.database.db_manager import get_db_connection
from backend.controllers.auth_controller import get_current_user

router = APIRouter(prefix="/orders", tags=["orders"])

class OrderItem(BaseModel):
    product_id: int
    quantity: int
    price: float

class OrderCreate(BaseModel):
    customer_name: str
    phone: str
    address: str
    payment_method: str
    total_amount: float
    items: List[OrderItem]

@router.post("/checkout")
def create_order(order: OrderCreate, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Tự động tạo bảng nếu chưa tồn tại
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            customer_name TEXT,
            phone TEXT,
            address TEXT,
            payment_method TEXT,
            total_amount REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            product_id INTEGER,
            quantity INTEGER,
            price REAL
        )
    ''')
    
    # Lưu thông tin đơn hàng gốc
    cursor.execute(
        "INSERT INTO orders (user_id, customer_name, phone, address, payment_method, total_amount) VALUES (?, ?, ?, ?, ?, ?)",
        (current_user["user_id"], order.customer_name, order.phone, order.address, order.payment_method, order.total_amount)
    )
    order_id = cursor.lastrowid
    
    # Lưu các sản phẩm trong giỏ vào đơn hàng
    for item in order.items:
        cursor.execute(
            "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
            (order_id, item.product_id, item.quantity, item.price)
        )
        
    conn.commit()
    conn.close()
    
    return {"message": "Đặt hàng thành công!", "order_id": order_id}