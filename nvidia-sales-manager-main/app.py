from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from contextlib import asynccontextmanager
import uvicorn
import os
from backend.database.db_manager import init_db
from backend.controllers import auth_controller
from backend.controllers.farm_controller import router as farm_router
from backend.controllers.seller_controller import router as seller_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="Nvidia Sales Manager API", lifespan=lifespan)

app.include_router(auth_controller.router, prefix="/api/auth")
app.include_router(farm_router, prefix="/api/farm")
app.include_router(seller_router, prefix="/api/seller")

public_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")
uploads_dir = os.path.join(public_dir, "assets", "uploads")
os.makedirs(uploads_dir, exist_ok=True)

app.mount("/assets/uploads", StaticFiles(directory=uploads_dir), name="uploads")

@app.get("/")
def home():
    return RedirectResponse(url="/features/home_auth/index.html")

app.mount("/", StaticFiles(directory=public_dir, html=True), name="public")

if __name__ == "__main__":
    uvicorn.run(
        "app:app", 
        host="127.0.0.1", 
        port=8000, 
        reload=True,
        reload_excludes=["*.db", "*.sqlite", "*.sqlite3"]
    )