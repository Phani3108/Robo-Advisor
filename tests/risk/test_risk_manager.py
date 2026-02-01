"""
Tests for the RiskManager class.
"""
import unittest
from datetime import datetime, timezone
from decimal import Decimal
import pandas as pd
import numpy as np
from unittest.mock import MagicMock, patch

from src.risk.manager import RiskManager
from src.portfolio.manager import PortfolioManager
from src.portfolio.position import Position

class TestRiskManager(unittest.TestCase):
    """Test cases for RiskManager."""

    def setUp(self):
        """Set up test fixtures before each test method."""
        # Default configuration
        self.config = {
            'max_position_size': 0.1,  # 10% of portfolio
            'max_sector_exposure': 0.3,  # 30% per sector
            'stop_loss': 0.05,  # 5% stop loss
            'take_profit': 0.1,  # 10% take profit
            'max_daily_loss': 0.02,  # 2% max daily loss
            'max_leverage': 2.0,  # 2x leverage max
            'blacklist': ['PENNY_STOCK', 'OTC']
        }
        
        # Create a portfolio with some initial cash
        self.portfolio = PortfolioManager(initial_cash=100000.0)
        self.risk_manager = RiskManager(self.config)
        
        # Mock market data
        self.market_data = {
            'AAPL': {
                'price': 150.0,
                'sector': 'Technology',
                'market_cap': 2.5e12  # $2.5T
            },
            'MSFT': {
                'price': 300.0,
                'sector': 'Technology',
                'market_cap': 2.0e12  # $2.0T
            },
            'JNJ': {
                'price': 160.0,
                'sector': 'Healthcare',
                'market_cap': 400e9  # $400B
            }
        }
    
    def test_initialization(self):
        """Test risk manager initialization."""
        self.assertEqual(self.risk_manager.max_position_size, 0.1)
        self.assertEqual(self.risk_manager.max_sector_exposure, 0.3)
        self.assertEqual(self.risk_manager.stop_loss, 0.05)
        self.assertEqual(self.risk_manager.take_profit, 0.1)
        self.assertEqual(self.risk_manager.max_daily_loss, 0.02)
        self.assertEqual(self.risk_manager.max_leverage, 2.0)
        self.assertIn('PENNY_STOCK', self.risk_manager.blacklist)
    
    def test_validate_order_within_limits(self):
        """Test order validation within risk limits."""
        # Test a valid order (buying $5,000 of AAPL in a $100k portfolio)
        is_valid, reason = self.risk_manager.validate_order(
            portfolio=self.portfolio,
            symbol='AAPL',
            quantity=33,  # ~$5,000 worth
            price=150.0,
            side='BUY'
        )
        self.assertTrue(is_valid)
        self.assertEqual(reason, "")
    
    def test_validate_order_exceeds_position_size(self):
        """Test order validation that exceeds max position size."""
        # Try to buy $20,000 of AAPL (20% of portfolio, limit is 10%)
        is_valid, reason = self.risk_manager.validate_order(
            portfolio=self.portfolio,
            symbol='AAPL',
            quantity=133,  # ~$20,000 worth
            price=150.0,
            side='BUY'
        )
        self.assertFalse(is_valid)
        self.assertIn("exceeds maximum position size", reason.lower())
    
    def test_validate_order_sector_exposure(self):
        """Test order validation for sector exposure limits."""
        # First, buy some MSFT (Technology sector)
        self.portfolio.place_order(
            symbol='MSFT',
            order_type='MARKET',
            side='BUY',
            quantity=100,  # $30,000 position (30% of portfolio)
            price=300.0,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Now try to buy AAPL (same sector) - should be rejected due to sector exposure
        is_valid, reason = self.risk_manager.validate_order(
            portfolio=self.portfolio,
            symbol='AAPL',
            quantity=67,  # ~$10,000 worth
            price=150.0,
            side='BUY'
        )
        self.assertFalse(is_valid)
        self.assertIn("sector exposure", reason.lower())
    
    def test_validate_stop_loss(self):
        """Test stop loss validation."""
        # Buy some AAPL
        self.portfolio.place_order(
            symbol='AAPL',
            order_type='MARKET',
            side='BUY',
            quantity=66,  # ~$10,000 position
            price=150.0,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Update price to trigger stop loss (5% drop)
        self.portfolio.update_prices({'AAPL': 142.5})  # 5% drop
        
        # Check if stop loss is triggered
        actions = self.risk_manager.check_risk_limits(self.portfolio, {'AAPL': 142.5})
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0]['action'], 'SELL')
        self.assertEqual(actions[0]['symbol'], 'AAPL')
        self.assertEqual(actions[0]['reason'], 'Stop loss triggered at 5.0%')
    
    def test_validate_take_profit(self):
        """Test take profit validation."""
        # Buy some AAPL
        self.portfolio.place_order(
            symbol='AAPL',
            order_type='MARKET',
            side='BUY',
            quantity=66,  # ~$10,000 position
            price=150.0,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Update price to trigger take profit (10% gain)
        self.portfolio.update_prices({'AAPL': 165.0})  # 10% gain
        
        # Check if take profit is triggered
        actions = self.risk_manager.check_risk_limits(self.portfolio, {'AAPL': 165.0})
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0]['action'], 'SELL')
        self.assertEqual(actions[0]['symbol'], 'AAPL')
        self.assertEqual(actions[0]['reason'], 'Take profit target reached at 10.0%')
    
    def test_blacklist_validation(self):
        """Test blacklist validation."""
        # Try to buy a blacklisted security
        is_valid, reason = self.risk_manager.validate_order(
            portfolio=self.portfolio,
            symbol='PENNY_STOCK',
            quantity=1000,
            price=0.5,
            side='BUY'
        )
        self.assertFalse(is_valid)
        self.assertIn("blacklisted", reason.lower())
    
    def test_leverage_validation(self):
        """Test leverage validation."""
        # Try to open a position that would exceed max leverage
        # With $100k portfolio and 2x leverage, we can have up to $200k in positions
        
        # First, buy $150k worth of AAPL (1.5x leverage)
        self.portfolio.place_order(
            symbol='AAPL',
            order_type='MARKET',
            side='BUY',
            quantity=1000,  # $150,000 position
            price=150.0,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Now try to buy $100k more of MSFT (would be 2.5x leverage)
        is_valid, reason = self.risk_manager.validate_order(
            portfolio=self.portfolio,
            symbol='MSFT',
            quantity=333,  # ~$100,000 position
            price=300.0,
            side='BUY'
        )
        self.assertFalse(is_valid)
        self.assertIn("leverage", reason.lower())
    
    def test_daily_loss_limit(self):
        """Test daily loss limit validation."""
        # Buy some AAPL
        self.portfolio.place_order(
            symbol='AAPL',
            order_type='MARKET',
            side='BUY',
            quantity=666,  # ~$100,000 position
            price=150.0,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Simulate a 3% drop in value ($3,000 loss, which is 3% of portfolio)
        # This exceeds the 2% daily loss limit
        self.portfolio.update_prices({'AAPL': 145.5})  # 3% drop
        
        # Check if daily loss limit is triggered
        actions = self.risk_manager.check_risk_limits(
            self.portfolio, 
            {'AAPL': 145.5},
            previous_day_portfolio_value=100000.0  # Starting value
        )
        
        # Should recommend closing all positions
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0]['action'], 'SELL')
        self.assertEqual(actions[0]['symbol'], 'AAPL')
        self.assertIn("daily loss", actions[0]['reason'].lower())

if __name__ == "__main__":
    unittest.main()
