import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from backend.controllers.auth_controller import router as auth_router
from backend.controllers.seller_controller import router as seller_router
from backend.controllers.garden_controller import router as garden_router
from backend.database.db_manager import init_db
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

app.include_router(auth_router)
app.include_router(seller_router)
app.include_router(garden_router)

public_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'public')
uploads_dir = os.path.join(public_dir, 'assets', 'uploads')
os.makedirs(uploads_dir, exist_ok=True)

app.mount("/assets/uploads", StaticFiles(directory=uploads_dir), name="uploads")
app.mount("/", StaticFiles(directory=public_dir, html=True), name="public")

if __name__ == "__main__":
    uvicorn.run("backend.core.server:app", host="0.0.0.0", port=8000, reload=True, reload_excludes=["*.db", "*.sqlite", "*.sqlite3"])