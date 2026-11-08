import os
import sys
import re
import json
import time
import shutil
import random
import unicodedata
from database.db_manager import get_db, query_db, execute_db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXTERNAL_CAT_SRC = r"C:\Users\Nguyen Han K4\Downloads\DesktopLiquidCat\src"
RECYCLED_DIR = os.path.join(BASE_DIR, "recycled_cat_core")


def recycle_desktop_cat_files():
    os.makedirs(RECYCLED_DIR, exist_ok=True)
    init_file = os.path.join(RECYCLED_DIR, "__init__.py")
    if not os.path.exists(init_file):
        with open(init_file, "w", encoding="utf-8") as f:
            f.write("\n")

    copied_files = []
    if os.path.isdir(EXTERNAL_CAT_SRC):
        targets = [
            ("physics", "soft_body.py"),
            ("physics", "engine.py"),
            ("behavior", "routine.py"),
            ("behavior", "state_machine.py"),
            ("entities", "cat.py")
        ]
        for folder, fname in targets:
            src_p = os.path.join(EXTERNAL_CAT_SRC, folder, fname)
            dst_p = os.path.join(RECYCLED_DIR, fname)
            if os.path.isfile(src_p):
                try:
                    shutil.copy2(src_p, dst_p)
                    copied_files.append(fname)
                except Exception:
                    pass
    return copied_files


recycle_desktop_cat_files()
if RECYCLED_DIR not in sys.path:
    sys.path.insert(0, RECYCLED_DIR)

try:
    import routine as recycled_routine
    import state_machine as recycled_sm
    TRAIT_TYPES = getattr(recycled_routine, "TRAIT_TYPES", {})
    EYE_COLOR_TYPES = getattr(recycled_routine, "EYE_COLOR_TYPES", {})
    TAIL_STYLE_TYPES = getattr(recycled_routine, "TAIL_STYLE_TYPES", {})
    ANIMATION_GROUPS = getattr(recycled_sm, "ANIMATION_GROUPS", {})
    SIT_FAMILY = getattr(recycled_sm, "SIT_FAMILY", ["sitting"])
    LOAF_FAMILY = getattr(recycled_sm, "LOAF_FAMILY", ["loaf"])
    SPLOOT_FAMILY = getattr(recycled_sm, "SPLOOT_FAMILY", ["sploot"])
    SLEEP_FAMILY = getattr(recycled_sm, "SLEEP_FAMILY", ["sleeping_curled"])
    DANCE_FAMILY = getattr(recycled_sm, "DANCE_FAMILY", ["dance_cyberpunk_neon_wave"])
    RUN_FAMILY = getattr(recycled_sm, "RUN_FAMILY", ["run_cheetah_sprint"])
    JUMP_FAMILY = getattr(recycled_sm, "JUMP_FAMILY", ["jump_starfish_soar"])
    EAT_FAMILY = getattr(recycled_sm, "EAT_FAMILY", ["eat_gourmet_sniff_bite"])
    DRINK_FAMILY = getattr(recycled_sm, "DRINK_FAMILY", ["drink_boba_tea"])
    MONEY_FAMILY = getattr(recycled_sm, "MONEY_FAMILY", ["money_happy_dance"])
    SPECIAL_BEHAVIOR_FAMILY = getattr(recycled_sm, "SPECIAL_BEHAVIOR_FAMILY", ["ai_eureka_lightbulb_perk"])
except Exception:
    TRAIT_TYPES = {
        "playful": "Hiếu Động (Thích chạy nhảy, vồ đồ)",
        "climber": "Leo Trèo (Thích ở trên thanh cao)",
        "foodie": "Háu Ăn (Nhanh đói, mê đồ ăn)",
        "curious": "Tò Mò (Hay ngó nghiêng, khám phá)",
        "acrobat": "Nhào Lộn (Chuyên nhảy cao & lộn vòng)",
        "zen_master": "Thiền Sư (Điềm tĩnh, thích ngồi thiền)"
    }
    EYE_COLOR_TYPES = {
        "emerald": "Xanh Ngọc (Emerald)",
        "amber": "Hổ Phách (Amber)",
        "sapphire": "Xanh Dương (Sapphire)",
        "gold": "Vàng Kim (Gold)",
        "heterochromia": "Mắt 2 Màu (Xanh - Vàng)"
    }
    TAIL_STYLE_TYPES = {
        "fluffy": "Đuôi Bông Xù (Bản to)",
        "long": "Đuôi Dài (Uốn lượn)",
        "normal": "Đuôi Chuẩn (Mềm mại)",
        "bobtail": "Đuôi Cụt (Tròn xinh)"
    }
    SIT_FAMILY = ["sitting", "sitting_tail_wrap", "blep_sit", "sit_polite_paws", "sit_paw_wave_hi"]
    LOAF_FAMILY = ["loaf", "paw_tuck_loaf", "loaf_purr_toast", "loaf_cozy_cloud"]
    SPLOOT_FAMILY = ["sploot", "sploot_superman", "sploot_melted_cheese", "liquid_puddle"]
    SLEEP_FAMILY = ["sleeping_curled", "sleep_bubble_snore", "sleep_cosmic_astral_snooze"]
    DANCE_FAMILY = ["dancing", "dance_cyberpunk_neon_wave", "breakdance", "money_happy_dance"]
    RUN_FAMILY = ["zoomies", "run_cheetah_sprint", "run_turbo_drift", "run_rocket_zoom"]
    JUMP_FAMILY = ["pouncing", "high_jump", "jump_starfish_soar", "backflip", "double_flip"]
    EAT_FAMILY = ["eat", "eat_cheek_stuff_hamster", "eat_chef_kiss_savor"]
    DRINK_FAMILY = ["drink_boba_tea", "boba_straw_slurp", "drinking"]
    MONEY_FAMILY = ["money_roll_bath", "money_paw_count", "money_happy_dance"]
    SPECIAL_BEHAVIOR_FAMILY = ["ai_detective_magnifying_sniff", "ai_eureka_lightbulb_perk", "ai_magic_cape_spin", "cat_yoga_routine"]
    ANIMATION_GROUPS = {}

CAT_BREEDS_PRESETS = {
    "nivida_cyber": {
        "name": "Mèo Thần Tài Nivida (Cyber Lime)",
        "body": "rgb(30, 41, 59)",
        "belly": "rgb(118, 185, 0)",
        "stroke": "rgb(15, 23, 42)",
        "pCol": "rgb(132, 204, 22)",
        "pattern": "points",
        "eyeColor": "emerald",
        "tailStyle": "fluffy"
    },
    "calico_lucky": {
        "name": "Mèo Tam Thể May Mắn (Calico)",
        "body": "rgb(255, 251, 235)",
        "belly": "rgb(255, 255, 255)",
        "stroke": "rgb(41, 37, 36)",
        "pCol": "rgb(249, 115, 22)",
        "pattern": "calico",
        "eyeColor": "amber",
        "tailStyle": "normal"
    },
    "tuxedo_boss": {
        "name": "Mèo Giám Đốc Vest Đen (Tuxedo)",
        "body": "rgb(39, 39, 42)",
        "belly": "rgb(248, 250, 252)",
        "stroke": "rgb(9, 9, 11)",
        "pCol": "rgb(24, 24, 27)",
        "pattern": "cow",
        "eyeColor": "gold",
        "tailStyle": "long"
    },
    "ginger_boba": {
        "name": "Mèo Cam Mê Trà Sữa (Orange Tabby)",
        "body": "rgb(251, 146, 60)",
        "belly": "rgb(255, 237, 213)",
        "stroke": "rgb(124, 45, 18)",
        "pCol": "rgb(234, 88, 12)",
        "pattern": "stripes",
        "eyeColor": "amber",
        "tailStyle": "fluffy"
    },
    "white_cloud": {
        "name": "Mèo Bạch Tuyết Mắt 2 Màu (Cloud)",
        "body": "rgb(248, 250, 252)",
        "belly": "rgb(255, 255, 255)",
        "stroke": "rgb(71, 85, 105)",
        "pCol": "rgb(226, 232, 240)",
        "pattern": "solid",
        "eyeColor": "heterochromia",
        "tailStyle": "fluffy"
    }
}


def strip_accents_cat(text):
    s = str(text or "").strip().lower()
    s = s.replace("đ", "d")
    nfd = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def find_matching_products_for_cat(query_str, limit=4):
    q_norm = strip_accents_cat(query_str)
    stop_words = {
        "meo", "oi", "cho", "toi", "tao", "minh", "mua", "bo", "them", "vao",
        "gio", "hang", "kiem", "tim", "giup", "mot", "cai", "chiec", "bo", "set",
        "san", "pham", "mon", "do", "nay", "di", "nha", "nhe", "voi", "re", "nhat"
    }
    tokens = [t for t in re.findall(r"[a-z0-9]+", q_norm) if t not in stop_words and len(t) >= 2]

    syn_map = {
        "gpu": ["rtx", "vga", "card", "5090", "4070", "do hoa"],
        "cpu": ["cpu", "core", "i7", "ryzen", "7800x3d", "vi xu ly", "chip"],
        "ram": ["ram", "ddr5", "kingston", "corsair", "gskill", "bo nho"],
        "mainboard": ["main", "mainboard", "bo mach", "b650"],
        "keyboard": ["phim", "ban phim", "keyboard", "keychron", "akko", "gasket"],
        "mouse": ["chuot", "mouse", "viper", "logitech", "cong thai hoc"],
        "headphones": ["tai nghe", "headphone", "sony", "anc", "bluetooth", "chup tai"],
        "watch": ["dong ho", "watch", "smartwatch", "massage", "co vai gay", "binh giu nhiet", "suc khoe", "dau moi"],
        "speaker": ["den", "loa", "speaker", "loc khong khi", "decor", "ngu"],
        "bag": ["balo", "tui", "bag", "cap", "di hoc", "laptop"]
    }

    inferred_cats = set()
    for cat_key, kw_list in syn_map.items():
        for kw in kw_list:
            if kw in q_norm:
                inferred_cats.add(cat_key)

    all_prods = query_db(
        """SELECT p.*, COALESCE(u.company_name, 'Nivida Mall') as company_name,
                  COALESCE(u.shop_tier, 'mall') as shop_tier
           FROM products p
           LEFT JOIN users u ON p.seller_id = u.id
           ORDER BY p.sold_count DESC, p.rating DESC"""
    )

    scored = []
    for p in all_prods:
        p_text = strip_accents_cat(f"{p.get('name', '')} {p.get('brand', '')} {p.get('category', '')} {p.get('description', '')}")
        score = 0
        for tk in tokens:
            if tk in p_text:
                score += 30
        if p.get("category") in inferred_cats:
            score += 25
        if score > 0:
            score += min(15, int(p.get("sold_count") or 0) // 25)
            scored.append((score, p))

    scored.sort(key=lambda x: x[0], reverse=True)
    if scored:
        return [item[1] for item in scored[:limit]], tokens

    return all_prods[:limit], tokens


def call_groq_for_cat_assistant(user_msg, context_summary):
    from services.admin_dispute.api import call_groq_with_fallback
    sys_prompt = (
        "Bạn là Mèo Lỏng Trợ Lý (Liquid Cat AI Assistant) siêu đáng yêu, thông minh và lém lỉnh trên sàn TMĐT Nivida. "
        "Hãy trả lời ngắn gọn (1-2 câu, dưới 160 ký tự), xưng 'Mèo' hoặc 'Em Mèo', có tiếng kêu 'Meow~' hoặc 'Nyan~' "
        "để hiển thị trong bong bóng chat trên đầu con mèo. "
        f"Thông tin hệ thống vừa thực thi cho khách: {context_summary}"
    )
    try:
        ai_reply = call_groq_with_fallback(sys_prompt, user_msg, force_json=False)
        if ai_reply and len(ai_reply.strip()) > 3:
            return ai_reply.strip()[:220]
    except Exception:
        pass
    return None


def process_cat_assistant_command(data):
    try:
        user_msg = str((data or {}).get("message") or "").strip()
        msg_norm = strip_accents_cat(user_msg)

        if not user_msg:
            return {
                "action_type": "IDLE_CHAT",
                "cat_state": "sit_paw_wave_hi",
                "cat_expr": "uwu",
                "bubble_text": "Meow~ Bạn muốn Mèo trèo lên thanh tìm kiếm săn đồ bỏ vào Giỏ hàng hay đổi giao diện Sáng/Tối nè? 🐾",
                "groq_used": False
            }

        if any(k in msg_norm for k in ["giao dien toi", "che do toi", "dark mode", "nen toi", "mau toi", "ban dem", "tat den"]):
            ctx = "Đã chuyển giao diện web sang chế độ Tối (Dark Mode)."
            ai_txt = call_groq_for_cat_assistant(user_msg, ctx)
            return {
                "action_type": "SET_THEME",
                "theme_mode": "dark",
                "cat_state": "ai_magic_cape_spin",
                "cat_expr": "cyber_visor_glow",
                "particle": "sparkle",
                "bubble_text": ai_txt or "Meow~ Úm ba la! Mèo đã bật Giao diện Tối (Dark Mode) dịu mắt cho bạn rồi nè! 🌙✨",
                "groq_used": bool(ai_txt)
            }

        if any(k in msg_norm for k in ["giao dien sang", "che do sang", "light mode", "nen sang", "mau sang", "bat den"]):
            ctx = "Đã chuyển giao diện web sang chế độ Sáng (Light Mode)."
            ai_txt = call_groq_for_cat_assistant(user_msg, ctx)
            return {
                "action_type": "SET_THEME",
                "theme_mode": "light",
                "cat_state": "sun_bask",
                "cat_expr": "sparkle_bliss_squint",
                "particle": "star",
                "bubble_text": ai_txt or "Nyan~ Mèo đã bật Giao diện Sáng (Light Mode) rực rỡ nắng ấm rồi nha! ☀️🐾",
                "groq_used": bool(ai_txt)
            }

        for preset_key, kw_list, label_name in [
            ("cyberpunk", ["cyberpunk", "mau hong", "neon"], "Cyberpunk Pink"),
            ("shopee", ["shopee", "mau cam"], "Cam Năng Động"),
            ("ocean", ["ocean", "xanh duong", "dai duong"], "Xanh Đại Dương"),
            ("nvidia", ["nvidia", "nivida", "xanh la", "mac dinh"], "Xanh Nivida")
        ]:
            if any(k in msg_norm for k in kw_list) and any(w in msg_norm for w in ["mau", "theme", "giao dien", "doi", "chuyen"]):
                return {
                    "action_type": "SET_STYLE_PRESET",
                    "style_preset": preset_key,
                    "cat_state": "dance_cyberpunk_neon_wave",
                    "cat_expr": "starry_hyped_grin",
                    "particle": "sparkle",
                    "bubble_text": f"Meow~ Đã đổi tông màu chủ đạo sang [{label_name}] cực chất luôn! 🎨🐾",
                    "groq_used": False
                }

        if any(k in msg_norm for k in ["diem danh", "checkin", "nhan xu"]):
            return {
                "action_type": "TRIGGER_CHECKIN",
                "cat_state": "money_happy_dance",
                "cat_expr": "gold_coin_eyes",
                "particle": "star",
                "bubble_text": "Meow~ Mèo đang nhảy lên bấm Điểm danh hàng ngày săn Xu và Lượt quay cho bạn đây! 🪙✨",
                "groq_used": False
            }

        for nav_kws, nav_url, nav_label in [
            (["voucher", "ma giam gia", "san ma"], "/services/vouchers_deals/vouchers.html", "Kho Voucher"),
            (["nong trai", "trong cay", "tuoi cay"], "/services/minigame/farm.html", "Nông Trại Cây Voucher"),
            (["vong quay", "quay thuong"], "/services/minigame/minigame.html", "Vòng Quay May Mắn"),
            (["so sanh", "wishlist", "yeu thich"], "/services/compare/compare.html", "Trang So Sánh & Wishlist"),
            (["xem gio hang", "mo gio hang", "thanh toan"], "/services/cart_checkout/cart.html", "Giỏ Hàng"),
            (["van don", "tracking", "don hang"], "/services/order_tracking/tracking.html", "Tra Cứu Vận Đơn"),
            (["kenh nguoi ban", "seller", "gian hang"], "/services/seller/seller-dashboard.html", "Kênh Người Bán"),
            (["quan tri", "admin"], "/services/admin_dispute/admin-center.html", "Trung Tâm Quản Trị Admin")
        ]:
            if any(k in msg_norm for k in nav_kws) and any(w in msg_norm for w in ["mo", "vao", "di", "sang", "trang", "xem", "toi"]):
                return {
                    "action_type": "NAVIGATE_PAGE",
                    "target_url": nav_url,
                    "cat_state": "run_rocket_zoom",
                    "cat_expr": "pure_joy_beam",
                    "particle": "dust",
                    "bubble_text": f"Meow~ Bám chắc nhé! Mèo dẫn bạn sang [{nav_label}] ngay đây! 🚀🐾",
                    "groq_used": False
                }

        if any(k in msg_norm for k in ["tra sua", "boba", "uong sua"]):
            return {
                "action_type": "DO_TRICK",
                "cat_state": "drink_boba_tea",
                "cat_expr": "boba_chew_bliss",
                "particle": "heart",
                "bubble_text": "Nyam nyam~ Trà sữa trân châu đường đen ngon bá cháy luôn chủ nhân ơi! 🧋😻",
                "groq_used": False
            }

        if any(k in msg_norm for k in ["an ca", "cho an", "doi bung"]):
            return {
                "action_type": "DO_TRICK",
                "cat_state": "eat_chef_kiss_savor",
                "cat_expr": "eat_starry_feast",
                "particle": "crumb",
                "bubble_text": "Meow măm măm~ Cá hồi tươi chuẩn 5 sao Michelin, cảm ơn chủ nhân nha! 🐟💖",
                "groq_used": False
            }

        if any(k in msg_norm for k in ["lon vong", "nhao lon", "backflip", "nhay cao"]):
            return {
                "action_type": "DO_TRICK",
                "cat_state": "double_flip",
                "cat_expr": "starry_hyped_grin",
                "particle": "star",
                "bubble_text": "Hựaaa! Xem Mèo biểu diễn cú nhảy lộn 2 vòng trên không (Double Flip) nè! 🤸‍♂️✨",
                "groq_used": False
            }

        if any(k in msg_norm for k in ["nhay mua", "dance", "quay"]):
            return {
                "action_type": "DO_TRICK",
                "cat_state": "dance_cyberpunk_neon_wave",
                "cat_expr": "rich_sunglasses_gold",
                "particle": "music",
                "bubble_text": "Meow xập xình~ Lên nhạc đi chủ nhân ơi, Mèo quẩy điệu Cyberpunk Neon nè! 🎵🕶️",
                "groq_used": False
            }

        if any(k in msg_norm for k in ["ngu", "nam", "banh mi", "loaf", "tan chay", "sploot"]):
            st_choice = "loaf_purr_toast" if ("banh mi" in msg_norm or "loaf" in msg_norm) else ("sploot_melted_cheese" if "tan chay" in msg_norm else "sleep_bubble_snore")
            return {
                "action_type": "DO_TRICK",
                "cat_state": st_choice,
                "cat_expr": "sleepy_drool_bubble",
                "particle": "zzz",
                "bubble_text": "Khò khò... Mèo nằm ườn hóa lỏng nghỉ ngơi một chút đây~ 💤🍞",
                "groq_used": False
            }

        hunt_triggers = [
            "tim", "kiem", "de xuat", "goi y", "tu van", "bo gio", "bo vao gio",
            "them vao gio", "bo ro", "them gio", "mua", "dat", "lay", "chon",
            "rtx", "vga", "card", "ban phim", "phim", "chuot", "tai nghe",
            "dong ho", "massage", "balo", "tui", "den", "loa", "loc khong khi",
            "ram", "cpu", "main", "binh giu nhiet", "do", "mon", "san pham"
        ]
        if any(k in msg_norm for k in hunt_triggers):
            want_many = any(k in msg_norm for k in ["nhieu", "cac", "may", "2", "3", "4", "danh sach", "de xuat", "goi y"])
            limit_cnt = 2 if want_many else 1
            matched_prods, tokens = find_matching_products_for_cat(user_msg, limit=limit_cnt)
            if matched_prods:
                kw_display = " ".join(tokens) if tokens else user_msg[:26]
                names_str = ", ".join([f"{p['name'][:30]} ({int(float(p.get('price') or 0)):,} Xu)" for p in matched_prods])
                ctx = f"Mèo đã trèo lên thanh tìm kiếm gõ '{kw_display}', nhảy xuống chọn {len(matched_prods)} món ({names_str}) và bỏ thẳng vào Giỏ hàng kèm nhãn 'Mèo AI Đề Xuất'."
                ai_txt = call_groq_for_cat_assistant(user_msg, ctx)
                return {
                    "action_type": "HUNT_AND_ADD_TO_CART",
                    "search_query": kw_display,
                    "products": matched_prods,
                    "cat_state": "carrying",
                    "cat_expr": "money_eyes",
                    "particle": "heart",
                    "bubble_text": ai_txt or f"Meow~ Đã tìm '{kw_display}' và tha {len(matched_prods)} món ({names_str}) bỏ thẳng vào Giỏ hàng (Gắn nhãn 🐱 Mèo AI Đề Xuất) cho bạn rồi nha! 🛒🐾",
                    "groq_used": bool(ai_txt)
                }

        ai_txt = call_groq_for_cat_assistant(user_msg, "Trò chuyện tư vấn thân thiện với khách hàng trên sàn Nivida.")
        return {
            "action_type": "CHAT_REPLY",
            "cat_state": random.choice(["sit_paw_wave_hi", "ai_eureka_lightbulb_perk", "head_tilt"]),
            "cat_expr": random.choice(["lovestruck_sparkle", "uwu", "pure_joy_beam"]),
            "particle": "heart",
            "bubble_text": ai_txt or "Meow~ Bạn hãy bảo Mèo: 'Tìm card RTX 4070', 'Đề xuất bàn phím cơ', 'Mua máy massage' hoặc 'Đổi giao diện tối' để Mèo trèo lên tìm và bỏ thẳng vào Giỏ hàng cho nhé! 🐾✨",
            "groq_used": bool(ai_txt)
        }
    except Exception as e:
        return {
            "action_type": "ERROR_RECOVERY",
            "cat_state": "sit_polite_paws",
            "cat_expr": "uwu",
            "particle": "sparkle",
            "bubble_text": f"Meow~ Hệ thống vừa tự động xử lý ngoại lệ an toàn ({str(e)[:45]}). Bạn thử gõ lại lệnh cho Mèo nhé! 🐾",
            "groq_used": False
        }
