from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.database.db_manager import get_db_connection
import datetime

router = APIRouter(prefix="/api/garden", tags=["garden"])

class WaterRequest(BaseModel):
    user_id: int

@router.post("/water")
def water_plant(req: WaterRequest):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM user_garden WHERE user_id = ?", (req.user_id,))
    garden = cursor.fetchone()
    
    now = datetime.datetime.now().isoformat()
    
    if garden:
        cursor.execute(
            "UPDATE user_garden SET plant_level = plant_level + 1, last_watered = ? WHERE user_id = ?",
            (now, req.user_id)
        )
    else:
        cursor.execute(
            "INSERT INTO user_garden (user_id, plant_level, last_watered) VALUES (?, 1, ?)",
            (req.user_id, now)
        )
        
    conn.commit()
    
    cursor.execute("SELECT plant_level FROM user_garden WHERE user_id = ?", (req.user_id,))
    new_level = cursor.fetchone()["plant_level"]
    conn.close()
    return {"message": "Watered successfully", "plant_level": new_level}