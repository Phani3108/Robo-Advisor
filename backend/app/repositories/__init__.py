"""
Repository layer for database operations.

This module provides repository classes that encapsulate the logic required to access data sources.
It provides a way to separate the data access logic from the business logic.
"""

# Import base repository
from .base import BaseRepository

# Import model-specific repositories
from .user import UserRepository
from .portfolio import PortfolioRepository
from .trading import TradingRepository
from .market_data import MarketDataRepository

__all__ = [
    'BaseRepository',
    'UserRepository',
    'PortfolioRepository',
    'TradingRepository',
    'MarketDataRepository',
]
