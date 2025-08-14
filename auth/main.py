import os
from urllib.parse import urlparse
import pika
from starlette.middleware.cors import CORSMiddleware
from .models import User
from .database import SessionLocal, Base, engine
from fastapi import FastAPI, Form, Depends, HTTPException
import logging
from .schemas import User as UserSchema, GenerateOtp, VerifyOtp
from .schemas import UserCreate
from sqlalchemy import orm
from .service import get_user_by_email, create_user_in_db, get_current_user, create_token, authenticate_user, \
    generate_otp, send_otp


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


app = FastAPI()
logging.basicConfig(level=logging.INFO)
Base.metadata.create_all(engine)

# RABBITMQ_URL = os.environ.get("RABBITMQ_URL")
# connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_URL))

RABBITMQ_URL = os.environ.get("RABBITMQ_URL")
parsed_url = urlparse(RABBITMQ_URL)

credentials = pika.PlainCredentials(parsed_url.username, parsed_url.password)
connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host=parsed_url.hostname,
        port=parsed_url.port,
        credentials=credentials
    )
)
channel = connection.channel()
channel.queue_declare(queue='notification_service')

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Or specify front-end domain(s)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/users", tags=['User Auth'])
async def create_user_endpoint(
        user: UserCreate,
        db: orm.Session = Depends(get_db)):
    db_user = await get_user_by_email(email=user.email, db=db)
    if db_user:
        logging.info('User with that email already exists')
        raise HTTPException(
            status_code=200,
            detail="User with that email already exists")
    created_user  = await create_user_in_db(user=user, db=db)
    return {
        "message": "User Registered, Please verify email to activate account !",
        "user_id": created_user.id,
    }


@app.post("/api/token", tags=['User Auth'])
async def generate_token(
        username: str = Form(...),
        password: str = Form(...),
        db: orm.Session = Depends(get_db)):
    user = await authenticate_user(email=username, password=password, db=db)
    if user == "is_verified_false":
        logging.info('Email verification is pending. Please verify your email to proceed. ')
        raise HTTPException(
            status_code=403, detail="Email verification is pending. Please verify your email to proceed.")
    if not user:
        logging.info('Invalid Credentials')
        raise HTTPException(
            status_code=401, detail="Invalid Credentials")
    token_data = await create_token(user=user)
    logging.info(f"Generated Token: {token_data}")
    return token_data


@app.get("/api/users/me", response_model=UserSchema, tags=['User Auth'])
async def get_user(user: User = Depends(get_current_user)):
    return user


@app.post("/api/users/generate_otp", response_model=str, tags=["User Auth"])
async def send_otp_mail(userdata: GenerateOtp, db: orm.Session = Depends(get_db)):
    user = await get_user_by_email(email=userdata.email, db=db)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.is_verified:
        raise HTTPException(status_code=400, detail="User is already verified")
    # Generate and send OTP
    otp = generate_otp()
    send_otp(userdata.email, otp, channel)
    # Store the OTP in the database
    user.otp = otp
    db.add(user)
    db.commit()
    return "OTP sent to your email"


@app.post("/api/users/verify_otp", tags=["User Auth"])
async def verify_otp(userdata: VerifyOtp, db: orm.Session = Depends(get_db)):
    user = await get_user_by_email(email=userdata.email, db=db)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not user.otp or user.otp != userdata.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    # Update user's is_verified field
    user.is_verified = True
    user.otp = None  # Clear the OTP
    db.add(user)
    db.commit()
    return "Email verified successfully"