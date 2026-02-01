"""
Pytest configuration and fixtures for the test suite.
"""
import os
import sys
import shutil
import tempfile
from pathlib import Path
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch

import pytest
import pandas as pd
import numpy as np

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

# Fixtures

@pytest.fixture(scope="session")
def test_data_dir():
    """Fixture for test data directory."""
    return Path(__file__).parent / "data"

@pytest.fixture
def temp_dir():
    """Create a temporary directory that is cleaned up after the test."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir, ignore_errors=True)

@pytest.fixture
def mock_config():
    """Return a mock configuration dictionary."""
    return {
        'strategy': {
            'name': 'MovingAverageCrossover',
            'params': {
                'short_window': 10,
                'long_window': 30,
                'risk_per_trade': 0.01
            }
        },
        'trading': {
            'initial_capital': 100000.0,
            'commission': 0.001,
            'slippage': 0.001
        },
        'risk': {
            'max_position_size': 0.1,
            'stop_loss': 0.05,
            'take_profit': 0.1
        },
        'data': {
            'cache_dir': '/tmp/robo_advisor/cache',
            'data_sources': {
                'yfinance': {'enabled': True},
                'alpha_vantage': {'enabled': True, 'api_key': 'test_key'},
                'pandas_datareader': {'enabled': True}
            }
        }
    }

@pytest.fixture
def sample_market_data():
    """Generate sample market data for testing."""
    np.random.seed(42)
    dates = pd.date_range('2023-01-01', '2023-03-31', freq='B')
    prices = np.cumprod(1 + np.random.normal(0.0005, 0.01, len(dates))) * 100
    
    return pd.DataFrame({
        'open': prices,
        'high': prices * 1.01,
        'low': prices * 0.99,
        'close': prices,
        'volume': np.random.randint(1000, 10000, len(dates))
    }, index=dates)

@pytest.fixture
def sample_trades():
    """Generate sample trades for testing."""
    return [
        {'symbol': 'AAPL', 'side': 'BUY', 'quantity': 10, 'price': 150.0, 'timestamp': '2023-01-10'},
        {'symbol': 'AAPL', 'side': 'SELL', 'quantity': 5, 'price': 160.0, 'timestamp': '2023-01-20'},
        {'symbol': 'MSFT', 'side': 'BUY', 'quantity': 8, 'price': 250.0, 'timestamp': '2023-01-25'},
        {'symbol': 'GOOGL', 'side': 'BUY', 'quantity': 3, 'price': 95.0, 'timestamp': '2023-02-15'},
        {'symbol': 'MSFT', 'side': 'SELL', 'quantity': 8, 'price': 270.0, 'timestamp': '2023-03-10'}
    ]

@pytest.fixture
def sample_portfolio():
    """Create a sample portfolio for testing."""
    from src.portfolio.manager import PortfolioManager
    from src.risk.manager import RiskManager
    
    # Create a simple risk manager
    risk_config = {
        'max_position_size': 0.1,
        'max_daily_loss': 0.02,
        'stop_loss': 0.05,
        'take_profit': 0.1,
        'max_leverage': 1.0
    }
    risk_manager = RiskManager(risk_config)
    
    # Create portfolio with initial cash
    portfolio = PortfolioManager(initial_cash=100000.0, risk_manager=risk_manager)
    
    return portfolio

# Plugin to add command line options
def pytest_addoption(parser):
    """Add custom command line options."""
    parser.addoption(
        "--run-slow", action="store_true", default=False, help="run slow tests"
    )
    parser.addoption(
        "--run-integration", action="store_true", default=False, help="run integration tests"
    )

# Filter tests based on command line options
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "slow: mark test as slow to run"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )

def pytest_collection_modifyitems(config, items):
    """Modify test collection based on command line options."""
    skip_slow = pytest.mark.skip(reason="need --run-slow option to run")
    skip_integration = pytest.mark.skip(reason="need --run-integration option to run")
    
    for item in items:
        if "slow" in item.keywords and not config.getoption("--run-slow"):
            item.add_marker(skip_slow)
        if "integration" in item.keywords and not config.getoption("--run-integration"):
            item.add_marker(skip_integration)
