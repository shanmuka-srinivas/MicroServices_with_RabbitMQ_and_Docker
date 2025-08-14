import datetime
from pydantic import BaseModel


class UserRegisteration(BaseModel):
    name: str
    email: str
    password: str


class UserBase(BaseModel):
    name: str
    email: str
    class Config:
        from_attributes = True

class User(UserBase):
    id: int
    date_created: datetime.datetime
    class Config:
        orm_mode = True

class GenerateOtp(BaseModel):
    email: str

class VerifyOtp(BaseModel):
    email: str
    otp: int