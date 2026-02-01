from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum

from .base import BaseSchema, ResponseSchema

# Enums
class TimeInterval(str, Enum):
    ONE_MIN = "1m"
    FIVE_MIN = "5m"
    FIFTEEN_MIN = "15m"
    THIRTY_MIN = "30m"
    ONE_HOUR = "1h"
    FOUR_HOURS = "4h"
    ONE_DAY = "1d"
    ONE_WEEK = "1w"
    ONE_MONTH = "1M"

class AssetType(str, Enum):
    STOCK = "stock"
    CRYPTO = "crypto"
    FOREX = "forex"
    INDEX = "index"
    ETF = "etf"

# Market Data schemas
class Quote(BaseModel):
    """Current market quote for a symbol"""
    symbol: str
    price: float
    change: float
    change_percent: float
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None  # Previous close
    volume: Optional[float] = None
    timestamp: datetime
    asset_type: Optional[AssetType] = None

class HistoricalDataPoint(BaseModel):
    """Single point of historical market data"""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: Optional[float] = None

class MarketDataRequest(BaseModel):
    """Request for market data"""
    symbol: str
    interval: TimeInterval = TimeInterval.ONE_DAY
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    limit: Optional[int] = Field(100, gt=0, le=1000)

class SearchResult(BaseModel):
    """Search result for symbols"""
    symbol: str
    name: str
    type: Optional[str] = None
    region: Optional[str] = None
    currency: Optional[str] = None
    match_score: Optional[float] = None

class MarketOverview(BaseModel):
    """Market overview data"""
    market_status: str  # open, closed, extended_hours, etc.
    market_time: datetime
    gainers: List[Quote] = []
    losers: List[Quote] = []
    active: List[Quote] = []
    indices: List[Quote] = []

# Response schemas
class QuoteResponse(ResponseSchema):
    data: Optional[Quote] = None

class HistoricalDataResponse(ResponseSchema):
    data: List[HistoricalDataPoint] = []

class SearchResponse(ResponseSchema):
    data: List[SearchResult] = []

class MarketOverviewResponse(ResponseSchema):
    data: Optional[MarketOverview] = None

# Watchlist schemas
class WatchlistBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None

class WatchlistCreate(WatchlistBase):
    pass

class WatchlistUpdate(WatchlistBase):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None

class WatchlistInDB(WatchlistBase, BaseSchema):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

class WatchlistItemBase(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=20)
    notes: Optional[str] = None

class WatchlistItemCreate(WatchlistItemBase):
    pass

class WatchlistItemUpdate(WatchlistItemBase):
    symbol: Optional[str] = Field(None, min_length=1, max_length=20)
    notes: Optional[str] = None

class WatchlistItemInDB(WatchlistItemBase, BaseSchema):
    id: int
    watchlist_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

class WatchlistWithItems(WatchlistInDB):
    items: List[WatchlistItemInDB] = []

class WatchlistResponse(ResponseSchema):
    data: Optional[WatchlistWithItems] = None

class WatchlistListResponse(ResponseSchema):
    data: List[WatchlistInDB] = []

class WatchlistItemResponse(ResponseSchema):
    data: Optional[WatchlistItemInDB] = None

class WatchlistItemListResponse(ResponseSchema):
    data: List[WatchlistItemInDB] = []
