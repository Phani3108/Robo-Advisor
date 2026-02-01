from sqlalchemy import Column, String, Float, Integer, ForeignKey, Enum, DateTime, func
from sqlalchemy.orm import relationship
from .base import BaseModel
import enum

class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class Portfolio(BaseModel):
    __tablename__ = "portfolios"
    
    name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    initial_balance = Column(Float, default=0.0, nullable=False)
    current_balance = Column(Float, default=0.0, nullable=False)
    risk_level = Column(Enum(RiskLevel), default=RiskLevel.MEDIUM, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    owner = relationship("User", back_populates="portfolios")
    holdings = relationship("Holding", back_populates="portfolio", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="portfolio", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Portfolio {self.name} (User: {self.user_id})>"

class Holding(BaseModel):
    __tablename__ = "holdings"
    
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"), nullable=False)
    symbol = Column(String(20), nullable=False)
    quantity = Column(Float, default=0.0, nullable=False)
    average_cost = Column(Float, nullable=False)
    
    # Relationships
    portfolio = relationship("Portfolio", back_populates="holdings")
    
    __table_args__ = (
        {'sqlite_autoincrement': True},
    )
    
    def __repr__(self):
        return f"<Holding {self.symbol} x{self.quantity}>"
