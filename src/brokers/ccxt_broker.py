"""
CCXT Broker Integration

This module provides integration with the CCXT library for trading on multiple exchanges.
CCXT supports 100+ cryptocurrency exchanges and traditional markets.
"""
import ccxt
from typing import Dict, List, Optional, Any, Union
import pandas as pd
from datetime import datetime, timezone
import time
import logging
from loguru import logger

from .base import BaseBroker, BrokerError, ConnectionError, OrderError, AuthenticationError, RateLimitError

class CCXTBroker(BaseBroker):
    """
    Broker implementation using CCXT (CryptoCurrency eXchange Trading Library).
    
    This broker supports trading on 100+ exchanges through a unified API.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the CCXT broker.
        
        Args:
            config: Configuration dictionary with the following keys:
                - exchange_id: The CCXT exchange ID (e.g., 'binance', 'coinbasepro')
                - api_key: API key for the exchange
                - secret: API secret for the exchange
                - password: API password (if required by the exchange)
                - sandbox: Whether to use sandbox/testnet (default: False)
        """
        super().__init__(config)
        self.exchange_id = self.config.get('exchange_id', 'binance')
        self.api_key = self.config.get('api_key')
        self.secret = self.config.get('secret')
        self.password = self.config.get('password')
        self.sandbox = self.config.get('sandbox', False)
        self.exchange = None
    
    def connect(self) -> bool:
        """
        Connect to the exchange via CCXT.
        
        Returns:
            bool: True if connection was successful, False otherwise
        """
        try:
            # Get the exchange class from ccxt
            exchange_class = getattr(ccxt, self.exchange_id)
            
            # Initialize the exchange
            self.exchange = exchange_class({
                'apiKey': self.api_key,
                'secret': self.secret,
                'password': self.password,
                'enableRateLimit': True,
            })
            
            # Set sandbox mode if enabled
            if self.sandbox:
                self.exchange.set_sandbox_mode(True)
            
            # Test the connection
            self.exchange.load_markets()
            self.connected = True
            self.logger.info(f"Connected to {self.exchange_id} exchange")
            return True
            
        except ccxt.AuthenticationError as e:
            self.logger.error(f"Authentication failed: {str(e)}")
            raise AuthenticationError(f"Authentication failed: {str(e)}")
        except ccxt.ExchangeError as e:
            self.logger.error(f"Exchange error: {str(e)}")
            raise ConnectionError(f"Exchange error: {str(e)}")
        except Exception as e:
            self.logger.error(f"Failed to connect to {self.exchange_id}: {str(e)}")
            raise ConnectionError(f"Failed to connect to {self.exchange_id}: {str(e)}")
    
    def disconnect(self) -> bool:
        """
        Disconnect from the exchange.
        
        Returns:
            bool: Always returns True
        """
        self.connected = False
        self.exchange = None
        self.logger.info(f"Disconnected from {self.exchange_id} exchange")
        return True
    
    def get_account_info(self) -> Dict[str, Any]:
        """
        Get account information.
        
        Returns:
            Dict containing account information
        """
        self._check_connection()
        
        try:
            balance = self.exchange.fetch_balance()
            return {
                'total_balance': balance.get('total', {}),
                'free_balance': balance.get('free', {}),
                'used_balance': balance.get('used', {}),
                'timestamp': datetime.now(timezone.utc).isoformat(),
            }
        except ccxt.ExchangeError as e:
            self.logger.error(f"Failed to get account info: {str(e)}")
            raise BrokerError(f"Failed to get account info: {str(e)}")
    
    def get_positions(self) -> List[Dict[str, Any]]:
        """
        Get current positions.
        
        Returns:
            List of position dictionaries
        """
        self._check_connection()
        
        try:
            positions = []
            balance = self.exchange.fetch_balance()
            
            for currency, amount in balance['total'].items():
                if amount > 0:  # Only include non-zero balances
                    positions.append({
                        'symbol': currency,
                        'amount': amount,
                        'value': balance['free'].get(currency, 0),
                        'unrealized_pnl': 0,  # CCXT doesn't provide this directly
                        'leverage': 1,  # Default leverage
                    })
            
            return positions
            
        except ccxt.ExchangeError as e:
            self.logger.error(f"Failed to get positions: {str(e)}")
            raise BrokerError(f"Failed to get positions: {str(e)}")
    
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
            symbol: Trading pair/symbol (e.g., 'BTC/USDT', 'AAPL/USD')
            interval: Data interval (e.g., '1m', '5m', '1h', '1d')
            start_date: Start date for historical data
            end_date: End date for historical data (default: now)
            **kwargs: Additional parameters for the exchange
            
        Returns:
            DataFrame with historical data (OHLCV format)
        """
        self._check_connection()
        
        try:
            # Convert dates to timestamps if they're strings
            if isinstance(start_date, str):
                start_date = int(pd.to_datetime(start_date).timestamp() * 1000)
            elif isinstance(start_date, datetime):
                start_date = int(start_date.timestamp() * 1000)
            
            if end_date is None:
                end_date = int(datetime.now(timezone.utc).timestamp() * 1000)
            elif isinstance(end_date, str):
                end_date = int(pd.to_datetime(end_date).timestamp() * 1000)
            elif isinstance(end_date, datetime):
                end_date = int(end_date.timestamp() * 1000)
            
            # Map interval to CCXT format
            interval_map = {
                '1m': '1m', '5m': '5m', '15m': '15m', '30m': '30m',
                '1h': '1h', '2h': '2h', '4h': '4h', '6h': '6h', '8h': '8h', '12h': '12h',
                '1d': '1d', '3d': '3d', '1w': '1w', '1M': '1M'
            }
            
            if interval not in interval_map:
                raise ValueError(f"Unsupported interval: {interval}. Supported intervals: {list(interval_map.keys())}")
            
            # Fetch OHLCV data
            ohlcv = self.exchange.fetch_ohlcv(
                symbol=symbol,
                timeframe=interval_map[interval],
                since=start_date,
                limit=1000,  # Adjust based on exchange limits
                params=kwargs
            )
            
            # Convert to DataFrame
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            return df
            
        except ccxt.ExchangeError as e:
            self.logger.error(f"Failed to get historical data: {str(e)}")
            raise BrokerError(f"Failed to get historical data: {str(e)}")
    
    def place_order(
        self, 
        symbol: str, 
        order_type: str, 
        side: str, 
        amount: float, 
        price: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Place a new order.
        
        Args:
            symbol: Trading pair/symbol (e.g., 'BTC/USDT')
            order_type: Order type ('market', 'limit', 'stop', 'stop_limit')
            side: Order side ('buy' or 'sell')
            amount: Amount to buy/sell
            price: Price for limit/stop orders
            **kwargs: Additional order parameters
            
        Returns:
            Order details
        """
        self._check_connection()
        
        try:
            # Map order type to CCXT format
            order_type = order_type.lower()
            if order_type not in ['market', 'limit', 'stop', 'stop_limit']:
                raise ValueError(f"Unsupported order type: {order_type}")
            
            # Place the order
            order = self.exchange.create_order(
                symbol=symbol,
                type=order_type,
                side=side,
                amount=amount,
                price=price,
                params=kwargs
            )
            
            return order
            
        except ccxt.InsufficientFunds as e:
            self.logger.error(f"Insufficient funds: {str(e)}")
            raise OrderError(f"Insufficient funds: {str(e)}")
        except ccxt.InvalidOrder as e:
            self.logger.error(f"Invalid order: {str(e)}")
            raise OrderError(f"Invalid order: {str(e)}")
        except ccxt.ExchangeError as e:
            self.logger.error(f"Failed to place order: {str(e)}")
            raise BrokerError(f"Failed to place order: {str(e)}")
    
    def cancel_order(self, order_id: str, symbol: Optional[str] = None) -> bool:
        """
        Cancel an order.
        
        Args:
            order_id: Order ID to cancel
            symbol: Trading pair/symbol (required by some exchanges)
            
        Returns:
            bool: True if order was cancelled successfully, False otherwise
        """
        self._check_connection()
        
        try:
            if symbol is None:
                raise ValueError("Symbol is required for canceling orders")
                
            self.exchange.cancel_order(order_id, symbol)
            self.logger.info(f"Cancelled order {order_id}")
            return True
            
        except ccxt.OrderNotFound:
            self.logger.warning(f"Order {order_id} not found or already cancelled")
            return False
        except ccxt.ExchangeError as e:
            self.logger.error(f"Failed to cancel order {order_id}: {str(e)}")
            raise BrokerError(f"Failed to cancel order: {str(e)}")
    
    def get_order_status(self, order_id: str, symbol: Optional[str] = None) -> Dict[str, Any]:
        """
        Get the status of an order.
        
        Args:
            order_id: Order ID to check
            symbol: Trading pair/symbol (required by some exchanges)
            
        Returns:
            Dict containing order status and details
        """
        self._check_connection()
        
        try:
            if symbol is None:
                raise ValueError("Symbol is required for checking order status")
                
            order = self.exchange.fetch_order(order_id, symbol)
            return order
            
        except ccxt.OrderNotFound:
            self.logger.warning(f"Order {order_id} not found")
            raise OrderError(f"Order {order_id} not found")
        except ccxt.ExchangeError as e:
            self.logger.error(f"Failed to get status for order {order_id}: {str(e)}")
            raise BrokerError(f"Failed to get order status: {str(e)}")
    
    def get_open_orders(self, symbol: Optional[str] = None, since: Optional[int] = None, 
                       limit: Optional[int] = None, **kwargs) -> List[Dict[str, Any]]:
        """
        Get all open orders.
        
        Args:
            symbol: Trading pair/symbol (optional)
            since: Timestamp in ms of the earliest order
            limit: Maximum number of orders to return
            **kwargs: Additional parameters for the exchange
            
        Returns:
            List of open orders
        """
        self._check_connection()
        
        try:
            params = kwargs or {}
            if since is not None:
                params['since'] = since
            if limit is not None:
                params['limit'] = limit
                
            orders = self.exchange.fetch_open_orders(symbol, params=params)
            return orders
            
        except ccxt.ExchangeError as e:
            self.logger.error(f"Failed to get open orders: {str(e)}")
            raise BrokerError(f"Failed to get open orders: {str(e)}")
    
    def get_trades_history(self, symbol: Optional[str] = None, since: Optional[int] = None, 
                          limit: Optional[int] = None, **kwargs) -> List[Dict[str, Any]]:
        """
        Get trade history.
        
        Args:
            symbol: Trading pair/symbol (optional)
            since: Timestamp in ms of the earliest trade
            limit: Maximum number of trades to return
            **kwargs: Additional parameters for the exchange
            
        Returns:
            List of trades
        """
        self._check_connection()
        
        try:
            params = kwargs or {}
            if since is not None:
                params['since'] = since
            if limit is not None:
                params['limit'] = limit
                
            trades = self.exchange.fetch_my_trades(symbol, since=since, limit=limit, params=params)
            return trades
            
        except ccxt.ExchangeError as e:
            self.logger.error(f"Failed to get trade history: {str(e)}")
            raise BrokerError(f"Failed to get trade history: {str(e)}")

    def _check_connection(self) -> None:
        """Check if the broker is connected."""
        if not self.connected or self.exchange is None:
            raise ConnectionError("Not connected to exchange. Call connect() first.")

# Register the broker in the broker manager
from ..brokers.manager import BrokerManager
BrokerManager.register_broker('ccxt', CCXTBroker)
