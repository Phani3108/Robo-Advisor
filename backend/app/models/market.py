from sqlalchemy import Column, String, Float, DateTime, func, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel
from datetime import datetime

class MarketData(BaseModel):
    __tablename__ = "market_data"
    
    symbol = Column(String(20), nullable=False, index=True)
    price = Column(Float, nullable=False)
    volume = Column(Float, nullable=True)
    open_price = Column(Float, nullable=True)
    high = Column(Float, nullable=True)
    low = Column(Float, nullable=True)
    close_price = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=func.now(), nullable=False)
    interval = Column(String(10), default="1d", nullable=False)  # 1m, 5m, 15m, 1h, 1d, 1w, 1M
    
    def __repr__(self):
        return f"<MarketData {self.symbol} @ {self.price} ({self.timestamp})>"
    
    def to_dict(self):
        return {
            "symbol": self.symbol,
            "price": self.price,
            "volume": self.volume,
            "open": self.open_price,
            "high": self.high,
            "low": self.low,
            "close": self.close_price,
            "timestamp": self.timestamp.isoformat(),
            "interval": self.interval
        }

class Watchlist(BaseModel):
    __tablename__ = "watchlists"
    
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="watchlists")
    items = relationship("WatchlistItem", back_populates="watchlist", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Watchlist {self.name} (User: {self.user_id})>"

class WatchlistItem(BaseModel):
    __tablename__ = "watchlist_items"
    
    watchlist_id = Column(Integer, ForeignKey("watchlists.id"), nullable=False)
    symbol = Column(String(20), nullable=False)
    notes = Column(String(500), nullable=True)
    
    # Relationships
    watchlist = relationship("Watchlist", back_populates="items")
    
    def __repr__(self):
        return f"<WatchlistItem {self.symbol} in Watchlist {self.watchlist_id}>"
