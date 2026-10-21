from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import uvicorn
import os

from backend.database.db_manager import init_db
from backend.controllers import auth_controller
from backend.controllers.garden_controller import router as garden_router
from backend.controllers.seller_controller import router as seller_router

app = FastAPI(title="Nvidia Sales Manager API")

# 1. Khởi tạo Database khi ứng dụng vừa khởi động
@app.on_event("startup")
def startup_event():
    init_db()

# 2. Đăng ký các API Router
app.include_router(auth_controller.router)
app.include_router(garden_router)
app.include_router(seller_router)

public_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")
uploads_dir = os.path.join(public_dir, "assets", "uploads")
os.makedirs(uploads_dir, exist_ok=True)

app.mount("/assets/uploads", StaticFiles(directory=uploads_dir), name="uploads")
app.mount("/public", StaticFiles(directory=public_dir, html=True), name="public")

# Keep root-relative links such as /features/... working in the frontend.
@app.get("/")
def home():
    return RedirectResponse(url="/features/home_auth/index.html")

app.mount("/", StaticFiles(directory=public_dir, html=True), name="static")

if __name__ == "__main__":
    uvicorn.run(
        "app:app", 
        host="127.0.0.1", 
        port=8000, 
        reload=True,
        reload_excludes=["*.db", "*.sqlite", "*.sqlite3"]  # Chặn tự động restart liên tục khi DB ghi dữ liệu
    )