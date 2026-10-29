import os
import re
import math
import unicodedata
from flask import Blueprint, request, jsonify
from database.db_manager import get_db, query_db, ensure_admin_account

bp = Blueprint("home_service", __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAX_USER_VOUCHER_CLAIMS = 3
DISPLAY_VOUCHER_POOL_SIZE = 5

SYNONYM_CATEGORY_MAP = {
    "gpu": ["gpu", "card", "vga", "rtx", "geforce", "do hoa", "man hinh", "pc", "may tinh", "gaming", "render", "ai", "blackwell", "gddr7"],
    "keyboard": ["ban phim", "phim", "keyboard", "keycap", "switch", "hotswap", "gasket", "go phim", "van phong", "combo"],
    "mouse": ["chuot", "mouse", "wireless", "pixart", "polling", "dpi", "luot"],
    "headphones": ["tai nghe", "headphone", "earphone", "anc", "chong on", "am thanh", "nghe nhac", "mic", "bluetooth"],
    "watch": ["dong ho", "watch", "smartwatch", "amoled", "suc khoe", "massage", "co vai gay", "dau moi", "nhip tim", "the thao", "binh giu nhiet", "quat", "ong ba", "cha me", "qua tang"],
    "speaker": ["loa", "speaker", "soundbar", "den", "den ban", "decor", "phong ngu", "sac khong day", "loc khong khi", "ion", "bui min", "gia dung"],
    "bag": ["balo", "tui", "bag", "deo cheo", "chong soc", "chong nuoc", "laptop", "di hoc", "sinh vien", "hoc sinh", "du lich", "canvas"]
}


def remove_accents(text):
    if not text:
        return ""
    s = str(text).replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower()


def is_garbage_query(q):
    clean = (q or "").strip()
    if not clean:
        return False
    norm = remove_accents(clean)
    if len(norm) > 40 and " " not in norm:
        return True

    alnum_tokens = re.findall(r"[a-z0-9]+", norm)
    if not alnum_tokens:
        return True

    valid_tech_tokens = {"rtx", "gtx", "gpu", "cpu", "ram", "psu", "anc", "led", "usb", "rgb", "amoled", "5atm", "15w", "8k", "2k", "4k", "4070", "5090", "3395", "gddr7", "pc", "ai"}
    vowels = set("aeiouy")

    for tok in alnum_tokens:
        if tok in valid_tech_tokens or tok.isdigit():
            continue
        has_alpha = any(c.isalpha() for c in tok)
        has_digit = any(c.isdigit() for c in tok)
        if has_alpha and has_digit and len(tok) >= 7:
            return True
        alpha_only = "".join(c for c in tok if c.isalpha())
        if len(alpha_only) >= 5:
            vowel_cnt = sum(1 for c in alpha_only if c in vowels)
            if vowel_cnt == 0:
                return True
            if re.search(r"[bcdfghjklmnpqrstvwxz]{5,}", alpha_only):
                return True
        if len(alpha_only) >= 9 and len(set(alpha_only)) <= 2:
            return True

    return False


def smart_search_products(all_products, raw_query):
    q_clean = (raw_query or "").strip()
    if not q_clean:
        return all_products, [], {"is_garbage": False, "exact_count": len(all_products), "related_count": 0}

    if is_garbage_query(q_clean):
        return [], [], {"is_garbage": True, "exact_count": 0, "related_count": 0}

    q_norm = remove_accents(q_clean)
    q_tokens = [t for t in re.findall(r"[a-z0-9]+", q_norm) if len(t) >= 2]
    if not q_tokens:
        return [], [], {"is_garbage": True, "exact_count": 0, "related_count": 0}

    inferred_categories = set()
    for cat, kw_list in SYNONYM_CATEGORY_MAP.items():
        for kw in kw_list:
            if kw in q_norm or any(tok == kw for tok in q_tokens):
                inferred_categories.add(cat)

    exact_matches = []
    partial_matches = []

    for p in all_products:
        name_norm = remove_accents(p.get("name", ""))
        brand_norm = remove_accents(p.get("brand", ""))
        cat_norm = remove_accents(p.get("category", ""))
        desc_norm = remove_accents(p.get("description", ""))
        shop_norm = remove_accents(p.get("company_name", ""))
        unit_norm = remove_accents(p.get("unit", ""))

        primary_text = f"{name_norm} {brand_norm} {cat_norm} {unit_norm} {shop_norm}"
        full_text = f"{primary_text} {desc_norm}"
        word_set = set(re.findall(r"[a-z0-9]+", full_text))

        if q_norm in primary_text:
            exact_matches.append((100 + int(p.get("sold_count") or 0), p))
            continue

        matched_tokens_primary = sum(1 for tok in q_tokens if tok in primary_text)
        matched_tokens_full = sum(
            1 for tok in q_tokens
            if tok in word_set or any(w.startswith(tok) for w in word_set if len(tok) >= 3)
        )

        if matched_tokens_primary == len(q_tokens) or matched_tokens_full == len(q_tokens):
            exact_matches.append((75 + matched_tokens_primary * 10, p))
        elif matched_tokens_full > 0:
            partial_matches.append((40 + matched_tokens_full * 15, p))
        elif p.get("category") in inferred_categories:
            partial_matches.append((25 + int(p.get("rating", 4.8) * 3), p))

    exact_matches.sort(key=lambda x: x[0], reverse=True)
    partial_matches.sort(key=lambda x: x[0], reverse=True)

    exact_list = [item[1] for item in exact_matches]
    exact_ids = {p["id"] for p in exact_list}

    related_list = [item[1] for item in partial_matches if item[1]["id"] not in exact_ids]

    if not exact_list and not related_list and inferred_categories:
        for p in all_products:
            if p.get("category") in inferred_categories:
                related_list.append(p)

    return exact_list, related_list[:8], {
        "is_garbage": False,
        "exact_count": len(exact_list),
        "related_count": len(related_list[:8])
    }


def ensure_home_schema():
    conn = get_db()
    ensure_admin_account(conn)
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(users)")
    u_cols = {r["name"] for r in cur.fetchall()}
    if "gender" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN gender TEXT DEFAULT 'other'")
    if "shop_tier" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_tier TEXT DEFAULT 'normal'")
    if "shop_theme_color" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_theme_color TEXT DEFAULT 'rgb(118, 185, 0)'")
    if "shop_slogan" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN shop_slogan TEXT DEFAULT ''")
    if "verified_tick" not in u_cols:
        cur.execute("ALTER TABLE users ADD COLUMN verified_tick INTEGER DEFAULT 0")

    cur.execute("PRAGMA table_info(products)")
    p_cols = {r["name"] for r in cur.fetchall()}
    if "unit" not in p_cols:
        cur.execute("ALTER TABLE products ADD COLUMN unit TEXT DEFAULT 'Chiếc'")
    if "target_gender" not in p_cols:
        cur.execute("ALTER TABLE products ADD COLUMN target_gender TEXT DEFAULT 'all'")
    if "sponsor_tag" not in p_cols:
        cur.execute("ALTER TABLE products ADD COLUMN sponsor_tag TEXT DEFAULT ''")
    if "warranty_policy" not in p_cols:
        cur.execute("ALTER TABLE products ADD COLUMN warranty_policy TEXT DEFAULT 'Bảo hành 12 tháng tại Shop'")

    cur.execute(
        """CREATE TABLE IF NOT EXISTS user_behavior_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action_type TEXT,
            category_tag TEXT,
            item_ref TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    conn.commit()
    conn.close()


@bp.route("/site-assets", methods=["GET"])
def get_site_assets():
    icons_dir = os.path.join(BASE_DIR, "assets", "icons")
    banners_dir = os.path.join(BASE_DIR, "assets", "banners")
    logo_url = None
    banners = []
    valid_exts = (".png", ".svg", ".jpg", ".jpeg", ".webp", ".gif", ".ico")

    if os.path.isdir(icons_dir):
        files = sorted(os.listdir(icons_dir))
        for f in files:
            if f.lower().endswith(valid_exts):
                logo_url = f"/assets/icons/{f}"
                if "logo" in f.lower() or "nvidia" in f.lower():
                    break

    if os.path.isdir(banners_dir):
        for f in sorted(os.listdir(banners_dir)):
            if f.lower().endswith(valid_exts):
                banners.append(f"/assets/banners/{f}")

    return jsonify({
        "logo_url": logo_url,
        "banners": banners
    })


def compute_hybrid_recommendations(all_products, user_id, viewed_ids, cart_categories):
    if not all_products:
        return [], "Hiện chưa có sản phẩm nào được đăng bán.", {}

    ratings = [float(p.get("rating") or 5.0) for p in all_products]
    global_mean_rating = sum(ratings) / len(ratings) if ratings else 4.8
    min_votes_m = 5.0

    review_counts_rows = query_db(
        "SELECT product_id, COUNT(*) as cnt FROM product_reviews GROUP BY product_id"
    )
    review_cnt_map = {r["product_id"]: int(r["cnt"]) for r in review_counts_rows}

    user_gender = None
    behavior_cat_weights = {}
    purchased_cat_weights = {}
    voucher_cats = set()

    if user_id and str(user_id).isdigit():
        uid = int(user_id)
        u_row = query_db("SELECT gender FROM users WHERE id = ?", (uid,), one=True)
        if u_row and u_row.get("gender"):
            user_gender = u_row["gender"].lower()

        b_rows = query_db(
            """SELECT action_type, category_tag, COUNT(*) as cnt
               FROM user_behavior_logs
               WHERE user_id = ? AND category_tag IS NOT NULL AND category_tag != 'all'
               GROUP BY action_type, category_tag""",
            (uid,)
        )
        action_multipliers = {
            "purchase": 25.0,
            "harvest_voucher_tree": 18.0,
            "claim_voucher": 16.0,
            "plant_voucher_tree": 14.0,
            "buy_voucher_seed": 10.0,
            "wheel_spin_win": 10.0,
            "view_product": 8.0,
            "browse_filter": 6.0
        }
        for r in b_rows:
            cat = r["category_tag"]
            mult = action_multipliers.get(r["action_type"], 6.0)
            behavior_cat_weights[cat] = behavior_cat_weights.get(cat, 0.0) + float(r["cnt"]) * mult

        ord_rows = query_db(
            """SELECT p.category, SUM(oi.quantity) as total_qty
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN products p ON oi.product_id = p.id
               WHERE o.buyer_id = ?
               GROUP BY p.category""",
            (uid,)
        )
        for r in ord_rows:
            if r.get("category"):
                purchased_cat_weights[r["category"]] = float(r["total_qty"] or 1) * 25.0

        uv_rows = query_db("SELECT voucher_code FROM user_vouchers WHERE user_id = ?", (uid,))
        for uv in uv_rows:
            code = (uv["voucher_code"] or "").upper()
            if "LADY" in code or "2010" in code:
                voucher_cats.update(["watch", "bag", "speaker"])
            elif "GEAR" in code:
                voucher_cats.update(["keyboard", "mouse", "headphones"])
            elif "VOUCHER15K" in code:
                voucher_cats.add("bag")
            elif "TECH" in code:
                voucher_cats.add("gpu")

    viewed_cats = set()
    viewed_brands = set()
    if viewed_ids:
        for p in all_products:
            if p["id"] in viewed_ids:
                if p.get("category"):
                    viewed_cats.add(p["category"])
                if p.get("brand"):
                    viewed_brands.add(str(p["brand"]).upper())

    cart_cat_counts = {}
    for c in cart_categories:
        if c:
            cart_cat_counts[c] = cart_cat_counts.get(c, 0) + 1

    scored_items = []
    for p in all_products:
        pid = p["id"]
        cat = p.get("category", "gpu")
        brand = str(p.get("brand") or "").upper()
        sold = float(p.get("sold_count") or 0)
        rating = float(p.get("rating") or global_mean_rating)
        rev_cnt = float(review_cnt_map.get(pid, 0))
        votes_v = sold + rev_cnt

        bayesian_rating = (votes_v / (votes_v + min_votes_m)) * rating + (min_votes_m / (votes_v + min_votes_m)) * global_mean_rating
        popularity_score = bayesian_rating * 10.0 + math.log1p(sold) * 8.5

        behavior_score = (
            behavior_cat_weights.get(cat, 0.0)
            + purchased_cat_weights.get(cat, 0.0)
            + cart_cat_counts.get(cat, 0) * 20.0
            + (18.0 if cat in voucher_cats else 0.0)
        )
        behavior_score = min(85.0, behavior_score)

        content_score = 0.0
        if cat in viewed_cats:
            content_score += 15.0
        if brand and brand in viewed_brands:
            content_score += 10.0
        t_gender = (p.get("target_gender") or "all").lower()
        if user_gender in ("male", "female") and t_gender == user_gender:
            content_score += 12.0
        elif t_gender == "all":
            content_score += 6.0

        tier = (p.get("shop_tier") or "normal").lower()
        trust_score = 8.0 if tier == "mall" else (5.0 if tier == "favorite" else 2.0)
        if int(p.get("verified_tick") or 0) == 1:
            trust_score += 4.0

        total_score = round(popularity_score + behavior_score + content_score + trust_score, 2)
        p_copy = dict(p)
        p_copy["rec_score"] = total_score
        scored_items.append((total_score, p_copy))

    scored_items.sort(key=lambda x: x[0], reverse=True)

    diversified = []
    cat_quota = {}
    overflow = []
    for score, item in scored_items:
        c = item.get("category", "other")
        if cat_quota.get(c, 0) < 2:
            diversified.append(item)
            cat_quota[c] = cat_quota.get(c, 0) + 1
        else:
            overflow.append(item)
        if len(diversified) >= 8:
            break

    while len(diversified) < 8 and overflow:
        diversified.append(overflow.pop(0))

    active_signals = list(behavior_cat_weights.keys()) + list(purchased_cat_weights.keys()) + list(cart_cat_counts.keys()) + list(viewed_cats)
    if not user_id:
        reason = "Tuyển chọn các sản phẩm bán chạy và được đánh giá cao nhất từ các Gian hàng uy tín"
    elif active_signals:
        reason = "Gợi ý các mặt hàng phù hợp với sản phẩm bạn vừa xem, giỏ hàng và mã giảm giá bạn đã lưu"
    else:
        reason = "Gợi ý các sản phẩm nổi bật phù hợp với nhu cầu mua sắm của bạn"

    algo_meta = {
        "name": "Weighted Hybrid Recommendation",
        "global_mean_rating": round(global_mean_rating, 2),
        "active_categories": list(set(active_signals))
    }
    return diversified, reason, algo_meta


@bp.route("/products", methods=["GET"])
def get_home_products():
    ensure_home_schema()
    category = request.args.get("category", "").strip()
    brand = request.args.get("brand", "").strip()
    seller_id = request.args.get("seller_id", "").strip()
    shop_tier = request.args.get("shop_tier", "").strip()
    q = request.args.get("q", "").strip()
    min_price = request.args.get("min_price", "").strip()
    max_price = request.args.get("max_price", "").strip()
    min_rating = request.args.get("min_rating", "").strip()
    sort_by = request.args.get("sort_by", "newest").strip()
    user_id = request.args.get("user_id", "").strip()
    viewed_raw = request.args.get("viewed_ids", "").strip()
    cart_cats_raw = request.args.get("cart_categories", "").strip()

    if user_id and user_id.isdigit() and (category or seller_id):
        conn = get_db()
        conn.execute(
            "INSERT INTO user_behavior_logs (user_id, action_type, category_tag, item_ref) VALUES (?, ?, ?, ?)",
            (int(user_id), "browse_filter", category or "shop_visit", seller_id or category)
        )
        conn.commit()
        conn.close()

    sql = """SELECT p.*, u.company_name, u.full_name as seller_name, u.is_mall,
                    COALESCE(u.shop_tier, 'normal') as shop_tier,
                    COALESCE(u.shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                    COALESCE(u.shop_slogan, '') as shop_slogan,
                    COALESCE(u.verified_tick, 0) as verified_tick
             FROM products p
             LEFT JOIN users u ON p.seller_id = u.id
             WHERE 1=1"""
    params = []

    if category:
        sql += " AND p.category = ?"
        params.append(category)
    if brand:
        sql += " AND UPPER(p.brand) = UPPER(?)"
        params.append(brand)
    if seller_id and seller_id.isdigit():
        sql += " AND p.seller_id = ?"
        params.append(int(seller_id))
    if shop_tier in ("mall", "favorite", "normal"):
        sql += " AND COALESCE(u.shop_tier, 'normal') = ?"
        params.append(shop_tier)
    if min_price and min_price.isdigit():
        sql += " AND p.price >= ?"
        params.append(float(min_price))
    if max_price and max_price.isdigit():
        sql += " AND p.price <= ?"
        params.append(float(max_price))
    if min_rating:
        try:
            sql += " AND p.rating >= ?"
            params.append(float(min_rating))
        except ValueError:
            pass

    if sort_by == "price_asc":
        sql += " ORDER BY p.price ASC"
    elif sort_by == "price_desc":
        sql += " ORDER BY p.price DESC"
    elif sort_by == "bestseller":
        sql += " ORDER BY p.sold_count DESC"
    else:
        sql += " ORDER BY p.id DESC"

    filtered_pool = query_db(sql, params)
    related_products = []
    search_meta = {"query": q, "is_garbage": False, "exact_count": len(filtered_pool), "related_count": 0}

    if q:
        all_products, related_products, search_meta = smart_search_products(filtered_pool, q)
    else:
        all_products = filtered_pool

    catalog_for_rec = query_db(
        """SELECT p.*, u.company_name, u.full_name as seller_name, u.is_mall,
                  COALESCE(u.shop_tier, 'normal') as shop_tier,
                  COALESCE(u.shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                  COALESCE(u.shop_slogan, '') as shop_slogan,
                  COALESCE(u.verified_tick, 0) as verified_tick
           FROM products p
           LEFT JOIN users u ON p.seller_id = u.id
           ORDER BY p.sold_count DESC"""
    )

    seller_profile = None
    if seller_id and seller_id.isdigit():
        seller_profile = query_db(
            """SELECT id, full_name, company_name, role, is_mall,
                      COALESCE(shop_tier, 'normal') as shop_tier,
                      COALESCE(shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                      COALESCE(shop_slogan, 'Gian hàng chính hãng trên sàn Nivida') as shop_slogan,
                      COALESCE(verified_tick, 0) as verified_tick
               FROM users WHERE id = ?""",
            (int(seller_id),),
            one=True
        )

    stores_list = query_db(
        """SELECT u.id, u.full_name, u.company_name,
                  COALESCE(u.shop_tier, 'normal') as shop_tier,
                  COALESCE(u.shop_theme_color, 'rgb(118, 185, 0)') as shop_theme_color,
                  COALESCE(u.shop_slogan, '') as shop_slogan,
                  COALESCE(u.verified_tick, 0) as verified_tick,
                  COUNT(p.id) as product_count
           FROM users u
           LEFT JOIN products p ON p.seller_id = u.id
           WHERE u.role IN ('seller', 'admin')
           GROUP BY u.id
           ORDER BY CASE COALESCE(u.shop_tier, 'normal') WHEN 'mall' THEN 1 WHEN 'favorite' THEN 2 ELSE 3 END, u.id ASC"""
    )

    valid_viewed_ids = [int(x) for x in viewed_raw.split(",") if x.strip().isdigit()] if viewed_raw else []
    cart_categories = [x.strip() for x in cart_cats_raw.split(",") if x.strip()] if cart_cats_raw else []

    recommended_products, recommendation_reason, algo_meta = compute_hybrid_recommendations(
        catalog_for_rec, user_id, valid_viewed_ids, cart_categories
    )

    flash_sale = [p for p in all_products if int(p.get("is_flash_sale") or 0) == 1]
    bestsellers = sorted(all_products, key=lambda x: int(x.get("sold_count") or 0), reverse=True)[:8]

    vouchers = query_db("SELECT * FROM vouchers WHERE code != 'WELCOME100K' ORDER BY id ASC LIMIT 5")
    direct_claimed_codes = []
    if user_id and user_id.isdigit():
        uid = int(user_id)
        b_rows = query_db(
            "SELECT DISTINCT UPPER(item_ref) as code FROM user_behavior_logs WHERE user_id = ? AND action_type = 'claim_voucher'",
            (uid,)
        )
        direct_claimed_codes = [r["code"] for r in b_rows if r.get("code")]

    bought_products = []
    if user_id and user_id.isdigit():
        bought_products = query_db(
            """SELECT DISTINCT p.*, u.company_name, COALESCE(u.shop_tier, 'normal') as shop_tier, COALESCE(u.verified_tick, 0) as verified_tick
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN products p ON oi.product_id = p.id
               LEFT JOIN users u ON p.seller_id = u.id
               WHERE o.buyer_id = ?
               ORDER BY o.id DESC LIMIT 4""",
            (int(user_id),)
        )

    viewed_products = []
    if valid_viewed_ids:
        placeholders = ",".join(["?"] * len(valid_viewed_ids))
        rows = query_db(
            f"""SELECT p.*, u.company_name, COALESCE(u.shop_tier, 'normal') as shop_tier, COALESCE(u.verified_tick, 0) as verified_tick
                FROM products p
                LEFT JOIN users u ON p.seller_id = u.id
                WHERE p.id IN ({placeholders})""",
            tuple(valid_viewed_ids)
        )
        row_map = {r["id"]: r for r in rows}
        viewed_products = [row_map[i] for i in valid_viewed_ids if i in row_map]

    return jsonify({
        "products": all_products,
        "related_products": related_products,
        "search_meta": search_meta,
        "recommended_products": recommended_products,
        "recommendation_reason": recommendation_reason,
        "algorithm_metadata": algo_meta,
        "flash_sale": flash_sale,
        "bestsellers": bestsellers,
        "vouchers": vouchers,
        "saved_voucher_codes": direct_claimed_codes,
        "user_voucher_claimed_count": len(direct_claimed_codes),
        "max_voucher_claims": MAX_USER_VOUCHER_CLAIMS,
        "bought_products": bought_products,
        "viewed_products": viewed_products,
        "seller_profile": seller_profile,
        "stores": stores_list
    })
