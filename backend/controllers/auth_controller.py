from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import hashlib
from backend.database.db_manager import get_db_connection

router = APIRouter(prefix="/api/auth", tags=["auth"])

class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str
    gender: str
    location: str
    dob: str
    terms_accepted: bool

class LoginRequest(BaseModel):
    email: str
    password: str

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

@router.post("/register")
def register(user: RegisterRequest):
    if not user.terms_accepted:
        raise HTTPException(status_code=400, detail="Must accept terms")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE email = ?", (user.email,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Email already registered")
        
    hashed_pw = hash_password(user.password)
    
    cursor.execute(
        "INSERT INTO users (email, password_hash, full_name, gender, location, dob, terms_accepted) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user.email, hashed_pw, user.full_name, user.gender, user.location, user.dob, user.terms_accepted)
    )
    conn.commit()
    conn.close()
    
    return {"message": "Registration successful"}

@router.post("/login")
def login(credentials: LoginRequest):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE email = ?", (credentials.email,))
    user = cursor.fetchone()
    conn.close()
    
    if not user or user["password_hash"] != hash_password(credentials.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
        
    return {"message": "Login successful", "user_id": user["id"], "full_name": user["full_name"]}