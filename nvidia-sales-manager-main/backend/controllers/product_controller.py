from backend.database.db_manager import execute_read, execute_write

def get_all_products():
    query = "SELECT * FROM products"
    return execute_read(query)

def get_product_by_id(product_id):
    query = "SELECT * FROM products WHERE id = ?"
    products = execute_read(query, (product_id,))
    return products[0] if products else None

def add_new_product(name, price, stock, seller_id):
    query = "INSERT INTO products (name, price, stock, seller_id) VALUES (?, ?, ?, ?)"
    return execute_write(query, (name, price, stock, seller_id))