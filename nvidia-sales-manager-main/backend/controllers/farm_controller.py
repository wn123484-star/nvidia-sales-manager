import time
import uuid
from fastapi import APIRouter

router = APIRouter(tags=["farm"])

global_farm_state = {
    "wallet": 500000,
    "coins": 5000,
    "plots": [{"id": i, "unlocked": True if i < 7 else False, "plant": None} for i in range(16)],
    "seeds": {"carrot:coin": 6, "carrot:money": 2},
    "catalog": [
        {"id": "carrot", "name": "Cà rốt", "hours": 2, "coin_price": 50, "coin_reward": 100, "money_price": 500, "money_reward": 1000, "voucher": {"label": "Giảm 10k", "category": "Mọi đơn", "minimum": 50000}}
    ],
    "produce": [],
    "vouchers": [],
    "purchases": [],
    "tasks": [],
    "history": [],
    "clock": {"speed": 1},
    "stock": {"remaining": 300, "personal_remaining": 10},
    "unlock_price": 500,
    "logical_time": time.time()
}

def update_plants_growth():
    current_time = time.time()
    speed = global_farm_state["clock"]["speed"]
    for plot in global_farm_state["plots"]:
        plant = plot["plant"]
        if plant and not plant["needs_water"] and plant["stage"] < 2:
            elapsed = (current_time - plant["started"]) * speed
            if elapsed >= plant["stage_seconds"]:
                plant["stage"] += 1
                if plant["stage"] < 2:
                    plant["needs_water"] = True
                    plant["started"] = current_time
                else:
                    plant["needs_water"] = False

@router.get("/state")
async def get_farm_state():
    update_plants_growth()
    global_farm_state["logical_time"] = time.time()
    return global_farm_state

@router.post("/action")
async def perform_action(action_data: dict):
    global global_farm_state
    update_plants_growth()
    
    action = action_data.get("action")
    
    if action in ["plant", "plant_many"]:
        plots = action_data.get("plots") if action == "plant_many" else [action_data.get("plot")]
        seed_key = action_data.get("seed")
        
        for plot_id in plots:
            if seed_key in global_farm_state["seeds"] and global_farm_state["seeds"][seed_key] > 0:
                global_farm_state["seeds"][seed_key] -= 1
                crop_id, kind = seed_key.split(":")
                
                catalog_item = next(c for c in global_farm_state["catalog"] if c["id"] == crop_id)
                reward = catalog_item["coin_reward"] if kind == "coin" else catalog_item["money_reward"]
                
                global_farm_state["plots"][plot_id]["plant"] = {
                    "crop": crop_id, "kind": kind, "name": catalog_item["name"], 
                    "stage": 0, "needs_water": True, "started": time.time(),
                    "stage_seconds": catalog_item["hours"] * 3600 / 2,
                    "reward": reward
                }
        global_farm_state["notice"] = f"Đã gieo thành công {len(plots)} hạt giống."

    elif action in ["water", "water_many"]:
        plots = action_data.get("plots") if action == "water_many" else [action_data.get("plot")]
        for plot_id in plots:
            if global_farm_state["plots"][plot_id]["plant"]:
                global_farm_state["plots"][plot_id]["plant"]["needs_water"] = False
                global_farm_state["plots"][plot_id]["plant"]["started"] = time.time()
        global_farm_state["notice"] = "Đã tưới nước! Cây đang phát triển."

    elif action in ["harvest", "harvest_all"]:
        harvested_count = 0
        plots = range(16) if action == "harvest_all" else [action_data.get("plot")]
        
        for plot_id in plots:
            plant = global_farm_state["plots"][plot_id]["plant"]
            if plant and plant["stage"] == 2:
                harvested_count += 1
                if plant["kind"] == "coin":
                    global_farm_state["coins"] += plant["reward"]
                elif plant["kind"] == "money":
                    global_farm_state["produce"].append({
                        "id": str(uuid.uuid4()), "crop": plant["crop"], "name": plant["name"],
                        "kind": "money", "reward": plant["reward"], "harvested_at": time.time(), "sold": False
                    })
                elif plant["kind"] == "voucher":
                    global_farm_state["vouchers"].append({
                        "id": f"VOUCHER-{str(uuid.uuid4())[:6].upper()}", "label": "Giảm 10k", "category": "Mọi đơn", 
                        "minimum": 50000, "maximum": 10000, "expires_at": time.time() + 2592000
                    })
                global_farm_state["plots"][plot_id]["plant"] = None
        global_farm_state["notice"] = f"Đã thu hoạch {harvested_count} cây."

    elif action == "buy":
        seed_key = action_data.get("seed")
        quantity = action_data.get("quantity", 1)
        crop_id, kind = seed_key.split(":")
        catalog_item = next(c for c in global_farm_state["catalog"] if c["id"] == crop_id)
        
        price = catalog_item[f"{kind}_price"] * quantity
        if kind == "coin" and global_farm_state["coins"] >= price:
            global_farm_state["coins"] -= price
        elif kind == "money" and global_farm_state["wallet"] >= price:
            global_farm_state["wallet"] -= price
        else:
            return {"error": "Số dư không đủ!"}
            
        global_farm_state["seeds"][seed_key] = global_farm_state["seeds"].get(seed_key, 0) + quantity
        global_farm_state["notice"] = f"Đã mua {quantity} hạt {catalog_item['name']}."

    elif action == "unlock":
        plot_id = action_data.get("plot")
        cost = global_farm_state["unlock_price"]
        if global_farm_state["coins"] >= cost:
            global_farm_state["coins"] -= cost
            global_farm_state["plots"][plot_id]["unlocked"] = True
            global_farm_state["unlock_price"] += 250
            global_farm_state["notice"] = f"Mở khóa thành công ô đất số {plot_id + 1}."

    elif action == "sell":
        produce_id = action_data.get("produce")
        for item in global_farm_state["produce"]:
            if item["id"] == produce_id and not item["sold"]:
                item["sold"] = True
                global_farm_state["wallet"] += item["reward"]
                global_farm_state["notice"] = f"Đã bán thành công, nhận {item['reward']} đ."
                break

    elif action == "demo_add":
        currency = action_data.get("currency")
        global_farm_state[currency] += action_data.get("amount", 0)
        global_farm_state["notice"] = f"Đã buff thêm {action_data.get('amount')} vào tài khoản!"

    elif action == "demo_grow":
        plot_target = action_data.get("plot")
        plots = [plot_target] if plot_target is not None else range(16)
        for p in plots:
            if global_farm_state["plots"][p]["plant"]:
                global_farm_state["plots"][p]["plant"]["stage"] = 2
                global_farm_state["plots"][p]["plant"]["needs_water"] = False
        global_farm_state["notice"] = "Toàn bộ cây đã trưởng thành (Sử dụng hack)!"

    elif action == "speed":
        global_farm_state["clock"]["speed"] = action_data.get("speed", 1)
        global_farm_state["notice"] = "Đã thay đổi tốc độ thời gian."

    global_farm_state["logical_time"] = time.time()
    return global_farm_state