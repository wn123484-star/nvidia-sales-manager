from html import escape
import secrets


WHEEL_DISCOUNT_VALUES = [10000, 20000, 30000, 40000, 50000, 60000, 75000, 100000]
STREAK_DISCOUNT_VALUES = [10000, 20000, 30000, 40000, 50000, 75000, 100000]


def ensure_discount_reward_schema(cursor):
    for column in (
        "discount_reward_enabled INTEGER DEFAULT 0",
        "discount_reward_product_id INTEGER DEFAULT NULL",
    ):
        try:
            cursor.execute(f"ALTER TABLE users ADD COLUMN {column}")
        except Exception:
            pass

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS vouchers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            title TEXT DEFAULT '',
            discount_type TEXT DEFAULT 'fixed',
            discount_value REAL DEFAULT 0,
            min_order_value REAL DEFAULT 0,
            usage_limit INTEGER DEFAULT 50,
            used_count INTEGER DEFAULT 0,
            expiry_date TEXT DEFAULT '2027-12-31',
            is_active INTEGER DEFAULT 1
        )
        """
    )
    cursor.execute("PRAGMA table_info(vouchers)")
    voucher_columns = {row["name"] for row in cursor.fetchall()}
    if "product_id" not in voucher_columns:
        cursor.execute("ALTER TABLE vouchers ADD COLUMN product_id INTEGER DEFAULT NULL")
    if "owner_user_id" not in voucher_columns:
        cursor.execute("ALTER TABLE vouchers ADD COLUMN owner_user_id INTEGER DEFAULT NULL")

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS user_vouchers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            voucher_code TEXT NOT NULL,
            is_used INTEGER DEFAULT 0,
            claimed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            used_at TIMESTAMP DEFAULT NULL,
            UNIQUE(user_id, voucher_code)
        )
        """
    )
    for column in ("is_used INTEGER DEFAULT 0", "used_at TIMESTAMP DEFAULT NULL"):
        try:
            cursor.execute(f"ALTER TABLE user_vouchers ADD COLUMN {column}")
        except Exception:
            pass


def get_discount_reward_state(cursor, user_id):
    ensure_discount_reward_schema(cursor)
    cursor.execute(
        """
        SELECT u.discount_reward_enabled, u.discount_reward_product_id,
               p.name AS discount_product_name,
               EXISTS (
                   SELECT 1
                   FROM user_cart_items ci
                   WHERE ci.user_id = u.id
                     AND ci.product_id = p.id
                     AND COALESCE(ci.quantity, 0) > 0
               ) AS discount_product_in_cart
        FROM users u
        LEFT JOIN products p ON p.id = u.discount_reward_product_id
        WHERE u.id = ?
        """,
        (user_id,),
    )
    row = cursor.fetchone()
    state = dict(row) if row else {}
    product_id = state.get("discount_reward_product_id")
    enabled = bool(
        state.get("discount_reward_enabled")
        and product_id
        and state.get("discount_product_name")
        and state.get("discount_product_in_cart")
    )
    return {
        "discount_reward_enabled": enabled,
        "discount_product_id": int(product_id) if enabled else None,
        "discount_product_name": state.get("discount_product_name") if enabled else "",
    }


def issue_product_discount_voucher(cursor, user_id, product_id, value, source):
    value = max(10000, min(100000, int(value)))
    cursor.execute("SELECT name FROM products WHERE id = ?", (product_id,))
    product_row = cursor.fetchone()
    if not product_row:
        raise ValueError("Sản phẩm áp dụng voucher không còn tồn tại.")

    product_name = product_row["name"]
    token = secrets.token_hex(4).upper()
    code = f"NVX{source.upper()}{int(user_id)}{token}"
    title = f"Chém giá {value:,}đ cho {escape(product_name)}"
    cursor.execute(
        """
        INSERT INTO vouchers
            (code, title, discount_type, discount_value, min_order_value,
             usage_limit, used_count, expiry_date, is_active, product_id, owner_user_id)
        VALUES (?, ?, 'fixed', ?, 0, 1, 0, '2027-12-31', 1, ?, ?)
        """,
        (code, title, value, product_id, user_id),
    )
    cursor.execute(
        "INSERT INTO user_vouchers (user_id, voucher_code, is_used) VALUES (?, ?, 0)",
        (user_id, code),
    )
    return {
        "code": code,
        "title": title,
        "discount_value": value,
        "product_id": int(product_id),
        "product_name": product_name,
        "display_product_name": escape(product_name),
    }
