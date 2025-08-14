import json
import random
import time
from urllib.parse import urlparse
import pika
from sqlalchemy import orm
from passlib import hash
from .database import SessionLocal
from .schemas import UserCreate
from email_validator import validate_email, EmailNotValidError
from fastapi import HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from .models import User
from dotenv import load_dotenv
import os
import jwt
from .models import User as UserORM
from .schemas import User as UserSchema

load_dotenv()
JWT_SECRET = os.environ.get('JWT_SECRET')
oauth2schema = OAuth2PasswordBearer("/api/token")
RABBITMQ_URL = os.getenv("RABBITMQ_URL")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def get_user_by_email(email: str, db: orm.Session):
    val = db.query(User).filter(User.email == email).first()
    return val


async def create_user_in_db(user: UserCreate, db: orm.Session):
    try:
        valid = validate_email(user.email)
        name = user.name
        email = valid.email
    except EmailNotValidError:
        raise HTTPException(status_code=404, detail="Please enter a valid email")
    user_obj = User(email=email, name=name, hashed_password=hash.bcrypt.hash(user.password))
    db.add(user_obj)
    db.commit()
    db.refresh(user_obj)
    return user_obj


async def create_token(user: UserORM):
    user_obj = UserSchema.from_orm(user)
    user_dict = user_obj.dict()
    user_dict.pop("date_created", None)
    token = jwt.encode(user_dict, JWT_SECRET, algorithm="HS256")
    return dict(access_token=token, token_type="bearer")


async def get_current_user(db: orm.Session = Depends(get_db), token: str = Depends(oauth2schema)):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        user = db.query(UserORM).get(payload["id"])
    except:
        raise HTTPException(status_code=401, detail="Invalid Email or Password")
    return UserSchema.from_orm(user)


async def authenticate_user(email: str, password: str, db: orm.Session):
    # Authenticate a user
    user = await get_user_by_email(email=email, db=db)
    if not user:
        return False
    if not user.is_verified:
        return 'is_verified_false'
    if not user.verify_password(password):
        return False
    return user


def generate_otp():
    # Generate a random OTP
    return str(random.randint(100000, 999999))


def connect_to_rabbitmq():
    # Connect to RabbitMQ
    while True:
        try:
            parsed_url = urlparse(RABBITMQ_URL)
            credentials = pika.PlainCredentials(parsed_url.username, parsed_url.password)
            connection = pika.BlockingConnection(
                pika.ConnectionParameters(
                    host=parsed_url.hostname,
                    port=parsed_url.port,
                    credentials=credentials
                )
            )
            return connection
        except pika.exceptions.AMQPConnectionError:
            print("Failed to connect to RabbitMQ. Retrying in 5 seconds...")
            time.sleep(5)


def send_otp(email, otp, channel):
    # Send an OTP email notification using RabbitMQ
    connection = connect_to_rabbitmq()
    channel = connection.channel()
    message = {'email': email,
               'subject': 'Account Verification OTP Notification',
               'other': 'null',
               'body': f'Your OTP for account verification is: {otp} \n Please enter this OTP on the verification page to complete your account setup. \n If you did not request this OTP, please ignore this message.\n Thank you '
               }

    try:
        queue_declare_ok = channel.queue_declare(queue='notification_service', passive=True)
        current_durable = queue_declare_ok.method.queue
        if current_durable:
            if queue_declare_ok.method.queue != current_durable:
                m.queue_delete(queue='notification_service')
                channel.queue_declare(queue='notification_service', durable=True)
        else:
            channel.queue_declare(queue='notification_service', durable=True)
        channel.basic_publish(
            exchange="",
            routing_key='notification_service',
            body=json.dumps(message),
            properties=pika.BasicProperties(
                delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE
            ),
        )
        print("Sent OTP email notification")
    except Exception as err:
        print(f"Failed to publish message: {err}")
    finally:
        channel.close()
        connection.close()