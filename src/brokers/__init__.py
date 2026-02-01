"""
Broker Integration Module

This module provides interfaces and implementations for various brokerage integrations.
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Union, Any, Type, TypeVar
from datetime import datetime
from dataclasses import dataclass
from enum import Enum
import logging
from loguru import logger

# Import base classes
from .base import BaseBroker, BrokerError, ConnectionError, OrderError, AuthenticationError, RateLimitError

# Import broker manager
from .manager import BrokerManager

class OrderType(Enum):
    """Supported order types."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"

class OrderSide(Enum):
    """Order side (buy/sell)."""
    BUY = "BUY"
    SELL = "SELL"

class OrderStatus(Enum):
    """Order status."""
    OPEN = "OPEN"
    FILLED = "FILLED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"

@dataclass
class Order:
    """Order representation."""
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    order_id: Optional[str] = None
    status: OrderStatus = OrderStatus.OPEN
    filled_quantity: float = 0.0
    remaining_quantity: float = 0.0
    avg_fill_price: Optional[float] = None
    created_at: datetime = datetime.utcnow()
    updated_at: datetime = datetime.utcnow()
    client_order_id: Optional[str] = None
    time_in_force: str = "GTC"  # Good Till Cancelled

class Broker(ABC):
    """Abstract base class for all broker integrations."""
    
    @abstractmethod
    def connect(self) -> bool:
        """Connect to the broker's API."""
        pass
    
    @abstractmethod
    def disconnect(self) -> None:
        """Disconnect from the broker's API."""
        pass
    
    @abstractmethod
    def place_order(self, order: Order) -> Order:
        """Place a new order."""
        pass
    
    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        """Cancel an existing order."""
        pass
    
    @abstractmethod
    def get_order_status(self, order_id: str) -> Order:
        """Get the status of an order."""
        pass
    
    @abstractmethod
    def get_positions(self) -> Dict[str, float]:
        """Get current positions."""
        pass
    
    @abstractmethod
    def get_account_balance(self) -> Dict[str, float]:
        """Get account balance and cash available."""
        pass
    
    @abstractmethod
    def get_historical_data(
        self, 
        symbol: str, 
        interval: str, 
        start: datetime, 
        end: datetime
    ) -> 'pd.DataFrame':
        """Get historical market data."""
        pass

# Initialize __all__ before importing brokers
__all__ = [
    # Base classes
    'BaseBroker',
    'BrokerManager',
    'BrokerError',
    'ConnectionError',
    'OrderError',
    'AuthenticationError',
    'RateLimitError',
    
    # Data models
    'OrderType',
    'OrderSide',
    'OrderStatus',
    'Order',
    'Broker'
]

def register_broker_safe(broker_name, broker_class):
    """Safely register a broker class, skipping if it's not a valid broker."""
    try:
        if not issubclass(broker_class, BaseBroker):
            logger.warning(f"Skipping {broker_class.__name__} as it's not a subclass of BaseBroker")
            return
        BrokerManager.register_broker(broker_name, broker_class)
        __all__.append(broker_class.__name__)
    except Exception as e:
        logger.warning(f"Failed to register {broker_name} broker: {e}")

# Import and register broker implementations
# These imports are at the bottom to avoid circular imports
try:
    from .ccxt_broker import CCXTBroker
    register_broker_safe('ccxt', CCXTBroker)
except ImportError as e:
    logger.warning(f"Failed to import CCXTBroker: {e}")

try:
    from .zerodha import ZerodhaBroker
    register_broker_safe('zerodha', ZerodhaBroker)
except ImportError as e:
    logger.warning(f"Failed to import ZerodhaBroker: {e}")

try:
    from .interactive_brokers import InteractiveBrokers
    register_broker_safe('interactive_brokers', InteractiveBrokers)
except ImportError as e:
    logger.warning(f"Failed to import InteractiveBrokers: {e}")

try:
    from .pocketbits import PocketbitsBroker
    register_broker_safe('pocketbits', PocketbitsBroker)
except ImportError as e:
    logger.warning(f"Failed to import PocketbitsBroker: {e}")
