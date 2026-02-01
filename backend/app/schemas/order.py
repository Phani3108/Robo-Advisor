from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

from .base import BaseSchema, ResponseSchema

# Enums
class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"

class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"

class OrderStatus(str, Enum):
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    PARTIALLY_FILLED = "partially_filled"
    EXPIRED = "expired"

# Order schemas
class OrderBase(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=20)
    quantity: float = Field(..., gt=0)
    order_type: OrderType
    side: OrderSide
    limit_price: Optional[float] = Field(None, gt=0)
    stop_price: Optional[float] = Field(None, gt=0)
    
    @validator('limit_price', 'stop_price')
    def validate_prices(cls, v, values, **kwargs):
        if 'order_type' in values:
            if values['order_type'] == OrderType.LIMIT and v is None:
                raise ValueError("limit_price is required for limit orders")
            if values['order_type'] == OrderType.STOP and v is None:
                raise ValueError("stop_price is required for stop orders")
            if values['order_type'] == OrderType.STOP_LIMIT and 'limit_price' in values and values['limit_price'] is None:
                raise ValueError("limit_price is required for stop-limit orders")
        return v

class OrderCreate(OrderBase):
    portfolio_id: int

class OrderUpdate(BaseModel):
    status: Optional[OrderStatus] = None
    filled_quantity: Optional[float] = Field(None, ge=0)
    filled_price: Optional[float] = Field(None, gt=0)
    cancelled_reason: Optional[str] = None

class OrderInDB(OrderBase, BaseSchema):
    id: int
    portfolio_id: int
    status: OrderStatus
    filled_quantity: float = 0.0
    filled_price: Optional[float] = None
    filled_at: Optional[datetime] = None
    cancelled_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        orm_mode = True

class OrderResponse(ResponseSchema):
    data: Optional[OrderInDB] = None

class OrderListResponse(ResponseSchema):
    data: List[OrderInDB] = []

# Trade schemas
class Trade(BaseModel):
    id: int
    order_id: int
    symbol: str
    quantity: float
    price: float
    side: OrderSide
    fee: float
    timestamp: datetime
    
    class Config:
        orm_mode = True

class TradeResponse(ResponseSchema):
    data: Optional[Trade] = None

class TradeListResponse(ResponseSchema):
    data: List[Trade] = []

# Order execution schemas
class OrderExecution(BaseModel):
    order_id: int
    filled_quantity: float
    filled_price: float
    timestamp: datetime

class OrderExecutionResponse(ResponseSchema):
    data: Optional[OrderExecution] = None

# Order book schemas
class OrderBookLevel(BaseModel):
    price: float
    quantity: float
    orders: int

class OrderBook(BaseModel):
    symbol: str
    timestamp: datetime
    bids: List[OrderBookLevel]
    asks: List[OrderBookLevel]

class OrderBookResponse(ResponseSchema):
    data: Optional[OrderBook] = None

# Trading pair schemas
class TradingPair(BaseModel):
    symbol: str
    base_asset: str
    quote_asset: str
    min_price: float
    max_price: float
    tick_size: float
    min_quantity: float
    max_quantity: float
    step_size: float
    status: str  # trading, break, etc.


class TradingPairResponse(ResponseSchema):
    data: Optional[TradingPair] = None

class TradingPairListResponse(ResponseSchema):
    data: List[TradingPair] = []
