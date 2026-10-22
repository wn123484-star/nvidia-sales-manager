from flask import Blueprint, jsonify

bp = Blueprint("minigame_service", __name__)

@bp.route("/status", methods=["GET"])
def get_minigame_status():
    return jsonify({
        "status": "under_development",
        "title": "Khu Vườn Nvidia & Mini Game Săn Voucher",
        "message": "Hệ thống Mini Game đang trong giai đoạn nâng cấp kiến trúc Microservice. Vui lòng quay lại sau!",
        "upcoming_games": [
            {
                "id": "nvidia_farm",
                "name": "Nông Trại Nvidia (Trồng Cây Săn Xu)",
                "reward": "Voucher giảm 100.000đ & Xu thưởng",
                "progress": 85
            },
            {
                "id": "lucky_spin",
                "name": "Vòng Quay Siêu Tốc RTX",
                "reward": "Cơ hội trúng Chuột Gaming & Mã Freeship",
                "progress": 70
            },
            {
                "id": "gpu_quiz",
                "name": "Đấu Trường Kiến Thức Phần Cứng",
                "reward": "Nhận ngay 50.000đ vào Ví Nvidia",
                "progress": 60
            }
        ]
    })