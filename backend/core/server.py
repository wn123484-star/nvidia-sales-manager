from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from backend.controllers.auth_controller import router as auth_router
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

public_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'public')
app.mount("/", StaticFiles(directory=public_dir, html=True), name="public")