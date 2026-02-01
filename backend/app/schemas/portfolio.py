from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

from .base import BaseSchema, ResponseSchema

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

# Portfolio schemas
class PortfolioBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    initial_balance: float = Field(..., gt=0)
    risk_level: RiskLevel = RiskLevel.MEDIUM

class PortfolioCreate(PortfolioBase):
    pass

class PortfolioUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    risk_level: Optional[RiskLevel] = None

class PortfolioInDB(PortfolioBase, BaseSchema):
    id: int
    user_id: int
    current_balance: float
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

class PortfolioResponse(ResponseSchema):
    data: Optional[PortfolioInDB] = None

class PortfolioListResponse(ResponseSchema):
    data: List[PortfolioInDB] = []

# Holding schemas
class HoldingBase(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=20)
    quantity: float = Field(..., gt=0)
    average_cost: float = Field(..., gt=0)

class HoldingCreate(HoldingBase):
    pass

class HoldingUpdate(BaseModel):
    quantity: Optional[float] = Field(None, gt=0)
    average_cost: Optional[float] = Field(None, gt=0)

class HoldingInDB(HoldingBase, BaseSchema):
    id: int
    portfolio_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

class HoldingResponse(ResponseSchema):
    data: Optional[HoldingInDB] = None

class HoldingListResponse(ResponseSchema):
    data: List[HoldingInDB] = []

# Portfolio performance
class PortfolioPerformance(BaseModel):
    portfolio_value: float
    total_return: float
    total_return_percent: float
    daily_return: float
    daily_return_percent: float
    start_date: datetime
    end_date: datetime
    benchmark_return: Optional[float] = None
    benchmark_return_percent: Optional[float] = None

class PortfolioPerformanceResponse(ResponseSchema):
    data: Optional[PortfolioPerformance] = None

# Portfolio allocation
class AssetAllocation(BaseModel):
    symbol: str
    allocation: float  # percentage
    value: float

class PortfolioAllocationResponse(ResponseSchema):
    data: List[AssetAllocation] = []
