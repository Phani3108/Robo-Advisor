"""
Pocketbits Broker Integration

This module provides integration with Pocketbits cryptocurrency exchange API.
"""
import os
import time
import hmac
import hashlib
import logging
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Union, Any, Tuple
from urllib.parse import urlencode

import requests
import pandas as pd

from . import Broker, Order, OrderType, OrderSide, OrderStatus

class PocketbitsBroker(Broker):
    """
    Broker implementation for Pocketbits cryptocurrency exchange.
    
    This class provides methods to interact with Pocketbits' trading platform.
    """
    
    BASE_URL = "https://api.pocketbits.co.in/api"
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the Pocketbits broker.
        
        Args:
            config: Configuration dictionary containing API keys and settings
        """
        self.config = config
        self.session = None
        self._connected = False
        self._instruments = {}
        self._markets = {}
        
        # Get API credentials from config or environment variables
        pb_config = config.get('pocketbits', {})
        self.api_key = pb_config.get('api_key') or os.getenv('POCKETBITS_API_KEY')
        self.api_secret = pb_config.get('api_secret') or os.getenv('POCKETBITS_API_SECRET')
        
        if not self.api_key or not self.api_secret:
            logging.warning("Pocketbits API key and secret are required for trading")
    
    def _generate_signature(self, data: Dict[str, Any]) -> str:
        """
        Generate HMAC SHA256 signature for Pocketbits API authentication.
        
        Args:
            data: Dictionary of parameters to sign
            
        Returns:
            str: HMAC SHA256 signature
        """
        message = "".join(f"{k}{v}" for k, v in sorted(data.items()))
        return hmac.new(
            self.api_secret.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
    
    def _make_request(self, method: str, endpoint: str, params: Optional[Dict] = None, 
                     auth_required: bool = False) -> Dict:
        """
        Make an HTTP request to the Pocketbits API.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint
            params: Request parameters
            auth_required: Whether authentication is required
            
        Returns:
            Dict: JSON response from the API
        """
        if params is None:
            params = {}
            
        url = f"{self.BASE_URL}{endpoint}"
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'RoboAdvisor/1.0'
        }
        
        # Add authentication headers if required
        if auth_required:
            if not self.api_key or not self.api_secret:
                raise ValueError("API key and secret are required for authenticated requests")
                
            # Add timestamp to parameters
            params['timestamp'] = int(time.time() * 1000)
            
            # Generate signature
            signature = self._generate_signature(params)
            
            # Add authentication headers
            headers['X-PB-KEY'] = self.api_key
            headers['X-PB-SIGN'] = signature
        
        try:
            if method.upper() == 'GET':
                response = self.session.get(url, params=params, headers=headers) if self.session else \
                          requests.get(url, params=params, headers=headers)
            elif method.upper() == 'POST':
                response = self.session.post(url, json=params, headers=headers) if self.session else \
                          requests.post(url, json=params, headers=headers)
            elif method.upper() == 'DELETE':
                response = self.session.delete(url, params=params, headers=headers) if self.session else \
                          requests.delete(url, params=params, headers=headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            error_msg = f"API request failed: {str(e)}"
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_data = e.response.json()
                    error_msg = f"{error_msg} - {error_data.get('message', 'No error message')}"
                except:
                    error_msg = f"{error_msg} - {e.response.text}"
            logging.error(error_msg)
            raise ConnectionError(error_msg)
    
    def connect(self) -> bool:
        """
        Connect to Pocketbits API.
        
        Returns:
            bool: True if connection was successful, False otherwise
        """
        try:
            # Create a session for connection pooling
            self.session = requests.Session()
            
            # Test the connection by fetching markets
            self._load_markets()
            
            self._connected = True
            logging.info("Connected to Pocketbits API")
            return True
            
        except Exception as e:
            logging.error(f"Failed to connect to Pocketbits: {str(e)}")
            self._connected = False
            return False
    
    def _load_markets(self) -> None:
        """Load and cache the list of available markets."""
        try:
            response = self._make_request('GET', '/market/ticker')
            
            if not isinstance(response, dict):
                raise ValueError("Invalid response format from Pocketbits API")
                
            self._markets = response
            
            # Create a mapping of symbols to market data
            for market_id, market_data in self._markets.items():
                base, quote = market_id.split('/')
                self._instruments[market_id] = {
                    'id': market_id,
                    'base': base,
                    'quote': quote,
                    'min_amount': float(market_data.get('min_amount', 0)),
                    'min_price': float(market_data.get('min_price', 0)),
                    'min_total': float(market_data.get('min_total', 0)),
                }
            
            logging.info(f"Loaded {len(self._markets)} markets from Pocketbits")
            
        except Exception as e:
            logging.error(f"Failed to load markets: {str(e)}")
            self._markets = {}
            self._instruments = {}
    
    def disconnect(self) -> None:
        """Disconnect from Pocketbits API."""
        if self.session:
            self.session.close()
            self.session = None
        self._connected = False
        logging.info("Disconnected from Pocketbits")
    
    def is_connected(self) -> bool:
        """Check if connected to Pocketbits API."""
        return self._connected and self.session is not None
    
    def _validate_market(self, symbol: str) -> str:
        """
        Validate and normalize the market symbol.
        
        Args:
            symbol: Trading symbol (e.g., 'BTC/INR', 'ETH/BTC')
            
        Returns:
            str: Normalized market symbol
        """
        # Convert to uppercase and replace any separators with '/'
        symbol = symbol.upper().replace('-', '/').replace('_', '/')
        
        # Check if the market exists
        if symbol not in self._markets:
            raise ValueError(f"Market not found: {symbol}")
            
        return symbol
    
    def place_order(self, order: Order) -> Order:
        """
        Place a new order.
        
        Args:
            order: Order object containing order details
            
        Returns:
            Order: The placed order with updated status and order ID
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Pocketbits")
            
        try:
            # Validate the market
            market = self._validate_market(order.symbol)
            
            # Prepare order parameters
            params = {
                'market': market,
                'side': order.side.value.lower(),
                'quantity': str(order.quantity),
            }
            
            # Add price for limit orders
            if order.order_type == OrderType.LIMIT:
                if not order.price:
                    raise ValueError("Price is required for limit orders")
                params['rate'] = str(order.price)
                params['order_type'] = 'limit'
            else:
                params['order_type'] = 'market'
            
            # Place the order
            response = self._make_request('POST', '/order/new', params, auth_required=True)
            
            # Update the order object
            order.order_id = str(response.get('id'))
            order.status = OrderStatus.PENDING
            order.updated_at = datetime.now(timezone.utc)
            
            # Get the full order details
            return self.get_order_status(order.order_id)
            
        except Exception as e:
            logging.error(f"Failed to place order: {str(e)}")
            order.status = OrderStatus.REJECTED
            order.updated_at = datetime.now(timezone.utc)
            return order
    
    def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an existing order.
        
        Args:
            order_id: The ID of the order to cancel
            
        Returns:
            bool: True if cancellation was successful, False otherwise
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Pocketbits")
            
        try:
            response = self._make_request(
                'POST', 
                '/order/cancel', 
                {'order_id': order_id}, 
                auth_required=True
            )
            
            if response.get('success', False):
                logging.info(f"Cancelled order: {order_id}")
                return True
            else:
                logging.error(f"Failed to cancel order {order_id}: {response.get('message', 'Unknown error')}")
                return False
                
        except Exception as e:
            logging.error(f"Failed to cancel order {order_id}: {str(e)}")
            return False
    
    def get_order_status(self, order_id: str) -> Order:
        """
        Get the status of an order.
        
        Args:
            order_id: The ID of the order to check
            
        Returns:
            Order: The order with updated status
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Pocketbits")
            
        try:
            response = self._make_request(
                'GET', 
                f'/order/status/{order_id}', 
                auth_required=True
            )
            
            # Map Pocketbits order status to our OrderStatus
            status_map = {
                'open': OrderStatus.OPEN,
                'pending': OrderStatus.PENDING,
                'cancelled': OrderStatus.CANCELLED,
                'rejected': OrderStatus.REJECTED,
                'filled': OrderStatus.FILLED,
                'partially_filled': OrderStatus.PARTIALLY_FILLED
            }
            
            # Create and return the order object
            order = Order(
                symbol=response.get('market'),
                side=OrderSide.BUY if response.get('side') == 'buy' else OrderSide.SELL,
                order_type=OrderType.LIMIT if response.get('type') == 'limit' else OrderType.MARKET,
                quantity=float(response.get('quantity', 0)),
                price=float(response.get('rate', 0)),
                order_id=str(response.get('id')),
                status=status_map.get(response.get('status', '').lower(), OrderStatus.PENDING),
                filled_quantity=float(response.get('filled_quantity', 0)),
                remaining_quantity=float(response.get('remaining_quantity', 0)),
                avg_fill_price=float(response.get('avg_price', 0)),
                created_at=datetime.fromisoformat(response.get('created_at').replace('Z', '+00:00')),
                updated_at=datetime.fromisoformat(response.get('updated_at', response.get('created_at', '')).replace('Z', '+00:00')),
            )
            
            return order
            
        except Exception as e:
            logging.error(f"Failed to get order status for {order_id}: {str(e)}")
            raise
    
    def get_positions(self) -> Dict[str, float]:
        """
        Get current positions.
        
        Returns:
            Dict[str, float]: Dictionary mapping symbols to position quantities
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Pocketbits")
            
        try:
            # Get account balances
            response = self._make_request('GET', '/account/balances', auth_required=True)
            
            # Filter non-zero balances
            positions = {}
            for asset, balance in response.items():
                free = float(balance.get('free', 0))
                locked = float(balance.get('locked', 0))
                total = free + locked
                
                if total > 0:
                    positions[asset] = total
            
            return positions
            
        except Exception as e:
            logging.error(f"Failed to get positions: {str(e)}")
            return {}
    
    def get_account_balance(self) -> Dict[str, float]:
        """
        Get account balance and cash available.
        
        Returns:
            Dict[str, float]: Dictionary containing account balance information
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Pocketbits")
            
        try:
            # Get account balances
            response = self._make_request('GET', '/account/balances', auth_required=True)
            
            # Calculate total balance
            total_balance = 0.0
            balances = {}
            
            for asset, balance in response.items():
                free = float(balance.get('free', 0))
                locked = float(balance.get('locked', 0))
                total = free + locked
                
                if total > 0:
                    balances[asset] = {
                        'free': free,
                        'locked': locked,
                        'total': total
                    }
                    
                    # For INR, add to total balance directly
                    if asset == 'INR':
                        total_balance += total
                    else:
                        # For other assets, we'd need to get the current price to calculate value
                        # This is a simplified version - in a real implementation, you'd fetch prices
                        pass
            
            return {
                'total_balance': total_balance,
                'balances': balances
            }
            
        except Exception as e:
            logging.error(f"Failed to get account balance: {str(e)}")
            return {}
    
    def get_historical_data(
        self, 
        symbol: str, 
        interval: str = '1d', 
        start: Optional[datetime] = None, 
        end: Optional[datetime] = None,
        limit: int = 1000
    ) -> pd.DataFrame:
        """
        Get historical market data.
        
        Args:
            symbol: The symbol to get data for (e.g., 'BTC/INR')
            interval: The interval for the data (1m, 5m, 15m, 1h, 1d)
            start: Start date for the data
            end: End date for the data
            limit: Maximum number of candles to return
            
        Returns:
            pd.DataFrame: DataFrame containing the historical data
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Pocketbits")
            
        try:
            # Validate the market
            market = self._validate_market(symbol)
            
            # Map interval to Pocketbits format
            interval_map = {
                '1m': '1m',
                '5m': '5m',
                '15m': '15m',
                '30m': '30m',
                '1h': '1h',
                '4h': '4h',
                '1d': '1d',
            }
            
            if interval not in interval_map:
                raise ValueError(f"Unsupported interval: {interval}. Supported intervals: {list(interval_map.keys())}")
            
            # Prepare parameters
            params = {
                'market': market,
                'interval': interval_map[interval],
                'limit': min(limit, 1000)  # Max 1000 candles per request
            }
            
            # Add timestamp parameters if provided
            if start is not None:
                params['start_time'] = int(start.timestamp())
            if end is not None:
                params['end_time'] = int(end.timestamp())
            
            # Fetch OHLCV data
            response = self._make_request('GET', '/market/ohlcv', params)
            
            if not isinstance(response, list):
                raise ValueError("Unexpected response format from Pocketbits API")
            
            # Convert to DataFrame
            df = pd.DataFrame(response, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            
            if not df.empty:
                # Convert timestamp to datetime and set as index
                df['date'] = pd.to_datetime(df['timestamp'], unit='s')
                df.set_index('date', inplace=True)
                
                # Convert data types
                for col in ['open', 'high', 'low', 'close', 'volume']:
                    df[col] = df[col].astype(float)
                
                # Rename columns to match standard OHLCV
                df = df.rename(columns={
                    'open': 'Open',
                    'high': 'High',
                    'low': 'Low',
                    'close': 'Close',
                    'volume': 'Volume'
                })
                
                # Add symbol column
                df['Symbol'] = symbol
                
                # Sort by date
                df.sort_index(inplace=True)
            
            return df
            
        except Exception as e:
            logging.error(f"Failed to get historical data for {symbol}: {str(e)}")
            return pd.DataFrame()
    
    def __str__(self) -> str:
        """String representation of the broker."""
        status = "Connected" if self.is_connected() else "Disconnected"
        return f"PocketbitsBroker(status={status}, api_key={self.api_key[:4]}...)" if self.api_key else "PocketbitsBroker(Not Configured)"
