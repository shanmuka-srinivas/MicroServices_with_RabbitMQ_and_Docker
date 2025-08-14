from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean
from .database import Base
from sqlalchemy import orm
from datetime import datetime
from passlib import hash

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String, unique=True, index=True)
    is_verified = Column(Boolean , default=False)
    otp = Column(Integer)
    hashed_password = Column(String)
    addresses = orm.relationship("Address", back_populates="user")
    date_created = Column(DateTime, default=datetime.utcnow)

    def verify_password(self, password: str):
        return hash.bcrypt.verify(password, self.hashed_password)

class Address(Base):
    __tablename__ = "addresses"
    id = Column(Integer, primary_key=True, index=True)
    street = Column(String)
    landmark = Column(String)
    city = Column(String)
    country = Column(String)
    pincode = Column(String)
    user_id = Column(Integer, ForeignKey("users.id"))
    user = orm.relationship("User", back_populates="addresses")
    latitude = Column(Float)
    longitude = Column(Float)