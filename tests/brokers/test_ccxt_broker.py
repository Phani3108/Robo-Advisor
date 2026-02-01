"""
Tests for the CCXT broker implementation.
"""
import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta
from src.brokers.ccxt_broker import CCXTBroker
from src.brokers.base import (
    ConnectionError, AuthenticationError, OrderError, BrokerError
)

# Test configuration
TEST_CONFIG = {
    'exchange_id': 'binance',
    'api_key': 'test_api_key',
    'secret': 'test_secret',
    'sandbox': True,
}

# Mock data for testing
MOCK_BALANCE = {
    'free': {'BTC': 1.5, 'USDT': 10000},
    'used': {'BTC': 0.5, 'USDT': 5000},
    'total': {'BTC': 2.0, 'USDT': 15000},
}

MOCK_OHLCV = [
    [1640995200000, 46800.0, 46950.0, 46750.0, 46900.0, 100.5],
    [1641081600000, 46900.0, 47100.0, 46850.0, 47000.0, 95.2],
    [1641168000000, 47000.0, 47250.0, 46950.0, 47200.0, 110.3],
]

MOCK_ORDER = {
    'id': '12345',
    'symbol': 'BTC/USDT',
    'type': 'limit',
    'side': 'buy',
    'price': 47000.0,
    'amount': 0.1,
    'cost': 4700.0,
    'status': 'open',
    'filled': 0.0,
    'remaining': 0.1,
}


@pytest.fixture
def ccxt_broker():
    """Fixture that provides a CCXTBroker instance with a mock exchange."""
    with patch('ccxt.binance') as mock_exchange_class:
        # Create a mock exchange with all necessary methods
        mock_exchange = MagicMock()
        
        # Set up the class to return our mock instance
        mock_exchange_class.return_value = mock_exchange
        
        # Setup mock methods with proper return values
        mock_exchange.load_markets.return_value = None
        mock_exchange.fetch_balance.return_value = MOCK_BALANCE
        mock_exchange.fetch_ohlcv.return_value = MOCK_OHLCV
        mock_exchange.create_order.return_value = MOCK_ORDER
        mock_exchange.cancel_order.return_value = {**MOCK_ORDER, 'status': 'canceled'}
        mock_exchange.fetch_order.return_value = MOCK_ORDER
        mock_exchange.fetch_open_orders.return_value = [MOCK_ORDER]
        mock_exchange.fetch_my_trades.return_value = []
        
        # Set up the set_sandbox_mode method
        mock_exchange.set_sandbox_mode = MagicMock()
        
        # Create the broker instance
        broker = CCXTBroker(TEST_CONFIG)
        
        # Store the mock exchange class for assertions
        broker._mock_exchange_class = mock_exchange_class
        
        yield broker, mock_exchange
        
        # Cleanup
        if hasattr(broker, 'connected') and broker.connected:
            broker.disconnect()


def test_ccxt_broker_initialization():
    """Test CCXTBroker initialization."""
    broker = CCXTBroker(TEST_CONFIG)
    assert broker.config == TEST_CONFIG
    assert broker.connected is False
    assert broker.exchange is None


def test_connect_success(ccxt_broker):
    """Test successful connection to exchange."""
    broker, mock_exchange = ccxt_broker
    
    # Test connection
    result = broker.connect()
    assert result is True
    assert broker.connected is True
    assert broker.exchange is not None
    
    # Verify exchange was initialized with correct parameters
    mock_exchange_class = broker._mock_exchange_class
    mock_exchange_class.assert_called_once()
    
    # Get the call arguments for the exchange constructor
    # The arguments are passed as a dictionary to the constructor
    # We need to get the first positional argument (index 0) which is the config dict
    call_args = mock_exchange_class.call_args[0][0]
    
    # Verify the config values
    assert call_args['apiKey'] == 'test_api_key'
    assert call_args['secret'] == 'test_secret'
    assert 'password' not in call_args or call_args.get('password') is None
    assert call_args.get('enableRateLimit', False) is True
    
    # Verify sandbox mode was set
    mock_exchange.set_sandbox_mode.assert_called_once_with(True)
    
    # Verify markets were loaded
    mock_exchange.load_markets.assert_called_once()


def test_connect_authentication_error():
    """Test connection with authentication error."""
    with patch('ccxt.binance') as mock_exchange_class:
        # Create a mock exchange that raises an authentication error
        mock_exchange = MagicMock()
        mock_exchange_class.return_value = mock_exchange
        
        # Make load_markets raise an authentication error
        from ccxt import AuthenticationError as CcxtAuthenticationError
        mock_exchange.load_markets.side_effect = CcxtAuthenticationError('Invalid API key')
        
        # Create the broker
        broker = CCXTBroker(TEST_CONFIG)
        
        # Test that AuthenticationError is raised
        with pytest.raises(AuthenticationError):
            broker.connect()
        
        # Verify the broker is not connected
        assert broker.connected is False
        
        # Verify load_markets was called
        mock_exchange.load_markets.assert_called_once()


def test_disconnect(ccxt_broker):
    """Test disconnecting from exchange."""
    broker, _ = ccxt_broker
    broker.connect()
    
    assert broker.disconnect() is True
    assert broker.connected is False
    assert broker.exchange is None


def test_get_account_info(ccxt_broker):
    """Test getting account information."""
    broker, mock_exchange = ccxt_broker
    broker.connect()
    
    # Test getting account info
    account_info = broker.get_account_info()
    
    # Verify the exchange method was called
    mock_exchange.fetch_balance.assert_called_once()
    
    # Verify the returned data structure
    assert 'total_balance' in account_info
    assert 'free_balance' in account_info
    assert 'used_balance' in account_info
    assert 'timestamp' in account_info
    
    # Verify the data was processed correctly
    assert account_info['total_balance'] == MOCK_BALANCE['total']
    assert account_info['free_balance'] == MOCK_BALANCE['free']
    assert account_info['used_balance'] == MOCK_BALANCE['used']


def test_get_positions(ccxt_broker):
    """Test getting current positions."""
    broker, mock_exchange = ccxt_broker
    broker.connect()
    
    # Test getting positions
    positions = broker.get_positions()
    
    # Verify the exchange method was called
    mock_exchange.fetch_balance.assert_called_once()
    
    # Verify the returned data structure
    assert isinstance(positions, list)
    assert len(positions) == 2  # BTC and USDT in the mock balance
    
    # Verify position data
    btc_position = next(p for p in positions if p['symbol'] == 'BTC')
    assert btc_position['amount'] == 2.0  # Total BTC
    assert btc_position['value'] == 1.5    # Free BTC


def test_get_historical_data(ccxt_broker):
    """Test getting historical market data."""
    broker, mock_exchange = ccxt_broker
    broker.connect()
    
    # Test parameters
    symbol = 'BTC/USDT'
    interval = '1d'
    start_date = '2022-01-01'
    end_date = '2022-01-03'
    
    # Test getting historical data
    df = broker.get_historical_data(
        symbol=symbol,
        interval=interval,
        start_date=start_date,
        end_date=end_date
    )
    
    # Verify the exchange method was called with correct parameters
    mock_exchange.fetch_ohlcv.assert_called_once()
    
    # Verify the returned data structure
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 3  # 3 rows in the mock data
    assert all(col in df.columns for col in ['open', 'high', 'low', 'close', 'volume'])
    
    # Verify the index is a datetime
    assert hasattr(df.index, 'tz')


def test_place_order(ccxt_broker):
    """Test placing an order."""
    broker, mock_exchange = ccxt_broker
    broker.connect()
    
    # Test parameters
    symbol = 'BTC/USDT'
    order_type = 'limit'
    side = 'buy'
    amount = 0.1
    price = 47000.0
    
    # Test placing an order
    order = broker.place_order(
        symbol=symbol,
        order_type=order_type,
        side=side,
        amount=amount,
        price=price
    )
    
    # Verify the exchange method was called with correct parameters
    mock_exchange.create_order.assert_called_once_with(
        symbol=symbol,
        type=order_type,
        side=side,
        amount=amount,
        price=price,
        params={}
    )
    
    # Verify the returned order data
    assert order['id'] == '12345'
    assert order['symbol'] == 'BTC/USDT'
    assert order['status'] == 'open'


def test_cancel_order(ccxt_broker):
    """Test canceling an order."""
    broker, mock_exchange = ccxt_broker
    broker.connect()
    
    # Test parameters
    order_id = '12345'
    symbol = 'BTC/USDT'
    
    # Test canceling an order
    result = broker.cancel_order(order_id=order_id, symbol=symbol)
    
    # Verify the exchange method was called with correct parameters
    mock_exchange.cancel_order.assert_called_once_with(order_id, symbol)
    
    # Verify the result
    assert result is True


def test_get_order_status(ccxt_broker):
    """Test getting order status."""
    broker, mock_exchange = ccxt_broker
    broker.connect()
    
    # Test parameters
    order_id = '12345'
    symbol = 'BTC/USDT'
    
    # Test getting order status
    order = broker.get_order_status(order_id=order_id, symbol=symbol)
    
    # Verify the exchange method was called with correct parameters
    mock_exchange.fetch_order.assert_called_once_with(order_id, symbol)
    
    # Verify the returned order data
    assert order['id'] == '12345'
    assert order['symbol'] == 'BTC/USDT'


def test_connection_error_when_not_connected(ccxt_broker):
    """Test that methods raise ConnectionError when not connected."""
    broker, _ = ccxt_broker
    
    # Test methods that require connection
    with pytest.raises(ConnectionError):
        broker.get_account_info()
    
    with pytest.raises(ConnectionError):
        broker.get_positions()
    
    with pytest.raises(ConnectionError):
        broker.get_historical_data('BTC/USDT', '1d')
    
    with pytest.raises(ConnectionError):
        broker.place_order('BTC/USDT', 'limit', 'buy', 0.1, 47000)
    
    with pytest.raises(ConnectionError):
        broker.cancel_order('12345', 'BTC/USDT')
    
    with pytest.raises(ConnectionError):
        broker.get_order_status('12345', 'BTC/USDT')
