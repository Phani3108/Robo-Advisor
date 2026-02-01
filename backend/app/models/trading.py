"""Trading models for the Robo Advisor application."""
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from sqlalchemy import (
    Column, String, Numeric, Integer, DateTime, 
    ForeignKey, Boolean, Enum as SQLEnum, JSON, CheckConstraint,
    UniqueConstraint, Index, Text
)
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid

from .base import Base

# Enums
class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"

class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"
    TRAILING_STOP = "trailing_stop"

class OrderStatus(str, Enum):
    NEW = "new"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELED = "canceled"
    REJECTED = "rejected"
    EXPIRED = "expired"

class TimeInForce(str, Enum):
    GTC = "GTC"  # Good Till Cancelled
    IOC = "IOC"   # Immediate or Cancel
    FOK = "FOK"   # Fill or Kill
    DAY = "DAY"   # Day order

class PositionSide(str, Enum):
    LONG = "long"
    SHORT = "short"

# Models
class Order(Base):
    """Trading order model."""
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_order_id = Column(String(100), unique=True, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    portfolio_id = Column(UUID(as_uuid=True), ForeignKey("portfolios.id"), nullable=False)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False)
    
    # Order details
    type = Column(SQLEnum(OrderType), nullable=False)
    side = Column(SQLEnum(OrderSide), nullable=False)
    status = Column(SQLEnum(OrderStatus), default=OrderStatus.NEW, nullable=False)
    quantity = Column(Numeric(20, 8), nullable=False)
    filled_quantity = Column(Numeric(20, 8), default=0, nullable=False)
    remaining_quantity = Column(Numeric(20, 8), nullable=False)
    price = Column(Numeric(20, 8), nullable=True)  # Null for market orders
    stop_price = Column(Numeric(20, 8), nullable=True)  # For stop/stop_limit orders
    time_in_force = Column(SQLEnum(TimeInForce), default=TimeInForce.GTC, nullable=False)
    
    # Execution details
    average_fill_price = Column(Numeric(20, 8), nullable=True)
    commission = Column(Numeric(20, 8), default=0, nullable=False)
    commission_asset = Column(String(10), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default="now()")
    updated_at = Column(DateTime(timezone=True), onupdate="now()")
    closed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Additional metadata
    metadata_ = Column('metadata', JSONB, default=dict)
    
    # Relationships
    user = relationship("User", back_populates="orders")
    portfolio = relationship("Portfolio", back_populates="orders")
    asset = relationship("Asset")
    trades = relationship("Trade", back_populates="order", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_orders_user_id', 'user_id'),
        Index('ix_orders_portfolio_id', 'portfolio_id'),
        Index('ix_orders_asset_id', 'asset_id'),
        Index('ix_orders_status', 'status'),
        Index('ix_orders_created_at', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Order {self.client_order_id} {self.side} {self.quantity} {self.asset_id} @ {self.price or 'market'}>"

class Trade(Base):
    """Trade execution model."""
    __tablename__ = "trades"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    trade_id = Column(String(100), unique=True, index=True, nullable=False)
    
    # Trade details
    symbol = Column(String(50), nullable=False)
    side = Column(SQLEnum(OrderSide), nullable=False)
    price = Column(Numeric(20, 8), nullable=False)
    quantity = Column(Numeric(20, 8), nullable=False)
    commission = Column(Numeric(20, 8), default=0, nullable=False)
    commission_asset = Column(String(10), nullable=True)
    
    # Timestamps
    executed_at = Column(DateTime(timezone=True), server_default="now()")
    
    # Relationships
    order = relationship("Order", back_populates="trades")
    
    __table_args__ = (
        Index('ix_trades_order_id', 'order_id'),
        Index('ix_trades_symbol', 'symbol'),
        Index('ix_trades_executed_at', 'executed_at'),
    )
    
    def __repr__(self):
        return f"<Trade {self.trade_id} {self.side} {self.quantity} {self.symbol} @ {self.price}>"

class Position(Base):
    """Current position in an asset."""
    __tablename__ = "positions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    portfolio_id = Column(UUID(as_uuid=True), ForeignKey("portfolios.id"), nullable=False)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False)
    
    # Position details
    symbol = Column(String(50), nullable=False)
    side = Column(SQLEnum(PositionSide), default=PositionSide.LONG, nullable=False)
    quantity = Column(Numeric(20, 8), default=0, nullable=False)
    average_entry_price = Column(Numeric(20, 8), nullable=False)
    current_price = Column(Numeric(20, 8), nullable=True)
    unrealized_pnl = Column(Numeric(20, 8), default=0, nullable=False)
    realized_pnl = Column(Numeric(20, 8), default=0, nullable=False)
    
    # Timestamps
    opened_at = Column(DateTime(timezone=True), server_default="now()")
    updated_at = Column(DateTime(timezone=True), onupdate="now()")
    
    # Relationships
    portfolio = relationship("Portfolio", back_populates="positions")
    asset = relationship("Asset")
    
    __table_args__ = (
        UniqueConstraint('portfolio_id', 'asset_id', 'side', name='_portfolio_asset_side_uc'),
        Index('ix_positions_portfolio_id', 'portfolio_id'),
        Index('ix_positions_asset_id', 'asset_id'),
        Index('ix_positions_symbol', 'symbol'),
    )
    
    def __repr__(self):
        return f"<Position {self.symbol} {self.side} {self.quantity} @ {self.average_entry_price}>"

class MarketData(Base):
    """Historical market data."""
    __tablename__ = "market_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False)
    
    # OHLCV data
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    open = Column(Numeric(20, 8), nullable=False)
    high = Column(Numeric(20, 8), nullable=False)
    low = Column(Numeric(20, 8), nullable=False)
    close = Column(Numeric(20, 8), nullable=False)
    volume = Column(Numeric(30, 8), nullable=True)
    
    # Additional metrics
    vwap = Column(Numeric(20, 8), nullable=True)  # Volume Weighted Average Price
    trade_count = Column(Integer, nullable=True)  # Number of trades in the interval
    
    # Relationships
    asset = relationship("Asset", back_populates="market_data")
    
    __table_args__ = (
        UniqueConstraint('asset_id', 'timestamp', name='_asset_timestamp_uc'),
        Index('ix_market_data_timestamp', 'timestamp'),
        Index('ix_market_data_asset_id_timestamp', 'asset_id', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<MarketData {self.asset_id} @ {self.timestamp}>"

class MarketDataAggregate(Base):
    """Aggregated market data for faster queries."""
    __tablename__ = "market_data_aggregates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False)
    
    # Time frame
    timeframe = Column(String(10), nullable=False)  # e.g., '1m', '5m', '1h', '1d'
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    
    # OHLCV data
    open = Column(Numeric(20, 8), nullable=False)
    high = Column(Numeric(20, 8), nullable=False)
    low = Column(Numeric(20, 8), nullable=False)
    close = Column(Numeric(20, 8), nullable=False)
    volume = Column(Numeric(30, 8), nullable=True)
    
    # Additional metrics
    vwap = Column(Numeric(20, 8), nullable=True)
    trade_count = Column(Integer, nullable=True)
    
    # Relationships
    asset = relationship("Asset")
    
    __table_args__ = (
        UniqueConstraint('asset_id', 'timeframe', 'timestamp', name='_asset_timeframe_timestamp_uc'),
        Index('ix_market_data_agg_asset_timeframe', 'asset_id', 'timeframe'),
        Index('ix_market_data_agg_timestamp', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<MarketDataAggregate {self.asset_id} {self.timeframe} @ {self.timestamp}>"
