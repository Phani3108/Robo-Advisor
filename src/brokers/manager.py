"""
Broker manager for the Robo-Advisor.

This module provides a unified interface to interact with multiple brokers.
"""
from typing import Dict, List, Optional, Any, Type, Union
from datetime import datetime
import logging
from loguru import logger

from .base import BaseBroker

class BrokerManager:
    """
    Manages multiple broker connections and provides a unified interface.
    """
    _broker_registry = {}  # Class-level registry for broker classes
    
    @classmethod
    def register_broker(cls, name: str, broker_class):
        """
        Register a broker class with the manager.
        
        Args:
            name: Name to register the broker under
            broker_class: The broker class to register
            
        Returns:
            The broker class (for use as a decorator)
        """
        if not issubclass(broker_class, BaseBroker):
            raise TypeError(f"{broker_class.__name__} is not a subclass of BaseBroker")
        cls._broker_registry[name] = broker_class
        return broker_class
    
    @classmethod
    def get_broker_class(cls, name: str):
        """
        Get a broker class by name.
        
        Args:
            name: Name of the broker to get
            
        Returns:
            The broker class
            
        Raises:
            ValueError: If broker is not found
        """
        if name not in cls._broker_registry:
            raise ValueError(f"No broker registered with name: {name}")
        return cls._broker_registry[name]
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the broker manager.
        
        Args:
            config: Configuration dictionary for brokers
        """
        self.config = config or {}
        self.brokers: Dict[str, BaseBroker] = {}
        self._default_broker_name = self.config.get('default_broker')
        self._setup_logging()
        
    @property
    def default_broker(self) -> Optional[str]:
        """Get the name of the default broker."""
        return self._default_broker_name
        
    @default_broker.setter
    def default_broker(self, name: str) -> None:
        """
        Set the default broker.
        
        Args:
            name: Name of the broker to set as default
            
        Raises:
            ValueError: If broker with the given name is not found
        """
        if name not in self.brokers:
            raise ValueError(f"Broker '{name}' not found")
        self._default_broker_name = name
    
    def _setup_logging(self) -> None:
        """Set up logging for the broker manager."""
        self.logger = logger.bind(component="BrokerManager")
    
    def add_broker(self, name: str, broker_class: Type[BaseBroker], config: Dict[str, Any] = None) -> bool:
        """
        Add a broker instance to the manager.
        
        Args:
            name: Name to identify the broker
            broker_class: Broker class (must be a subclass of BaseBroker)
            config: Configuration for the broker
            
        Returns:
            bool: True if broker was added successfully, False otherwise
        """
        if not issubclass(broker_class, BaseBroker):
            self.logger.error(f"{broker_class.__name__} is not a subclass of BaseBroker")
            return False
            
        if name in self.brokers:
            self.logger.warning(f"Broker with name '{name}' already exists")
            return False
            
        try:
            broker_config = self.config.get(name, {})
            if config:
                broker_config.update(config)
                
            self.brokers[name] = broker_class(broker_config)
            self.logger.info(f"Added broker: {name} ({broker_class.__name__})")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add broker {name}: {str(e)}")
            return False
    
    def remove_broker(self, name: str) -> bool:
        """
        Remove a broker from the manager.
        
        Args:
            name: Name of the broker to remove
            
        Returns:
            bool: True if broker was removed successfully, False otherwise
        """
        if name not in self.brokers:
            self.logger.warning(f"Broker '{name}' not found")
            return False
            
        try:
            # Disconnect the broker before removing
            self.brokers[name].disconnect()
            del self.brokers[name]
            self.logger.info(f"Removed broker: {name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error removing broker {name}: {str(e)}")
            return False
    
    def connect_all(self) -> bool:
        """
        Connect to all registered brokers.
        
        Returns:
            bool: True if all brokers connected successfully, False otherwise
        """
        all_connected = True
        for name, broker in self.brokers.items():
            try:
                connected = broker.connect()
                status = "connected" if connected else "failed to connect"
                self.logger.info(f"{name}: {status}")
                if not connected:
                    all_connected = False
            except Exception as e:
                self.logger.error(f"Error connecting to {name}: {str(e)}")
                all_connected = False
        return all_connected
    
    def disconnect_all(self) -> Dict[str, bool]:
        """
        Disconnect from all registered brokers.
        
        Returns:
            Dict mapping broker names to disconnection status
        """
        results = {}
        for name, broker in self.brokers.items():
            try:
                results[name] = broker.disconnect()
                status = "disconnected" if results[name] else "failed to disconnect"
                self.logger.info(f"{name}: {status}")
            except Exception as e:
                results[name] = False
                self.logger.error(f"Error disconnecting from {name}: {str(e)}")
        return results
    
    def get_broker(self, name: str) -> Optional[BaseBroker]:
        """
        Get a broker instance by name.
        
        Args:
            name: Name of the broker
            
        Returns:
            Broker instance or None if not found
        """
        return self.brokers.get(name)
    
    def list_brokers(self) -> List[str]:
        """
        Get a list of all registered broker names.
        
        Returns:
            List of broker names
        """
        return list(self.brokers.keys())
    
    def get_account_info(self, broker_name: str) -> Dict[str, Any]:
        """
        Get account information from a specific broker.
        
        Args:
            broker_name: Name of the broker
            
        Returns:
            Account information dictionary
            
        Raises:
            KeyError: If broker is not found
        """
        if broker_name not in self.brokers:
            raise KeyError(f"Broker '{broker_name}' not found")
            
        return self.brokers[broker_name].get_account_info()
    
    def get_positions(self, broker_name: str) -> List[Dict[str, Any]]:
        """
        Get positions from a specific broker.
        
        Args:
            broker_name: Name of the broker
            
        Returns:
            List of position dictionaries
            
        Raises:
            KeyError: If broker is not found
        """
        if broker_name not in self.brokers:
            raise KeyError(f"Broker '{broker_name}' not found")
            
        return self.brokers[broker_name].get_positions()
        
    def get_account_balance(self, broker_name: str) -> Dict[str, float]:
        """
        Get account balance from a specific broker.
        
        Args:
            broker_name: Name of the broker
            
        Returns:
            Dictionary containing account balance information
            
        Raises:
            KeyError: If broker is not found
        """
        if broker_name not in self.brokers:
            raise KeyError(f"Broker '{broker_name}' not found")
            
        return self.brokers[broker_name].get_account_balance()
    
    def get_historical_data(
        self,
        broker_name: str,
        symbol: str,
        interval: str = '1d',
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Get historical market data from a specific broker.
        
        Args:
            broker_name: Name of the broker
            symbol: Trading pair/symbol
            interval: Data interval
            start_date: Start date for historical data
            end_date: End date for historical data
            **kwargs: Additional parameters for the broker
            
        Returns:
            Historical market data
            
        Raises:
            KeyError: If broker is not found
        """
        if broker_name not in self.brokers:
            raise KeyError(f"Broker '{broker_name}' not found")
            
        return self.brokers[broker_name].get_historical_data(
            symbol=symbol,
            interval=interval,
            start_date=start_date,
            end_date=end_date,
            **kwargs
        )
    
    def place_order(
        self,
        order_or_broker_name: Union['Order', str],
        broker_name: Optional[str] = None,
        symbol: Optional[str] = None,
        side: Optional[str] = None,
        order_type: Optional[str] = None,
        quantity: Optional[float] = None,
        price: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Place an order through a broker.
        
        Can be called in two ways:
        1. With an Order object and optional broker_name:
           place_order(order, broker_name='broker')
        2. With individual parameters:
           place_order(broker_name, symbol, side, order_type, quantity, price, **kwargs)
        
        Args:
            order_or_broker_name: Either an Order object or the broker name as string
            broker_name: Name of the broker (if first arg is an Order)
            symbol: Trading pair/symbol (if first arg is not an Order)
            side: 'buy' or 'sell' (if first arg is not an Order)
            order_type: Type of order (if first arg is not an Order)
            quantity: Quantity to trade (if first arg is not an Order)
            price: Price for limit/stop orders (if first arg is not an Order)
            **kwargs: Additional parameters for the broker
            
        Returns:
            Order details
            
        Raises:
            KeyError: If broker is not found
            ValueError: If parameters are invalid
        """
        from src.brokers import Order  # Avoid circular import
        
        # Handle case where first argument is an Order object
        if isinstance(order_or_broker_name, Order):
            order = order_or_broker_name
            if broker_name is None:
                if not self.default_broker:
                    raise ValueError("No default broker set and no broker_name provided")
                broker_name = self.default_broker
        # Handle case where first argument is the broker name (legacy style)
        else:
            if broker_name is not None:
                raise ValueError("broker_name must be None when using individual parameters")
            broker_name = order_or_broker_name
            if None in (symbol, side, order_type, quantity):
                raise ValueError("symbol, side, order_type, and quantity are required")
            order = Order(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                **{k: v for k, v in kwargs.items() if k not in ['broker_name']}
            )
        
        if broker_name not in self.brokers:
            raise KeyError(f"Broker '{broker_name}' not found")
            
        return self.brokers[broker_name].place_order(order)
    
    def cancel_order(self, order_id: str, broker_name: Optional[str] = None, **kwargs) -> bool:
        """
        Cancel an order through a broker.
        
        Args:
            order_id: ID of the order to cancel
            broker_name: Optional name of the broker (uses default if not provided)
            **kwargs: Additional parameters for the broker
            
        Returns:
            bool: True if cancellation was successful, False otherwise
            
        Raises:
            ValueError: If no default broker is set and none is provided
            KeyError: If specified broker is not found
        """
        if broker_name is None:
            if not self.default_broker:
                raise ValueError("No default broker set and no broker_name provided")
            broker_name = self.default_broker
            
        if broker_name not in self.brokers:
            raise KeyError(f"Broker '{broker_name}' not found")
            
        return self.brokers[broker_name].cancel_order(order_id, **kwargs)
    
    def get_order_status(self, order_id: str, broker_name: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """
        Get the status of an order.
        
        Args:
            order_id: Order ID to check status for
            broker_name: Optional name of the broker (uses default if not provided)
            **kwargs: Additional parameters for the broker
            
        Returns:
            Order status information
            
        Raises:
            ValueError: If no default broker is set and none is provided
            KeyError: If specified broker is not found
        """
        if broker_name is None:
            if not self.default_broker:
                raise ValueError("No default broker set")
            broker_name = self.default_broker
            
        if broker_name not in self.brokers:
            raise KeyError(f"Broker '{broker_name}' not found")
            
        return self.brokers[broker_name].get_order_status(order_id, **kwargs)
    
    def get_open_orders(self, broker_name: str, symbol: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        """
        Get open orders from a specific broker.
        
        Args:
            broker_name: Name of the broker
            symbol: Optional symbol to filter orders
            **kwargs: Additional parameters for the broker
            
        Returns:
            List of open orders
            
        Raises:
            KeyError: If broker is not found
        """
        if broker_name not in self.brokers:
            raise KeyError(f"Broker '{broker_name}' not found")
            
        return self.brokers[broker_name].get_open_orders(symbol=symbol, **kwargs)
    
    def get_trades_history(
        self,
        broker_name: str,
        symbol: Optional[str] = None,
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        Get trade history from a specific broker.
        
        Args:
            broker_name: Name of the broker
            symbol: Optional symbol to filter trades
            start_date: Start date for filtering
            end_date: End date for filtering
            **kwargs: Additional parameters for the broker
            
        Returns:
            List of historical trades
            
        Raises:
            KeyError: If broker is not found
        """
        if broker_name not in self.brokers:
            raise KeyError(f"Broker '{broker_name}' not found")
            
        return self.brokers[broker_name].get_trades_history(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            **kwargs
        )
    
    def __enter__(self):
        """Context manager entry."""
        self.connect_all()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect_all()
