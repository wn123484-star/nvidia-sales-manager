import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from backend.controllers.auth_controller import router as auth_router
from backend.controllers.seller_controller import router as seller_router
from backend.controllers.product_controller import router as product_router
from backend.controllers.farm_controller import router as farm_router
from backend.controllers.order_controller import router as order_router
from backend.database.db_manager import init_db
import os
import socket

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

app.include_router(auth_router, prefix="/api")
app.include_router(seller_router, prefix="/api")
app.include_router(product_router, prefix="/api")
app.include_router(farm_router, prefix="/api")
app.include_router(order_router, prefix="/api")

public_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'public')
uploads_dir = os.path.join(public_dir, 'assets', 'uploads')
os.makedirs(uploads_dir, exist_ok=True)

@app.get("/")
def read_root():
    return RedirectResponse(url="/features/home_auth/index.html")

app.mount("/assets/uploads", StaticFiles(directory=uploads_dir), name="uploads")
app.mount("/", StaticFiles(directory=public_dir, html=True), name="public")

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

if __name__ == "__main__":
    local_ip = get_local_ip()
    print("==================================================")
    print(f"🚀 Nền tảng E-commerce & Farm đang chạy tại:")
    print(f"👉 Localhost : http://127.0.0.1:8000")
    print(f"👉 Mạng LAN  : http://{local_ip}:8000")
    print("==================================================")
    uvicorn.run("backend.core.server:app", host="0.0.0.0", port=8000, reload=True, reload_excludes=["*.db", "*.sqlite", "*.sqlite3"])