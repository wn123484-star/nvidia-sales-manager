from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import hashlib
import jwt
import datetime

# Sử dụng 2 hàm quản lý CSDL an toàn từ db_manager
from backend.database.db_manager import execute_read, execute_write

router = APIRouter(prefix="/api/auth", tags=["auth"])
SECRET_KEY = "WILLIAM_CMC_SECRET_KEY"
security = HTTPBearer()

class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str
    gender: str
    location: str
    dob: str
    terms_accepted: bool
    role: str = "user"

class LoginRequest(BaseModel):
    email: str
    password: str

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def create_jwt_token(user_id: int, role: str) -> str:
    payload = {
        "user_id": user_id,
        "role": role,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=7)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

@router.post("/register")
def register(user: RegisterRequest):
    if not user.terms_accepted:
        raise HTTPException(status_code=400, detail="Must accept terms")
    
    # 1. Kiểm tra email đã tồn tại chưa
    existing_users = execute_read("SELECT id FROM users WHERE email = ?", (user.email,))
    if existing_users:
        raise HTTPException(status_code=400, detail="Email already registered")
        
    # 2. Thêm người dùng mới (Tự động commit và đóng kết nối CSDL)
    hashed_pw = hash_password(user.password)
    query = """
        INSERT INTO users (email, password_hash, full_name, gender, location, dob, terms_accepted, role) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """
    params = (
        user.email, 
        hashed_pw, 
        user.full_name, 
        user.gender, 
        user.location, 
        user.dob, 
        user.terms_accepted, 
        user.role
    )
    
    try:
        execute_write(query, params)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Could not create user account")
        
    return {"message": "Registration successful"}

@router.post("/login")
def login(credentials: LoginRequest):
    # 1. Truy vấn lấy thông tin tài khoản
    users = execute_read("SELECT * FROM users WHERE email = ?", (credentials.email,))
    
    if not users:
        raise HTTPException(status_code=401, detail="Invalid credentials")
        
    user = users[0]
    
    # 2. Kiểm tra mật khẩu
    if user["password_hash"] != hash_password(credentials.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
        
    # 3. Tạo JWT Token
    token = create_jwt_token(user["id"], user["role"])
    
    return {
        "message": "Login successful", 
        "token": token, 
        "full_name": user["full_name"],
        "user_id": user["id"],
        "role": user["role"]
    }

@router.post("/upgrade-seller")
def upgrade_seller(current_user: dict = Depends(get_current_user)):
    user_id = current_user.get("user_id")
    if not user_id:
        raise HTTPException(status_code=400, detail="Invalid user session")
        
    query = "UPDATE users SET role = 'seller' WHERE id = ?"
    execute_write(query, (user_id,))
    
    return {"message": "Upgraded successfully"}