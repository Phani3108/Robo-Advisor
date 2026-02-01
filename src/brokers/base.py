"""
Base broker interface for the Robo-Advisor.

This module defines the abstract base class for all broker implementations.
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Union
import pandas as pd
from datetime import datetime, timezone
from loguru import logger

class BaseBroker(ABC):
    """
    Abstract base class for all broker implementations.
    
    This class defines the interface that all broker implementations must follow.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the broker with configuration.
        
        Args:
            config: Configuration dictionary for the broker
        """
        self.config = config or {}
        self.connected = False
        self._setup_logging()
    
    def _setup_logging(self) -> None:
        """Set up logging for the broker."""
        self.logger = logger.bind(broker=self.__class__.__name__)
    
    @abstractmethod
    def connect(self) -> bool:
        """
        Connect to the broker's API.
        
        Returns:
            bool: True if connection was successful, False otherwise
        """
        pass
    
    @abstractmethod
    def disconnect(self) -> bool:
        """
        Disconnect from the broker's API.
        
        Returns:
            bool: True if disconnection was successful, False otherwise
        """
        pass
    
    @abstractmethod
    def get_account_info(self) -> Dict[str, Any]:
        """
        Get account information.
        
        Returns:
            Dict containing account information
        """
        pass
    
    @abstractmethod
    def get_positions(self) -> List[Dict[str, Any]]:
        """
        Get current positions.
        
        Returns:
            List of position dictionaries
        """
        pass
    
    @abstractmethod
    def get_historical_data(
        self, 
        symbol: str, 
        interval: str = '1d', 
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        **kwargs
    ) -> pd.DataFrame:
        """
        Get historical market data.
        
        Args:
            symbol: Trading pair/symbol (e.g., 'AAPL', 'BTC-USD')
            interval: Data interval (e.g., '1m', '5m', '1h', '1d')
            start_date: Start date for historical data
            end_date: End date for historical data
            **kwargs: Additional parameters specific to the broker
            
        Returns:
            DataFrame with historical data
        """
        pass
    
    @abstractmethod
    def place_order(
        self, 
        symbol: str, 
        side: str, 
        order_type: str, 
        quantity: float, 
        price: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Place a new order.
        
        Args:
            symbol: Trading pair/symbol
            side: 'buy' or 'sell'
            order_type: Type of order (e.g., 'market', 'limit', 'stop')
            quantity: Quantity to trade
            price: Price for limit/stop orders
            **kwargs: Additional parameters specific to the broker
            
        Returns:
            Order details
        """
        pass
    
    @abstractmethod
    def cancel_order(self, order_id: str, **kwargs) -> bool:
        """
        Cancel an existing order.
        
        Args:
            order_id: ID of the order to cancel
            **kwargs: Additional parameters specific to the broker
            
        Returns:
            bool: True if cancellation was successful, False otherwise
        """
        pass
    
    @abstractmethod
    def get_order_status(self, order_id: str, **kwargs) -> Dict[str, Any]:
        """
        Get the status of an order.
        
        Args:
            order_id: ID of the order
            **kwargs: Additional parameters specific to the broker
            
        Returns:
            Order status information
        """
        pass
    
    @abstractmethod
    def get_open_orders(self, symbol: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        """
        Get all open orders.
        
        Args:
            symbol: Optional symbol to filter orders
            **kwargs: Additional parameters specific to the broker
            
        Returns:
            List of open orders
        """
        pass
    
    @abstractmethod
    def get_trades_history(
        self, 
        symbol: Optional[str] = None,
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        Get trade history.
        
        Args:
            symbol: Optional symbol to filter trades
            start_date: Start date for filtering
            end_date: End date for filtering
            **kwargs: Additional parameters specific to the broker
            
        Returns:
            List of historical trades
        """
        pass
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()


class BrokerError(Exception):
    """Base exception for broker-related errors."""
    pass


class ConnectionError(BrokerError):
    """Exception raised for connection-related errors."""
    pass


class OrderError(BrokerError):
    """Exception raised for order-related errors."""
    pass


class AuthenticationError(BrokerError):
    """Exception raised for authentication errors."""
    pass


class RateLimitError(BrokerError):
    """Exception raised for rate limiting errors."""
    pass
