"""
Zerodha Broker Integration

This module provides integration with Zerodha's Kite Connect API.
"""
import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Union, Any

import pandas as pd
from kiteconnect import KiteConnect, KiteTicker

from . import Broker, Order, OrderType, OrderSide, OrderStatus

class ZerodhaBroker(Broker):
    """
    Broker implementation for Zerodha Kite Connect API.
    
    This class provides methods to interact with Zerodha's trading platform.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the Zerodha broker.
        
        Args:
            config: Configuration dictionary containing API keys and settings
        """
        self.config = config
        self.kite = None
        self.ticker = None
        self._connected = False
        self._instruments = None
        self._instruments_token_map = {}
        self._instruments_symbol_map = {}
        
        # Get API credentials from config or environment variables
        zerodha_config = config.get('zerodha', {})
        self.api_key = zerodha_config.get('api_key') or os.getenv('ZERODHA_API_KEY')
        self.api_secret = zerodha_config.get('api_secret') or os.getenv('ZERODHA_API_SECRET')
        self.access_token = zerodha_config.get('access_token') or os.getenv('ZERODHA_ACCESS_TOKEN')
        self.root_url = zerodha_config.get('root_url', 'https://api.kite.trade')
        
        if not self.api_key or not (self.access_token or self.api_secret):
            logging.warning("Zerodha API key and access token (or API secret) are required")
    
    def connect(self) -> bool:
        """
        Connect to Zerodha's Kite Connect API.
        
        Returns:
            bool: True if connection was successful, False otherwise
        """
        try:
            # Initialize Kite Connect
            self.kite = KiteConnect(api_key=self.api_key)
            
            # If we have an access token, use it directly
            if self.access_token:
                self.kite.set_access_token(self.access_token)
            # Otherwise, we'd need to generate a new access token using the request token
            # This would typically be done via the login flow
            
            # Test the connection
            profile = self.kite.profile()
            
            # Initialize WebSocket for real-time data
            self.ticker = KiteTicker(
                api_key=self.api_key,
                access_token=self.access_token,
                debug=False
            )
            
            # Load instruments list
            self._load_instruments()
            
            self._connected = True
            logging.info(f"Connected to Zerodha as {profile.get('user_name')} (User ID: {profile.get('user_id')})")
            return True
            
        except Exception as e:
            logging.error(f"Failed to connect to Zerodha: {str(e)}")
            self._connected = False
            return False
    
    def _load_instruments(self) -> None:
        """Load and cache the list of tradable instruments."""
        if not self.kite:
            raise ConnectionError("Not connected to Zerodha")
            
        try:
            # Get all NSE instruments
            self._instruments = self.kite.instruments('NSE')
            
            # Create mapping dictionaries for quick lookup
            self._instruments_token_map = {
                str(instr['instrument_token']): instr for instr in self._instruments
            }
            
            self._instruments_symbol_map = {
                f"{instr['tradingsymbol']}-{instr['exchange']}": instr 
                for instr in self._instruments
            }
            
            logging.info(f"Loaded {len(self._instruments)} instruments")
            
        except Exception as e:
            logging.error(f"Failed to load instruments: {str(e)}")
            self._instruments = []
    
    def _get_instrument_token(self, symbol: str, exchange: str = 'NSE') -> int:
        """
        Get the instrument token for a given symbol and exchange.
        
        Args:
            symbol: Trading symbol (e.g., 'RELIANCE', 'INFY')
            exchange: Exchange (e.g., 'NSE', 'BSE')
            
        Returns:
            int: Instrument token
        """
        key = f"{symbol}-{exchange}"
        if key in self._instruments_symbol_map:
            return self._instruments_symbol_map[key]['instrument_token']
        raise ValueError(f"Instrument not found: {symbol} on {exchange}")
    
    def _get_symbol_from_token(self, token: int) -> str:
        """
        Get the trading symbol from an instrument token.
        
        Args:
            token: Instrument token
            
        Returns:
            str: Trading symbol
        """
        token_str = str(token)
        if token_str in self._instruments_token_map:
            return self._instruments_token_map[token_str]['tradingsymbol']
        raise ValueError(f"Token not found: {token}")
    
    def disconnect(self) -> None:
        """Disconnect from Zerodha's API."""
        if self.ticker:
            self.ticker.close()
            self.ticker = None
            
        self.kite = None
        self._connected = False
        logging.info("Disconnected from Zerodha")
    
    def is_connected(self) -> bool:
        """Check if connected to Zerodha's API."""
        return self._connected and self.kite is not None
    
    def place_order(self, order: Order) -> Order:
        """
        Place a new order.
        
        Args:
            order: Order object containing order details
            
        Returns:
            Order: The placed order with updated status and order ID
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Zerodha")
        
        try:
            # Get the instrument token
            token = self._get_instrument_token(order.symbol)
            
            # Map order type to Kite order type
            if order.order_type == OrderType.MARKET:
                order_type = self.kite.ORDER_TYPE_MARKET
            elif order.order_type == OrderType.LIMIT:
                order_type = self.kite.ORDER_TYPE_LIMIT
            elif order.order_type == OrderType.STOP_LOSS_LIMIT:
                order_type = self.kite.ORDER_TYPE_SLM
            else:
                raise ValueError(f"Unsupported order type: {order.order_type}")
            
            # Map order side to Kite transaction type
            transaction_type = self.kite.TRANSACTION_TYPE_BUY if order.side == OrderSide.BUY else self.kite.TRANSACTION_TYPE_SELL
            
            # Map time in force
            validity = self.kite.VALIDITY_DAY
            if order.time_in_force == 'IOC':
                validity = self.kite.VALIDITY_IOC
            elif order.time_in_force == 'DAY':
                validity = self.kite.VALIDITY_DAY
            
            # Place the order
            order_id = self.kite.place_order(
                variety=self.kite.VARIETY_REGULAR,
                exchange=self.kite.EXCHANGE_NSE,
                tradingsymbol=order.symbol,
                transaction_type=transaction_type,
                quantity=int(order.quantity),
                price=float(order.price) if order.price else None,
                order_type=order_type,
                product=self.kite.PRODUCT_MIS if order.margin else self.kite.PRODUCT_CNC,
                validity=validity,
                disclosed_quantity=None,
                trigger_price=float(order.stop_price) if order.stop_price else None,
                squareoff=0,
                stoploss=0,
                trailing_stoploss=0,
                tag="RoboAdvisor"
            )
            
            # Update the order object
            order.order_id = str(order_id)
            order.status = OrderStatus.PENDING
            order.updated_at = datetime.now(timezone.utc)
            
            # Get the order details
            return self.get_order_status(order_id)
            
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
            raise ConnectionError("Not connected to Zerodha")
            
        try:
            self.kite.cancel_order(
                variety=self.kite.VARIETY_REGULAR,
                order_id=order_id
            )
            logging.info(f"Cancelled order: {order_id}")
            return True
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
            raise ConnectionError("Not connected to Zerodha")
            
        try:
            # Get the order details from Kite
            orders = self.kite.orders()
            kite_order = next((o for o in orders if str(o['order_id']) == order_id), None)
            
            if not kite_order:
                raise ValueError(f"Order {order_id} not found")
            
            # Map Kite order status to our OrderStatus
            status_map = {
                'OPEN': OrderStatus.OPEN,
                'TRIGGER PENDING': OrderStatus.PENDING,
                'CANCELLED': OrderStatus.CANCELLED,
                'REJECTED': OrderStatus.REJECTED,
                'COMPLETE': OrderStatus.FILLED
            }
            
            # Create and return the order object
            order = Order(
                symbol=kite_order['tradingsymbol'],
                side=OrderSide.BUY if kite_order['transaction_type'] == 'BUY' else OrderSide.SELL,
                order_type=OrderType.MARKET if kite_order['order_type'] == 'MARKET' else OrderType.LIMIT,
                quantity=float(kite_order['quantity']),
                price=float(kite_order['price']) if kite_order['price'] else None,
                order_id=str(kite_order['order_id']),
                status=status_map.get(kite_order['status'], OrderStatus.PENDING),
                filled_quantity=float(kite_order['filled_quantity']),
                remaining_quantity=float(kite_order['pending_quantity']),
                avg_fill_price=float(kite_order['average_price']) if kite_order['average_price'] else None,
                created_at=kite_order['order_timestamp'],
                updated_at=kite_order['exchange_update_timestamp'] or kite_order['order_timestamp'],
                time_in_force=kite_order['validity']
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
            raise ConnectionError("Not connected to Zerodha")
            
        try:
            positions = self.kite.positions()
            net_positions = {}
            
            # Combine net positions from day and net positions
            for pos_type in ['net', 'day']:
                for pos in positions.get(pos_type, []):
                    symbol = pos['tradingsymbol']
                    quantity = float(pos['quantity'])
                    
                    if quantity != 0:  # Only include non-zero positions
                        if symbol in net_positions:
                            net_positions[symbol] += quantity
                        else:
                            net_positions[symbol] = quantity
            
            return net_positions
            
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
            raise ConnectionError("Not connected to Zerodha")
            
        try:
            # Get margins
            margins = self.kite.margins()
            
            # Get available balance
            balance = {
                'available_cash': float(margins['equity']['available']['live_balance'] or 0),
                'utilised_debits': float(margins['equity']['utilised']['debits'] or 0),
                'net_balance': float(margins['equity']['available']['live_balance'] or 0) - float(margins['equity']['utilised']['debits'] or 0),
                'collateral': float(margins['equity']['available']['adhoc_margin'] or 0),
                'intraday_payin': float(margins['equity']['available']['intraday_payin'] or 0),
                'funds': float(margins['equity']['available']['opening_balance'] or 0),
                'used_margin': float(margins['equity']['utilised']['m2m_realised'] or 0) + float(margins['equity']['utilised']['m2m_unrealised'] or 0),
                'unrealized_m2m': float(margins['equity']['utilised']['m2m_unrealised'] or 0),
                'realized_m2m': float(margins['equity']['utilised']['m2m_realised'] or 0)
            }
            
            return balance
            
        except Exception as e:
            logging.error(f"Failed to get account balance: {str(e)}")
            return {}
    
    def get_historical_data(
        self, 
        symbol: str, 
        interval: str = 'day', 
        start: Optional[datetime] = None, 
        end: Optional[datetime] = None,
        continuous: bool = False,
        oi: bool = False
    ) -> pd.DataFrame:
        """
        Get historical market data.
        
        Args:
            symbol: The symbol to get data for (e.g., 'RELIANCE', 'NIFTY20JUL21FUT')
            interval: The interval for the data (minute, day, 3minute, 5minute, 10minute, 15minute, 30minute, 60minute)
            start: Start date for the data
            end: End date for the data
            continuous: For continuous futures data (default: False)
            oi: Include open interest (default: False)
            
        Returns:
            pd.DataFrame: DataFrame containing the historical data
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Zerodha")
            
        try:
            # Default to 1 year of daily data if no dates provided
            if end is None:
                end = datetime.now(timezone.utc)
            if start is None:
                start = end - timedelta(days=365)
            
            # Convert datetime to date for daily intervals
            if interval == 'day':
                from_date = start.date()
                to_date = end.date()
            else:
                from_date = start
                to_date = end
            
            # Get the instrument token
            token = self._get_instrument_token(symbol)
            
            # Convert interval to Kite's format
            kite_interval = interval
            if interval == '1m':
                kite_interval = 'minute'
            elif interval.endswith('m'):
                kite_interval = f"{interval}inute"
            elif interval == '1d':
                kite_interval = 'day'
            
            # Get historical data
            data = self.kite.historical_data(
                instrument_token=token,
                from_date=from_date,
                to_date=to_date,
                interval=kite_interval,
                continuous=continuous,
                oi=oi
            )
            
            # Convert to DataFrame
            df = pd.DataFrame(data)
            
            if not df.empty:
                # Convert date to datetime and set as index
                df['date'] = pd.to_datetime(df['date'])
                df.set_index('date', inplace=True)
                
                # Rename columns to match standard OHLCV
                df = df.rename(columns={
                    'open': 'Open',
                    'high': 'High',
                    'low': 'Low',
                    'close': 'Close',
                    'volume': 'Volume',
                    'oi': 'OpenInterest'
                })
                
                # Add symbol column
                df['Symbol'] = symbol
            
            return df
            
        except Exception as e:
            logging.error(f"Failed to get historical data for {symbol}: {str(e)}")
            return pd.DataFrame()
    
    def __str__(self) -> str:
        """String representation of the broker."""
        status = "Connected" if self.is_connected() else "Disconnected"
        return f"ZerodhaBroker(status={status}, api_key={self.api_key[:4]}...)" if self.api_key else "ZerodhaBroker(Not Configured)"
