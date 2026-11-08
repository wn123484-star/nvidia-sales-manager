import datetime
import random

CHRONO_TYPES = {
    "morning": "Sáng Sớm (Năng động ban ngày)",
    "afternoon": "Buổi Chiều (Hoạt bát chiều tối)",
    "evening": "Hoàng Hôn (Thích chạng vạng)",
    "night": "Cú Đêm (Quẩy ban đêm)"
}

TRAIT_TYPES = {
    "playful": "Hiếu Động (Thích chạy nhảy, vồ đồ)",
    "climber": "Leo Trèo (Thích ở trên thanh cao)",
    "foodie": "Háu Ăn (Nhanh đói, mê đồ ăn)",
    "clean": "Sạch Sẽ (Chăm chải chuốt, liếm lông)",
    "lazy": "Lười Biếng (Thích nằm ườn, ngủ nướng)",
    "introvert": "Trầm Tính (Thích yên tĩnh một mình, né đám đông)",
    "icon_organizer": "Ngăn Nắp (Chuyên đi xếp gọn Icon Desktop)",
    "icon_thief": "Siêu Trộm Icon (Chuyên tha & giấu Icon)",
    "mischievous": "Tinh Nghịch (Hay bới rác, trêu bạn)",
    "affectionate": "Tình Cảm (Hay đập tay, liếm lông & cọ má)",
    "curious": "Tò Mò (Hay ngó nghiêng, khám phá)",
    "musical": "Yêu Nhạc (Mê nhảy múa theo điệu nhạc)",
    "acrobat": "Nhào Lộn (Chuyên nhảy cao & lộn vòng)",
    "food_critic": "Sành Ăn (Thưởng thức tinh tế, nhai kỹ)",
    "hyperactive": "Tăng Động (Chạy nhảy siêu tốc liên hoàn)",
    "shadow_stalker": "Săn Mồi Đêm (Chuyên rình bắt bướm & bóng ma)",
    "zen_master": "Thiền Sư (Điềm tĩnh, thích ngồi thiền & tắm nắng)",
    "tsundere": "Đỏng Đảnh (Ngoài lạnh lùng trong tình cảm)",
    "cliff_watcher": "Thích Ngắm Vực Cao (Mê ngồi rìa điểm cao ngắm xuống)",
    "peacekeeper": "Hòa Giải Viên (Biết nhường đường, không chen lấn)",
    "parkour_master": "Cao Thủ Parkour (Bật nhảy vượt địa hình & mèo khác)",
    "daydreamer": "Mơ Mộng (Hay ngẩn ngơ đếm mây, ngắm sao)"
}

CONFLICTING_TRAITS = {
    "lazy": {"playful", "hyperactive", "acrobat", "parkour_master"},
    "playful": {"lazy", "introvert"},
    "hyperactive": {"lazy", "introvert", "zen_master", "daydreamer"},
    "introvert": {"affectionate", "playful", "hyperactive"},
    "affectionate": {"introvert", "tsundere"},
    "tsundere": {"affectionate", "peacekeeper"},
    "icon_organizer": {"icon_thief", "mischievous"},
    "icon_thief": {"icon_organizer", "peacekeeper"},
    "mischievous": {"icon_organizer", "zen_master", "clean", "peacekeeper"},
    "clean": {"mischievous"},
    "zen_master": {"hyperactive", "mischievous"},
    "foodie": {"food_critic"},
    "food_critic": {"foodie"},
    "acrobat": {"lazy"},
    "parkour_master": {"lazy"},
    "peacekeeper": {"mischievous", "tsundere", "icon_thief"},
    "daydreamer": {"hyperactive"}
}

EYE_COLOR_TYPES = {
    "amber": "Hổ Phách (Amber)",
    "emerald": "Xanh Ngọc (Emerald)",
    "sapphire": "Xanh Dương (Sapphire)",
    "gold": "Vàng Kim (Gold)",
    "amethyst": "Tím Thạch Anh (Amethyst)",
    "ruby": "Đỏ Hồng Ngọc (Ruby)",
    "cyan_ice": "Xanh Băng Giá (Ice Cyan)",
    "jade_lime": "Lục Bảo Non (Jade Lime)",
    "sunset_orange": "Cam Hoàng Hôn (Sunset)",
    "sakura_rose": "Hồng Anh Đào (Sakura)",
    "heterochromia": "Mắt 2 Màu (Xanh - Vàng)",
    "hetero_rose_ice": "Mắt 2 Màu (Hồng - Băng)",
    "hetero_emerald_gold": "Mắt 2 Màu (Ngọc - Vàng)",
    "obsidian": "Đen Tuyền (Obsidian)"
}

TAIL_STYLE_TYPES = {
    "normal": "Đuôi Chuẩn (Mềm mại)",
    "long": "Đuôi Dài (Uốn lượn)",
    "short": "Đuôi Ngắn (Vẫy nhanh)",
    "bobtail": "Đuôi Cụt (Tròn xinh)",
    "fluffy": "Đuôi Bông Xù (Bản to)"
}


def sanitize_traits(raw_traits, fill_random=True, min_count=3, max_count=5):
    valid_keys = list(TRAIT_TYPES.keys())
    accepted = []
    if isinstance(raw_traits, list):
        for t in raw_traits:
            if t in TRAIT_TYPES and t not in accepted:
                conflicts = CONFLICTING_TRAITS.get(t, set())
                if not any(existing in conflicts or t in CONFLICTING_TRAITS.get(existing, set()) for existing in accepted):
                    accepted.append(t)
                    if len(accepted) >= max_count:
                        break

    if fill_random:
        target_cnt = max(min_count, min(max_count, len(accepted) if len(accepted) >= min_count else random.randint(min_count, max_count)))
        pool = list(valid_keys)
        random.shuffle(pool)
        for cand in pool:
            if len(accepted) >= target_cnt:
                break
            if cand not in accepted:
                conflicts = CONFLICTING_TRAITS.get(cand, set())
                if not any(existing in conflicts or cand in CONFLICTING_TRAITS.get(existing, set()) for existing in accepted):
                    accepted.append(cand)

    if not accepted:
        accepted = ["playful", "curious", "climber"]
    return accepted[:max_count]


class RoutineManager:
    def __init__(self):
        self.last_hour = datetime.datetime.now().hour

    def get_routine_modifier(self):
        now_h = datetime.datetime.now().hour
        self.last_hour = now_h
        if 0 <= now_h < 6:
            return "late_night"
        elif 6 <= now_h < 12:
            return "morning"
        elif 12 <= now_h < 18:
            return "afternoon"
        else:
            return "evening"

    def is_cat_sleepy_time(self, chrono_type):
        mod = self.get_routine_modifier()
        if chrono_type == "morning" and mod in ("evening", "late_night"):
            return True
        if chrono_type == "afternoon" and mod == "late_night":
            return True
        if chrono_type == "evening" and mod == "morning":
            return True
        if chrono_type == "night" and mod in ("morning", "afternoon"):
            return True
        return False

    def is_cat_peak_time(self, chrono_type):
        mod = self.get_routine_modifier()
        if chrono_type == "morning" and mod == "morning":
            return True
        if chrono_type == "afternoon" and mod == "afternoon":
            return True
        if chrono_type == "evening" and mod == "evening":
            return True
        if chrono_type == "night" and mod == "late_night":
            return True
        return False
