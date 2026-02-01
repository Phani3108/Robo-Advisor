from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime
from .base import BaseSchema, ResponseSchema

# User schemas
class UserBase(BaseModel):
    """Base user schema"""
    username: str = Field(..., min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    is_active: bool = True
    is_superuser: bool = False

class UserCreate(UserBase):
    """Schema for creating a user"""
    password: str = Field(..., min_length=8)
    
    @validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one number')
        return v

class UserUpdate(BaseModel):
    """Schema for updating a user"""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None
    
    @validator('password')
    def password_strength(cls, v):
        if v and len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if v and not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if v and not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if v and not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one number')
        return v

class UserInDB(UserBase):
    """User schema for database"""
    id: int
    hashed_password: str
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime] = None
    
    class Config:
        orm_mode = True

class UserResponse(ResponseSchema):
    """User response schema"""
    data: Optional[UserInDB] = None

# Authentication schemas
class Token(BaseModel):
    """Token schema"""
    access_token: str
    token_type: str

class TokenData(BaseModel):
    """Token data schema"""
    username: Optional[str] = None

class LoginRequest(BaseModel):
    """Login request schema"""
    username: str
    password: str
    
    class Config:
        schema_extra = {
            "example": {
                "username": "testuser",
                "password": "testpassword"
            }
        }

class LoginResponse(ResponseSchema):
    """Login response schema"""
    data: Optional[Token] = None

class PasswordResetRequest(BaseModel):
    """Password reset request schema"""
    email: EmailStr

class PasswordResetConfirm(BaseModel):
    """Password reset confirmation schema"""
    token: str
    new_password: str
