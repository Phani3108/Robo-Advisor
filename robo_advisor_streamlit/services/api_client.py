"""
API Client for Robo Advisor

This module provides a client for interacting with the Robo Advisor backend API.
It handles authentication, request/response serialization, and error handling.
"""
import os
import json
import logging
from typing import Dict, List, Optional, Any, Union
import requests
from datetime import datetime, timedelta

# Configure logging
logger = logging.getLogger(__name__)

class APIClient:
    """Client for interacting with the Robo Advisor backend API"""
    
    def __init__(self, base_url: str = None, api_key: str = None):
        """
        Initialize the API client.
        
        Args:
            base_url: Base URL of the API (default: from environment or 'http://localhost:8000')
            api_key: API key for authentication (default: from environment)
        """
        self.base_url = base_url or os.getenv('BACKEND_URL', 'http://localhost:8000')
        self.api_key = api_key or os.getenv('API_KEY')
        self.session = requests.Session()
        
        # Set up session headers
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        })
        
        if self.api_key:
            self.session.headers['Authorization'] = f'Bearer {self.api_key}'
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Optional[Dict[str, Any]]:
        """
        Send an HTTP request to the API.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint (without base URL)
            **kwargs: Additional arguments to pass to requests.request()
            
        Returns:
            Dict containing the JSON response, or None if the request failed
            
        Raises:
            requests.exceptions.RequestException: If the request fails
        """
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        try:
            # Log request
            logger.debug(f"Sending {method} request to {url}")
            
            # Send request
            response = self.session.request(method, url, **kwargs)
            
            # Log response
            logger.debug(f"Response status: {response.status_code}")
            
            # Handle response
            response.raise_for_status()
            
            # Parse JSON response
            if response.text:
                return response.json()
            return {}
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise
    
    def login(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate with the API and get an access token.
        
        Args:
            username: Username
            password: Password
            
        Returns:
            Dict containing the authentication token and user info, or None if login failed
        """
        try:
            response = self._request(
                'POST',
                '/api/auth/token',
                data={
                    'username': username,
                    'password': password
                },
                headers={'Content-Type': 'application/x-www-form-urlencoded'}
            )
            
            if response and 'access_token' in response:
                # Update session with new token
                self.api_key = response['access_token']
                self.session.headers['Authorization'] = f'Bearer {self.api_key}'
                
                # Store user info in response
                if 'user' in response:
                    response['user']['token'] = self.api_key
                
                return response
                
        except Exception as e:
            logger.error(f"Login failed: {e}")
            
        return None
    
    def get_user_info(self) -> Optional[Dict[str, Any]]:
        """
        Get information about the currently authenticated user.
        
        Returns:
            Dict containing user information, or None if not authenticated
        """
        try:
            return self._request('GET', '/api/users/me')
        except Exception as e:
            logger.error(f"Failed to get user info: {e}")
            return None
    
    # Market Data Endpoints
    
    def get_market_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get current market data for a symbol.
        
        Args:
            symbol: Trading symbol (e.g., 'BTC/USD')
            
        Returns:
            Dict containing market data, or None if the request failed
        """
        try:
            return self._request('GET', f'/api/market/quote/{symbol}')
        except Exception as e:
            logger.error(f"Failed to get market data for {symbol}: {e}")
            return None
    
    def get_historical_data(
        self, 
        symbol: str, 
        interval: str = '1h', 
        start_time: int = None, 
        end_time: int = None,
        limit: int = 1000
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Get historical price data for a symbol.
        
        Args:
            symbol: Trading symbol (e.g., 'BTC/USD')
            interval: Candle interval (e.g., '1m', '5m', '1h', '1d')
            start_time: Start time in milliseconds since epoch
            end_time: End time in milliseconds since epoch
            limit: Maximum number of candles to return
            
        Returns:
            List of candle data, or None if the request failed
        """
        try:
            params = {
                'interval': interval,
                'limit': limit
            }
            
            if start_time:
                params['start_time'] = start_time
            if end_time:
                params['end_time'] = end_time
            
            return self._request('GET', f'/api/market/historical/{symbol}', params=params)
        except Exception as e:
            logger.error(f"Failed to get historical data for {symbol}: {e}")
            return None
    
    def search_symbols(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for trading symbols.
        
        Args:
            query: Search query
            limit: Maximum number of results to return
            
        Returns:
            List of matching symbols, or empty list if the request failed
        """
        try:
            response = self._request('GET', '/api/market/search', params={'q': query, 'limit': limit})
            return response.get('results', []) if response else []
        except Exception as e:
            logger.error(f"Symbol search failed: {e}")
            return []
    
    # Trading Endpoints
    
    def get_orders(
        self, 
        symbol: str = None, 
        status: str = None, 
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Get a list of orders.
        
        Args:
            symbol: Filter by symbol
            status: Filter by status (e.g., 'open', 'closed', 'all')
            limit: Maximum number of orders to return
            offset: Number of orders to skip
            
        Returns:
            List of orders, or empty list if the request failed
        """
        try:
            params = {'limit': limit, 'offset': offset}
            if symbol:
                params['symbol'] = symbol
            if status:
                params['status'] = status
                
            response = self._request('GET', '/api/trading/orders', params=params)
            return response.get('orders', []) if response else []
        except Exception as e:
            logger.error(f"Failed to get orders: {e}")
            return []
    
    def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """
        Get details of a specific order.
        
        Args:
            order_id: Order ID
            
        Returns:
            Order details, or None if the request failed
        """
        try:
            return self._request('GET', f'/api/trading/orders/{order_id}')
        except Exception as e:
            logger.error(f"Failed to get order {order_id}: {e}")
            return None
    
    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float = None,
        stop_price: float = None,
        time_in_force: str = 'GTC',
        client_order_id: str = None
    ) -> Optional[Dict[str, Any]]:
        """
        Place a new order.
        
        Args:
            symbol: Trading symbol (e.g., 'BTC/USD')
            side: Order side ('buy' or 'sell')
            order_type: Order type ('market', 'limit', 'stop', 'stop_limit')
            quantity: Order quantity
            price: Order price (required for limit and stop-limit orders)
            stop_price: Stop price (required for stop and stop-limit orders)
            time_in_force: Time in force ('GTC', 'IOC', 'FOK')
            client_order_id: Client-specified order ID
            
        Returns:
            Order details if successful, None otherwise
        """
        try:
            data = {
                'symbol': symbol,
                'side': side.lower(),
                'type': order_type.lower(),
                'quantity': float(quantity),
                'time_in_force': time_in_force.upper()
            }
            
            if price is not None:
                data['price'] = float(price)
                
            if stop_price is not None:
                data['stop_price'] = float(stop_price)
                
            if client_order_id:
                data['client_order_id'] = client_order_id
            
            return self._request('POST', '/api/trading/orders', json=data)
        except Exception as e:
            logger.error(f"Failed to place order: {e}")
            return None
    
    def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an order.
        
        Args:
            order_id: Order ID to cancel
            
        Returns:
            True if the order was cancelled successfully, False otherwise
        """
        try:
            response = self._request('DELETE', f'/api/trading/orders/{order_id}')
            return response is not None and response.get('status') == 'cancelled'
        except Exception as e:
            logger.error(f"Failed to cancel order {order_id}: {e}")
            return False
    
    def get_positions(self, symbol: str = None) -> List[Dict[str, Any]]:
        """
        Get current positions.
        
        Args:
            symbol: Filter by symbol
            
        Returns:
            List of positions, or empty list if the request failed
        """
        try:
            params = {}
            if symbol:
                params['symbol'] = symbol
                
            response = self._request('GET', '/api/trading/positions', params=params)
            return response.get('positions', []) if response else []
        except Exception as e:
            logger.error(f"Failed to get positions: {e}")
            return []
    
    def get_trades(
        self, 
        symbol: str = None, 
        order_id: str = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Get trade history.
        
        Args:
            symbol: Filter by symbol
            order_id: Filter by order ID
            limit: Maximum number of trades to return
            offset: Number of trades to skip
            
        Returns:
            List of trades, or empty list if the request failed
        """
        try:
            params = {'limit': limit, 'offset': offset}
            if symbol:
                params['symbol'] = symbol
            if order_id:
                params['order_id'] = order_id
                
            response = self._request('GET', '/api/trading/trades', params=params)
            return response.get('trades', []) if response else []
        except Exception as e:
            logger.error(f"Failed to get trades: {e}")
            return []
    
    # Portfolio Endpoints
    
    def get_portfolio_summary(self) -> Optional[Dict[str, Any]]:
        """
        Get portfolio summary.
        
        Returns:
            Portfolio summary, or None if the request failed
        """
        try:
            return self._request('GET', '/api/portfolio/summary')
        except Exception as e:
            logger.error(f"Failed to get portfolio summary: {e}")
            return None
    
    def get_holdings(self, symbol: str = None) -> List[Dict[str, Any]]:
        """
        Get current holdings.
        
        Args:
            symbol: Filter by symbol
            
        Returns:
            List of holdings, or empty list if the request failed
        """
        try:
            params = {}
            if symbol:
                params['symbol'] = symbol
                
            response = self._request('GET', '/api/portfolio/holdings', params=params)
            return response.get('holdings', []) if response else []
        except Exception as e:
            logger.error(f"Failed to get holdings: {e}")
            return []
    
    def get_transactions(
        self, 
        symbol: str = None,
        transaction_type: str = None,
        start_time: int = None,
        end_time: int = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Get transaction history.
        
        Args:
            symbol: Filter by symbol
            transaction_type: Filter by transaction type (e.g., 'deposit', 'withdrawal', 'trade')
            start_time: Filter by start time (milliseconds since epoch)
            end_time: Filter by end time (milliseconds since epoch)
            limit: Maximum number of transactions to return
            offset: Number of transactions to skip
            
        Returns:
            List of transactions, or empty list if the request failed
        """
        try:
            params = {'limit': limit, 'offset': offset}
            if symbol:
                params['symbol'] = symbol
            if transaction_type:
                params['type'] = transaction_type
            if start_time:
                params['start_time'] = start_time
            if end_time:
                params['end_time'] = end_time
                
            response = self._request('GET', '/api/portfolio/transactions', params=params)
            return response.get('transactions', []) if response else []
        except Exception as e:
            logger.error(f"Failed to get transactions: {e}")
            return []

# Global API client instance
_client = None

def init_api_client(base_url: str = None, api_key: str = None) -> APIClient:
    """
    Initialize the global API client.
    
    Args:
        base_url: Base URL of the API
        api_key: API key for authentication
        
    Returns:
        Initialized APIClient instance
    """
    global _client
    _client = APIClient(base_url, api_key)
    return _client

def get_api_client() -> APIClient:
    """
    Get the global API client instance.
    
    Returns:
        APIClient instance
        
    Raises:
        RuntimeError: If the client has not been initialized
    """
    if _client is None:
        raise RuntimeError("API client has not been initialized. Call init_api_client() first.")
    return _client

# Helper functions for common operations
def login(username: str, password: str, base_url: str = None) -> bool:
    """
    Log in to the API and initialize the global client.
    
    Args:
        username: Username
        password: Password
        base_url: Base URL of the API
        
    Returns:
        True if login was successful, False otherwise
    """
    try:
        # Create a temporary client for login
        temp_client = APIClient(base_url=base_url)
        response = temp_client.login(username, password)
        
        if response and 'access_token' in response:
            # Initialize the global client with the token
            init_api_client(base_url=base_url, api_key=response['access_token'])
            return True
            
    except Exception as e:
        logger.error(f"Login failed: {e}")
        
    return False

def logout():
    """Log out and clear the global client."""
    global _client
    _client = None

# Export commonly used functions
__all__ = [
    'APIClient',
    'init_api_client',
    'get_api_client',
    'login',
    'logout'
]
