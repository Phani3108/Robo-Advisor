"""
Database models for the Robo Advisor application.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import (
    Column, String, Integer, Boolean, DateTime, 
    ForeignKey, Enum as SQLEnum, JSON, Numeric, Text,
    CheckConstraint, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import enum

from .base import Base

# Enums
class UserRole(str, enum.Enum):
    USER = "user"
    ADMIN = "admin"
    TRADER = "trader"

class AssetType(str, enum.Enum):
    CRYPTO = "crypto"
    STOCK = "stock"
    FOREX = "forex"
    COMMODITY = "commodity"
    INDEX = "index"
    ETF = "etf"

# Models
class User(Base):
    """User account model."""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    role = Column(SQLEnum(UserRole), default=UserRole.USER, nullable=False)
    preferences = Column(JSONB, default=dict)
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default="now()")
    updated_at = Column(DateTime(timezone=True), onupdate="now()")
    
    # Relationships
    portfolios = relationship("Portfolio", back_populates="user", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="user", cascade="all, delete-orphan")
    trades = relationship("Trade", back_populates="user")
    strategies = relationship("TradingStrategy", back_populates="user")
    
    __table_args__ = (
        Index('ix_users_email', 'email', unique=True),
        Index('ix_users_username', 'username', unique=True),
    )
    
    def __repr__(self):
        return f"<User {self.username}>"

class Portfolio(Base):
    """User portfolio model."""
    __tablename__ = "portfolios"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    initial_balance = Column(Numeric(20, 8), nullable=False, default=0)
    current_balance = Column(Numeric(20, 8), nullable=False, default=0)
    is_default = Column(Boolean, default=False)
    risk_level = Column(Integer, default=3)  # 1-5 scale
    created_at = Column(DateTime(timezone=True), server_default="now()")
    updated_at = Column(DateTime(timezone=True), onupdate="now()")
    
    # Relationships
    user = relationship("User", back_populates="portfolios")
    orders = relationship("Order", back_populates="portfolio", cascade="all, delete-orphan")
    positions = relationship("Position", back_populates="portfolio", cascade="all, delete-orphan")
    
    __table_args__ = (
        UniqueConstraint('user_id', 'name', name='_user_portfolio_name_uc'),
        Index('ix_portfolios_user_id', 'user_id'),
    )
    
    def __repr__(self):
        return f"<Portfolio {self.name} (User: {self.user_id})>"

class Asset(Base):
    """Tradable asset model."""
    __tablename__ = "assets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    symbol = Column(String(50), nullable=False, index=True)
    name = Column(String(100))
    type = Column(SQLEnum(AssetType), nullable=False)
    exchange = Column(String(50))
    currency = Column(String(10), default="USD")
    is_active = Column(Boolean, default=True)
    metadata_ = Column('metadata', JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default="now()")
    updated_at = Column(DateTime(timezone=True), onupdate="now()")
    
    # Relationships
    market_data = relationship("MarketData", back_populates="asset", cascade="all, delete-orphan")
    market_data_aggregates = relationship("MarketDataAggregate", back_populates="asset", cascade="all, delete-orphan")
    
    __table_args__ = (
        UniqueConstraint('symbol', 'exchange', name='_symbol_exchange_uc'),
        Index('ix_assets_symbol', 'symbol'),
        Index('ix_assets_type', 'type'),
        Index('ix_assets_exchange', 'exchange'),
    )
    
    def __repr__(self):
        return f"<Asset {self.symbol} ({self.exchange or 'N/A'})>"

# Import trading models after to avoid circular imports
from .trading import Order, Trade, Position, MarketData, MarketDataAggregate
