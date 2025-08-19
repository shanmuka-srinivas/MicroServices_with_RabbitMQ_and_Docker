import json
import os
from dotenv import load_dotenv
import jwt
import fastapi as _fastapi
from fastapi.security import OAuth2PasswordBearer
# from jwt.exceptions import InvalidTokenError
from fastapi import HTTPException


load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

JWT_SECRET = os.environ.get("JWT_SECRET")
AUTH_BASE_URL = os.environ.get("AUTH_BASE_URL")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{AUTH_BASE_URL}/api/token")

class StudentService:
    def process_request(self, message):
        message_body = json.loads(message)
        user_id = message_body['user_id']
        user_name = message_body['user_name']
        user_email = message_body['user_email']
        # Simulate business logic (e.g., fetch student profile)
        response = {
            "user_id": user_id,
            "user_name": user_name,
            "user_email": user_email,
            "student_info": {
                "roll_number": "S12345",
                "department": "Computer Science",
                "gpa": 3.89
            }
        }
        return response


async def jwt_validation(token: str = _fastapi.Depends(oauth2_scheme)):
    from jwt import InvalidTokenError
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return payload
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid JWT token")