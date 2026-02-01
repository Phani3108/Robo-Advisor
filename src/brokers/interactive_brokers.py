"""
Interactive Brokers (IBKR) Integration

This module provides integration with Interactive Brokers' TWS API.
"""
import os
import time
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Union, Any

import pandas as pd
from ib_insync import IB, Stock, Forex, util

from . import Broker, Order, OrderType, OrderSide, OrderStatus

class InteractiveBrokers(Broker):
    """
    Broker implementation for Interactive Brokers.
    
    Requires IB Gateway or TWS to be running with API access enabled.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the Interactive Brokers client.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.ib = None
        self._connected = False
        self._next_order_id = None
        
        # Get connection details from config or environment
        ib_config = config.get('interactive_brokers', {})
        self.host = ib_config.get('host', '127.0.0.1')
        self.port = ib_config.get('port', 7497)  # 7497 for TWS, 4001 for IB Gateway
        self.client_id = ib_config.get('client_id', 1)
        self.read_only = ib_config.get('read_only', False)
        self.timeout = ib_config.get('timeout', 30)
        
        # Trading parameters
        self.account = ib_config.get('account', '')
    
    def connect(self) -> bool:
        """
        Connect to Interactive Brokers TWS or IB Gateway.
        
        Returns:
            bool: True if connection was successful, False otherwise
        """
        try:
            self.ib = IB()
            self.ib.connect(
                self.host,
                self.port,
                clientId=self.client_id,
                readonly=self.read_only,
                timeout=self.timeout
            )
            
            # Get the next valid order ID
            self._next_order_id = self.ib.client.getReqId()
            
            # Get account info
            if not self.account:
                self.account = self.ib.managedAccounts()[0]
            
            self._connected = True
            logging.info(f"Connected to Interactive Brokers (Account: {self.account})")
            return True
            
        except Exception as e:
            logging.error(f"Failed to connect to Interactive Brokers: {str(e)}")
            self._connected = False
            return False
    
    def disconnect(self) -> None:
        """Disconnect from Interactive Brokers."""
        if self.ib and self.ib.isConnected():
            self.ib.disconnect()
        self._connected = False
        logging.info("Disconnected from Interactive Brokers")
    
    def is_connected(self) -> bool:
        """Check if connected to Interactive Brokers."""
        return self._connected and self.ib is not None and self.ib.isConnected()
    
    def _get_contract(self, symbol: str, asset_type: str = 'STK', exchange: str = 'SMART', currency: str = 'USD') -> Any:
        """
        Get IB contract for the given symbol.
        
        Args:
            symbol: The symbol to get the contract for
            asset_type: Type of asset (STK, CASH, etc.)
            exchange: Exchange where the asset is traded
            currency: Currency of the asset
            
        Returns:
            IB Contract object
        """
        if asset_type.upper() == 'STK':
            return Stock(symbol, exchange, currency)
        elif asset_type.upper() == 'CASH':
            base, quote = symbol.split('/') if '/' in symbol else (symbol[:3], symbol[3:])
            return Forex(f'{base}{quote}')
        else:
            raise ValueError(f"Unsupported asset type: {asset_type}")
    
    def place_order(self, order: Order) -> Order:
        """
        Place a new order.
        
        Args:
            order: Order object containing order details
            
        Returns:
            Order: The placed order with updated status and order ID
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Interactive Brokers")
        
        try:
            # Get the contract
            contract = self._get_contract(order.symbol)
            
            # Map order type to IB order type
            if order.order_type == OrderType.MARKET:
                ib_order = self.ib.marketOrder(order.side.value, order.quantity)
            elif order.order_type == OrderType.LIMIT:
                ib_order = self.ib.limitOrder(
                    order.side.value,
                    order.quantity,
                    order.price
                )
            elif order.order_type == OrderType.STOP:
                ib_order = self.ib.stopOrder(
                    order.side.value,
                    order.quantity,
                    order.stop_price
                )
            elif order.order_type == OrderType.STOP_LIMIT:
                ib_order = self.ib.stopLimitOrder(
                    order.side.value,
                    order.quantity,
                    order.price,
                    order.stop_price
                )
            else:
                raise ValueError(f"Unsupported order type: {order.order_type}")
            
            # Set order attributes
            ib_order.account = self.account
            ib_order.orderId = self._next_order_id
            ib_order.transmit = True
            
            if order.time_in_force == 'IOC':
                ib_order.tif = 'IOC'
            elif order.time_in_force == 'FOK':
                ib_order.tif = 'FOK'
            else:  # Default to GTC
                ib_order.tif = 'GTC'
            
            # Place the order
            trade = self.ib.placeOrder(contract, ib_order)
            
            # Update the order object
            order.order_id = str(trade.order.orderId)
            order.status = OrderStatus.PENDING
            order.updated_at = datetime.now(timezone.utc)
            
            # Wait for order submission
            self.ib.sleep(1)  # Small delay to ensure order is processed
            
            # Update order status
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
            raise ConnectionError("Not connected to Interactive Brokers")
            
        try:
            self.ib.cancelOrder(self.ib.getOrderByOrderId(int(order_id)))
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
            raise ConnectionError("Not connected to Interactive Brokers")
            
        try:
            # Get all open orders
            open_orders = self.ib.openOrders()
            
            # Find the order
            for trade in open_orders:
                if str(trade.order.orderId) == order_id:
                    # Map IB order to our Order object
                    order = Order(
                        symbol=trade.contract.symbol,
                        side=OrderSide.BUY if trade.order.action == 'BUY' else OrderSide.SELL,
                        order_type=OrderType.MARKET if trade.order.orderType == 'MKT' else OrderType.LIMIT,
                        quantity=float(trade.order.totalQuantity),
                        price=float(trade.order.lmtPrice) if trade.order.orderType == 'LMT' else None,
                        order_id=str(trade.order.orderId),
                        status=OrderStatus.PENDING,  # Simplified for this example
                        filled_quantity=float(trade.orderStatus.filled or 0),
                        remaining_quantity=float(trade.orderStatus.remaining or trade.order.totalQuantity),
                        avg_fill_price=float(trade.orderStatus.avgFillPrice or 0),
                        created_at=datetime.now(timezone.utc) - timedelta(minutes=1),  # Approximate
                        updated_at=datetime.now(timezone.utc),
                        time_in_force=trade.order.tif
                    )
                    return order
            
            # If order not found in open orders, check filled orders
            trades = self.ib.trades()
            for trade in trades:
                if str(trade.order.orderId) == order_id:
                    # Map IB order to our Order object
                    order = Order(
                        symbol=trade.contract.symbol,
                        side=OrderSide.BUY if trade.order.action == 'BUY' else OrderSide.SELL,
                        order_type=OrderType.MARKET if trade.order.orderType == 'MKT' else OrderType.LIMIT,
                        quantity=float(trade.order.totalQuantity),
                        price=float(trade.order.lmtPrice) if trade.order.orderType == 'LMT' else None,
                        order_id=str(trade.order.orderId),
                        status=OrderStatus.FILLED if trade.orderStatus.status == 'Filled' else OrderStatus.CANCELLED,
                        filled_quantity=float(trade.orderStatus.filled or 0),
                        remaining_quantity=float(trade.orderStatus.remaining or 0),
                        avg_fill_price=float(trade.orderStatus.avgFillPrice or 0),
                        created_at=datetime.now(timezone.utc) - timedelta(minutes=5),  # Approximate
                        updated_at=datetime.now(timezone.utc),
                        time_in_force=trade.order.tif
                    )
                    return order
            
            raise ValueError(f"Order {order_id} not found")
            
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
            raise ConnectionError("Not connected to Interactive Brokers")
            
        try:
            positions = self.ib.positions()
            return {pos.contract.symbol: float(pos.position) for pos in positions}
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
            raise ConnectionError("Not connected to Interactive Brokers")
            
        try:
            # Request account updates
            account_values = self.ib.accountValues()
            
            # Convert to a more usable format
            balance = {}
            for value in account_values:
                if value.currency == 'BASE':
                    key = value.tag
                else:
                    key = f"{value.tag}_{value.currency}"
                try:
                    balance[key] = float(value.value)
                except (ValueError, TypeError):
                    balance[key] = value.value
            
            return balance
            
        except Exception as e:
            logging.error(f"Failed to get account balance: {str(e)}")
            return {}
    
    def get_historical_data(
        self, 
        symbol: str, 
        interval: str = '1d', 
        start: Optional[datetime] = None, 
        end: Optional[datetime] = None,
        duration: str = '1 Y',
        bar_size: str = '1 day',
        what_to_show: str = 'MIDPOINT',
        use_rth: bool = True
    ) -> pd.DataFrame:
        """
        Get historical market data.
        
        Args:
            symbol: The symbol to get data for
            interval: The interval for the data (1m, 5m, 15m, 1d, etc.)
            start: Start date for the data
            end: End date for the data
            duration: Duration string (e.g., '1 Y' for 1 year)
            bar_size: Bar size (e.g., '1 min', '5 mins', '1 hour', '1 day')
            what_to_show: What to show (MIDPOINT, BID, ASK, etc.)
            use_rth: Use regular trading hours only
            
        Returns:
            pd.DataFrame: DataFrame containing the historical data
        """
        if not self.is_connected():
            raise ConnectionError("Not connected to Interactive Brokers")
            
        try:
            # Get the contract
            contract = self._get_contract(symbol)
            
            # Request historical data
            bars = self.ib.reqHistoricalData(
                contract,
                endDateTime=end,
                durationStr=duration,
                barSizeSetting=bar_size,
                whatToShow=what_to_show,
                useRTH=use_rth,
                formatDate=1,
                keepUpToDate=False
            )
            
            # Convert to DataFrame
            df = util.df(bars)
            
            if not df.empty:
                # Set the index to the date column
                df.set_index('date', inplace=True)
                
                # Rename columns to match standard OHLCV
                df = df.rename(columns={
                    'open': 'Open',
                    'high': 'High',
                    'low': 'Low',
                    'close': 'Close',
                    'volume': 'Volume',
                    'average': 'VWAP',
                    'barCount': 'TradeCount'
                })
            
            return df
            
        except Exception as e:
            logging.error(f"Failed to get historical data for {symbol}: {str(e)}")
            return pd.DataFrame()
    
    def __str__(self) -> str:
        """String representation of the broker."""
        status = "Connected" if self.is_connected() else "Disconnected"
        return f"InteractiveBrokers(status={status}, account={self.account})"
