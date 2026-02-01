"""
Tests for the BrokerManager class.
"""
import unittest
from unittest.mock import MagicMock, patch, call
from datetime import datetime, timezone, timedelta
import pandas as pd
import numpy as np

from src.brokers.manager import BrokerManager
from src.brokers import Order, OrderSide, OrderType, OrderStatus

class TestBrokerManager(unittest.TestCase):
    """Test cases for BrokerManager."""

    def setUp(self):
        """Set up test fixtures before each test method."""
        # Mock configuration
        self.config = {
            'brokers': {
                'zerodha': {
                    'enabled': True,
                    'api_key': 'test_zerodha_key',
                    'api_secret': 'test_zerodha_secret',
                    'access_token': 'test_access_token'
                },
                'pocketbits': {
                    'enabled': True,
                    'api_key': 'test_pocketbits_key',
                    'api_secret': 'test_pocketbits_secret'
                }
            },
            'default_broker': 'zerodha'
        }
        
        # Create BrokerManager instance
        self.broker_manager = BrokerManager(self.config)
        
        # Mock broker instances
        self.mock_zerodha = MagicMock()
        self.mock_pocketbits = MagicMock()
        
        # Configure mock brokers
        self.broker_manager.brokers = {
            'zerodha': self.mock_zerodha,
            'pocketbits': self.mock_pocketbits
        }
        
        # Common test data
        self.symbol = 'AAPL'
        self.quantity = 10
        self.price = 150.0
        self.order_id = 'test_order_123'
    
    def test_initialization(self):
        """Test BrokerManager initialization."""
        self.assertEqual(self.broker_manager.default_broker, 'zerodha')
        self.assertIn('zerodha', self.broker_manager.brokers)
        self.assertIn('pocketbits', self.broker_manager.brokers)
    
    def test_connect_all(self):
        """Test connecting to all enabled brokers."""
        # Configure mock connections
        self.mock_zerodha.connect.return_value = True
        self.mock_pocketbits.connect.return_value = True
        
        # Connect to all brokers
        result = self.broker_manager.connect_all()
        
        # Verify connections
        self.assertTrue(result)
        self.mock_zerodha.connect.assert_called_once()
        self.mock_pocketbits.connect.assert_called_once()
    
    def test_connect_all_with_failure(self):
        """Test connecting when one broker fails to connect."""
        # Configure mock connections with one failure
        self.mock_zerodha.connect.return_value = False  # Connection failed
        self.mock_pocketbits.connect.return_value = True
        
        # Connect to all brokers
        result = self.broker_manager.connect_all()
        
        # Verify connections
        self.assertFalse(result)  # Should return False if any broker fails
        self.mock_zerodha.connect.assert_called_once()
        self.mock_pocketbits.connect.assert_called_once()
    
    def test_place_order_default_broker(self):
        """Test placing an order with the default broker."""
        # Create test order
        order = Order(
            symbol=self.symbol,
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            quantity=self.quantity,
            price=self.price
        )
        
        # Configure mock response
        mock_order = MagicMock()
        mock_order.order_id = self.order_id
        mock_order.status = OrderStatus.FILLED
        self.mock_zerodha.place_order.return_value = mock_order
        
        # Place order
        result = self.broker_manager.place_order(order)
        
        # Verify order was placed with default broker
        self.assertEqual(result.order_id, self.order_id)
        self.assertEqual(result.status, OrderStatus.FILLED)
        self.mock_zerodha.place_order.assert_called_once_with(order)
    
    def test_place_order_specific_broker(self):
        """Test placing an order with a specific broker."""
        # Create test order
        order = Order(
            symbol='BTC-INR',  # Cryptocurrency pair for Pocketbits
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            quantity=0.1,  # 0.1 BTC
            price=3000000.0  # 30 Lakh INR per BTC
        )
        
        # Configure mock response
        mock_order = MagicMock()
        mock_order.order_id = 'crypto_order_123'
        mock_order.status = OrderStatus.FILLED
        self.mock_pocketbits.place_order.return_value = mock_order
        
        # Place order with specific broker
        result = self.broker_manager.place_order(order, broker_name='pocketbits')
        
        # Verify order was placed with Pocketbits
        self.assertEqual(result.order_id, 'crypto_order_123')
        self.assertEqual(result.status, OrderStatus.FILLED)
        self.mock_pocketbits.place_order.assert_called_once_with(order)
    
    def test_cancel_order(self):
        """Test canceling an order."""
        # Configure mock response
        self.mock_zerodha.cancel_order.return_value = True
        
        # Cancel order
        result = self.broker_manager.cancel_order(self.order_id, 'zerodha')
        
        # Verify order was canceled
        self.assertTrue(result)
        self.mock_zerodha.cancel_order.assert_called_once_with(self.order_id)
    
    def test_get_order_status(self):
        """Test getting order status."""
        # Create mock order
        mock_order = MagicMock()
        mock_order.order_id = self.order_id
        mock_order.status = OrderStatus.FILLED
        mock_order.filled_quantity = self.quantity
        mock_order.avg_fill_price = self.price
        
        # Configure mock response
        self.mock_zerodha.get_order_status.return_value = mock_order
        
        # Get order status
        order = self.broker_manager.get_order_status(self.order_id, 'zerodha')
        
        # Verify order status
        self.assertEqual(order.order_id, self.order_id)
        self.assertEqual(order.status, OrderStatus.FILLED)
        self.assertEqual(order.filled_quantity, self.quantity)
        self.assertEqual(order.avg_fill_price, self.price)
        self.mock_zerodha.get_order_status.assert_called_once_with(self.order_id)
    
    def test_get_positions(self):
        """Test getting positions."""
        # Configure mock positions
        mock_positions = {
            'AAPL': 10,
            'MSFT': 5
        }
        self.mock_zerodha.get_positions.return_value = mock_positions
        
        # Get positions
        positions = self.broker_manager.get_positions('zerodha')
        
        # Verify positions
        self.assertEqual(positions, mock_positions)
        self.mock_zerodha.get_positions.assert_called_once()
    
    def test_get_account_balance(self):
        """Test getting account balance."""
        # Configure mock balance
        mock_balance = {
            'cash': 50000.0,
            'equity': 55000.0,
            'buying_power': 100000.0
        }
        self.mock_zerodha.get_account_balance.return_value = mock_balance
        
        # Get account balance
        balance = self.broker_manager.get_account_balance('zerodha')
        
        # Verify balance
        self.assertEqual(balance, mock_balance)
        self.mock_zerodha.get_account_balance.assert_called_once()
    
    def test_get_historical_data(self):
        """Test getting historical market data."""
        # Create test data
        start_date = datetime(2023, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(2023, 1, 31, tzinfo=timezone.utc)
        
        # Create a mock DataFrame
        mock_df = MagicMock(spec=pd.DataFrame)
        
        # Configure mock response
        self.mock_zerodha.get_historical_data.return_value = mock_df
        
        # Get historical data
        result = self.broker_manager.get_historical_data(
            symbol=self.symbol,
            interval='1d',
            start_date=start_date,
            end_date=end_date,
            broker_name='zerodha'
        )
        
        # Verify data
        self.assertIs(result, mock_df)  # Check if the returned object is our mock
        self.mock_zerodha.get_historical_data.assert_called_once_with(
            symbol=self.symbol,
            interval='1d',
            start_date=start_date,
            end_date=end_date
        )
    
    def test_disconnect_all(self):
        """Test disconnecting from all brokers."""
        # Disconnect from all brokers
        self.broker_manager.disconnect_all()
        
        # Verify disconnections
        self.mock_zerodha.disconnect.assert_called_once()
        self.mock_pocketbits.disconnect.assert_called_once()

if __name__ == "__main__":
    unittest.main()
