import os
import uuid
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from pydantic import BaseModel
from backend.database.db_manager import get_db_connection
from backend.controllers.auth_controller import get_current_user

router = APIRouter(prefix="/api/seller", tags=["seller"])

class ProductCreate(BaseModel):
    name: str
    price: float
    description: str
    image_url: str

class ProductUpdate(BaseModel):
    name: str
    price: float
    description: str
    image_url: str

@router.post("/upload-image")
async def upload_image(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in ["seller", "admin"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    ext = file.filename.split(".")[-1]
    unique_filename = f"{uuid.uuid4().hex}.{ext}"
    
    uploads_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'assets', 'uploads')
    os.makedirs(uploads_dir, exist_ok=True)
    
    file_path = os.path.join(uploads_dir, unique_filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())
        
    return {"image_url": f"/assets/uploads/{unique_filename}"}

@router.post("/products")
def create_product(product: ProductCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in ["seller", "admin"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (seller_id, name, price, description, image_url) VALUES (?, ?, ?, ?, ?)",
        (current_user["user_id"], product.name, product.price, product.description, product.image_url)
    )
    conn.commit()
    conn.close()
    return {"message": "Product added"}

@router.get("/all_products")
def get_all_products():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products ORDER BY id DESC")
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return products

@router.get("/product/{product_id}")
def get_product(product_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    product = cursor.fetchone()
    conn.close()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return dict(product)

@router.get("/products/seller/{seller_id}")
def get_products_by_seller(seller_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE seller_id = ? ORDER BY id DESC", (seller_id,))
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return products

@router.put("/products/{product_id}")
def update_product(product_id: int, product: ProductUpdate, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT seller_id FROM products WHERE id = ?", (product_id,))
    existing = cursor.fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Product not found")
        
    if current_user["role"] != "admin" and existing["seller_id"] != current_user["user_id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Not authorized")

    cursor.execute(
        "UPDATE products SET name = ?, price = ?, description = ?, image_url = ? WHERE id = ?",
        (product.name, product.price, product.description, product.image_url, product_id)
    )
    conn.commit()
    conn.close()
    return {"message": "Product updated"}