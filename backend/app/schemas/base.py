from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime

class BaseSchema(BaseModel):
    """Base schema with common fields"""
    id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

class ResponseSchema(BaseModel):
    """Base response schema"""
    success: bool = True
    message: Optional[str] = None
    data: Optional[Any] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }

class ErrorResponse(BaseModel):
    """Error response schema"""
    detail: str
    
    class Config:
        schema_extra = {
            "example": {"detail": "Error message"}
        }
