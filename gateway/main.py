import sys
from fastapi import FastAPI, Form, HTTPException, Depends
import requests
import os
from dotenv import load_dotenv
from fastapi.security import OAuth2PasswordBearer
from starlette.middleware.cors import CORSMiddleware
from .schemas import UserRegisteration, GenerateOtp, VerifyOtp

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))
app = FastAPI()

AUTH_BASE_URL= os.environ.get('AUTH_BASE_URL')
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
oauth2schema = OAuth2PasswordBearer(f"{AUTH_BASE_URL}/api/token")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Or specify front-end domain(s)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/auth/token", tags=["Authentication Service"])
async def login(
    username: str = Form(...),
    password: str = Form(...)
):
    try:
        response = requests.post(
            f"{AUTH_BASE_URL}/api/token",
            data={"username": username, "password": password}
        )
        if response.status_code == 200:
            return response.json()
        else:
            raise HTTPException(status_code=response.status_code, detail=response.json())
    except requests.exceptions.ConnectionError:
        raise HTTPException(status_code=503, detail="Authentication service is unavailable")


@app.post("/auth/register", tags=['Authentication Service'])
async def registeration(user_data: UserRegisteration):
    try:
        response = requests.post(f"{AUTH_BASE_URL}/api/users", json={"name": user_data.name, "email": user_data.email,
                                                                     "password": user_data.password})
        if response.status_code == 200:
            return response.json()
        else:
            try:
                error_detail = response.json()
            except ValueError:
                error_detail = response.text or "Unknown error"
            raise HTTPException(status_code=response.status_code, detail=error_detail)
    except requests.exceptions.ConnectionError:
        raise HTTPException(status_code=503, detail="Authentication service is unavailable")


@app.post("/auth/generate_otp", tags=['Authentication Service'])
async def generate_otp(user_data: GenerateOtp):
    try:
        response = requests.post(f"{AUTH_BASE_URL}/api/users/generate_otp", json={"email": user_data.email})
        if response.status_code == 200:
            return response.json()
        else:
            raise HTTPException(status_code=response.status_code, detail=response.json())
    except requests.exceptions.ConnectionError:
        raise HTTPException(status_code=503, detail="Authentication service is unavailable")


@app.post("/auth/verify_otp", tags=['Authentication Service'])
async def verify_otp(user_data: VerifyOtp):
    try:
        response = requests.post(f"{AUTH_BASE_URL}/api/users/verify_otp",
                                 json={"email": user_data.email, "otp": user_data.otp})
        if response.status_code == 200:
            return response.json()
        else:
            raise HTTPException(status_code=response.status_code, detail=response.json())
    except requests.exceptions.ConnectionError:
        raise HTTPException(status_code=503, detail="Authentication service is unavailable")


@app.get("/")
async def check_api(token: str = Depends(oauth2schema)):
    return {"status": "Connected to API Successfully"}
