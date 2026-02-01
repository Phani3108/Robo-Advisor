"""
Tests for the PortfolioManager class.
"""
import unittest
from datetime import datetime, timezone
from decimal import Decimal
import pandas as pd
import numpy as np
from unittest.mock import MagicMock, patch

from src.portfolio.manager import PortfolioManager
from src.portfolio.position import Position
from src.portfolio.transaction import Transaction, TransactionType, TransactionStatus
from src.risk.manager import RiskManager

class TestPortfolioManager(unittest.TestCase):
    """Test cases for PortfolioManager."""

    def setUp(self):
        """Set up test fixtures before each test method."""
        self.initial_cash = 100000.0
        self.risk_manager = MagicMock(spec=RiskManager)
        self.portfolio = PortfolioManager(
            initial_cash=self.initial_cash,
            risk_manager=self.risk_manager,
            account_id="test_account"
        )
        
        # Mock transaction timestamp
        self.test_time = datetime(2023, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        
        # Mock risk manager methods
        self.risk_manager.validate_order.return_value = True
        self.risk_manager.calculate_position_size.return_value = 10

    def test_initialization(self):
        """Test portfolio initialization."""
        self.assertEqual(self.portfolio.cash, self.initial_cash)
        self.assertEqual(self.portfolio.initial_cash, self.initial_cash)
        self.assertEqual(len(self.portfolio.positions), 0)
        self.assertEqual(len(self.portfolio.transactions), 0)
        self.assertEqual(self.portfolio.account_id, "test_account")
        self.assertEqual(self.portfolio.base_currency, "USD")

    def test_buy_order(self):
        """Test buying a position."""
        symbol = "AAPL"
        quantity = 10
        price = 150.0
        
        # Execute buy order
        transaction = self.portfolio.place_order(
            symbol=symbol,
            order_type="MARKET",
            side="BUY",
            quantity=quantity,
            price=price,
            timestamp=self.test_time
        )
        
        # Verify transaction
        self.assertEqual(transaction.symbol, symbol)
        self.assertEqual(transaction.quantity, quantity)
        self.assertEqual(transaction.price, price)
        self.assertEqual(transaction.transaction_type, TransactionType.TRADE)
        self.assertEqual(transaction.status, TransactionStatus.FILLED)
        
        # Verify position
        self.assertIn(symbol, self.portfolio.positions)
        position = self.portfolio.positions[symbol]
        self.assertEqual(position.symbol, symbol)
        self.assertEqual(position.quantity, quantity)
        self.assertEqual(position.avg_price, price)
        
        # Verify cash balance
        expected_cash = self.initial_cash - (quantity * price)
        self.assertEqual(self.portfolio.cash, expected_cash)
        
        # Verify transaction was added to history
        self.assertEqual(len(self.portfolio.transactions), 1)
        self.assertEqual(self.portfolio.transactions[0].id, transaction.id)

    def test_sell_order(self):
        """Test selling a position."""
        symbol = "MSFT"
        buy_quantity = 20
        sell_quantity = 10
        buy_price = 250.0
        sell_price = 300.0
        
        # First buy some shares
        self.portfolio.place_order(
            symbol=symbol,
            order_type="MARKET",
            side="BUY",
            quantity=buy_quantity,
            price=buy_price,
            timestamp=self.test_time
        )
        
        # Now sell half the position
        transaction = self.portfolio.place_order(
            symbol=symbol,
            order_type="LIMIT",
            side="SELL",
            quantity=sell_quantity,
            price=sell_price,
            timestamp=self.test_time
        )
        
        # Verify transaction
        self.assertEqual(transaction.symbol, symbol)
        self.assertEqual(transaction.quantity, sell_quantity)
        self.assertEqual(transaction.price, sell_price)
        self.assertEqual(transaction.transaction_type, TransactionType.TRADE)
        self.assertEqual(transaction.status, TransactionStatus.FILLED)
        
        # Verify position was updated
        position = self.portfolio.positions[symbol]
        self.assertEqual(position.quantity, buy_quantity - sell_quantity)
        self.assertEqual(position.avg_price, buy_price)  # Avg price shouldn't change
        
        # Verify cash balance
        expected_cash = (self.initial_cash - (buy_quantity * buy_price) + 
                        (sell_quantity * sell_price))
        self.assertAlmostEqual(self.portfolio.cash, expected_cash)

    def test_insufficient_funds(self):
        """Test placing an order with insufficient funds."""
        symbol = "GOOGL"
        quantity = 1000  # Too many shares
        price = 2500.0  # Very high price
        
        with self.assertRaises(ValueError):
            self.portfolio.place_order(
                symbol=symbol,
                order_type="MARKET",
                side="BUY",
                quantity=quantity,
                price=price,
                timestamp=self.test_time
            )
        
        # Verify no position was created
        self.assertNotIn(symbol, self.portfolio.positions)
        # Verify no transactions were recorded
        self.assertEqual(len(self.portfolio.transactions), 0)
        # Verify cash balance is unchanged
        self.assertEqual(self.portfolio.cash, self.initial_cash)

    def test_update_prices(self):
        """Test updating position prices."""
        symbol = "AMZN"
        quantity = 5
        buy_price = 3000.0
        new_price = 3200.0
        
        # Buy some shares
        self.portfolio.place_order(
            symbol=symbol,
            order_type="MARKET",
            side="BUY",
            quantity=quantity,
            price=buy_price,
            timestamp=self.test_time
        )
        
        # Update prices
        self.portfolio.update_prices({symbol: new_price})
        
        # Verify position values were updated
        position = self.portfolio.positions[symbol]
        self.assertEqual(position.market_price, new_price)
        self.assertEqual(position.market_value, quantity * new_price)
        self.assertEqual(position.unrealized_pnl, (new_price - buy_price) * quantity)
        
        # Verify portfolio values
        portfolio_value = self.portfolio.get_portfolio_value()
        expected_value = self.portfolio.cash + (quantity * new_price)
        self.assertEqual(portfolio_value, expected_value)

    def test_portfolio_metrics(self):
        """Test portfolio performance metrics."""
        # Initial investment
        self.assertEqual(self.portfolio.get_portfolio_value(), self.initial_cash)
        self.assertEqual(self.portfolio.get_cash_balance(), self.initial_cash)
        
        # Buy some shares
        symbol = "TSLA"
        quantity = 10
        price = 800.0
        
        self.portfolio.place_order(
            symbol=symbol,
            order_type="MARKET",
            side="BUY",
            quantity=quantity,
            price=price,
            timestamp=self.test_time
        )
        
        # Update price
        new_price = 850.0
        self.portfolio.update_prices({symbol: new_price})
        
        # Verify metrics
        self.assertEqual(self.portfolio.get_portfolio_value(), 
                        self.initial_cash - (quantity * price) + (quantity * new_price))
        
        # Test performance metrics
        performance = self.portfolio.get_performance()
        self.assertIn("total_return", performance)
        self.assertIn("daily_returns", performance)
        self.assertIn("sharpe_ratio", performance)
        self.assertIn("max_drawdown", performance)
        
        # Test position metrics
        position_metrics = self.portfolio.get_position_metrics()
        self.assertIn(symbol, position_metrics)
        self.assertEqual(position_metrics[symbol]["symbol"], symbol)
        self.assertEqual(position_metrics[symbol]["quantity"], quantity)
        self.assertEqual(position_metrics[symbol]["market_value"], quantity * new_price)

    def test_risk_management_integration(self):
        """Test integration with RiskManager."""
        symbol = "NVDA"
        quantity = 5
        price = 200.0
        
        # Configure risk manager mock
        self.risk_manager.validate_order.return_value = False
        self.risk_manager.get_rejection_reason.return_value = "Risk limit exceeded"
        
        # This order should be rejected by risk manager
        with self.assertRaises(ValueError) as context:
            self.portfolio.place_order(
                symbol=symbol,
                order_type="MARKET",
                side="BUY",
                quantity=quantity,
                price=price,
                timestamp=self.test_time
            )
        
        self.assertIn("Risk limit exceeded", str(context.exception))
        
        # Verify no position was created
        self.assertNotIn(symbol, self.portfolio.positions)
        
        # Now allow the trade
        self.risk_manager.validate_order.return_value = True
        
        # This should succeed
        transaction = self.portfolio.place_order(
            symbol=symbol,
            order_type="MARKET",
            side="BUY",
            quantity=quantity,
            price=price,
            timestamp=self.test_time
        )
        
        self.assertEqual(transaction.status, TransactionStatus.FILLED)
        self.assertIn(symbol, self.portfolio.positions)

    def test_portfolio_serialization(self):
        """Test portfolio serialization to/from dictionary."""
        # Create a portfolio with some positions
        symbols = ["AAPL", "MSFT", "GOOGL"]
        quantities = [10, 5, 3]
        prices = [150.0, 250.0, 2800.0]
        
        for symbol, quantity, price in zip(symbols, quantities, prices):
            self.portfolio.place_order(
                symbol=symbol,
                order_type="MARKET",
                side="BUY",
                quantity=quantity,
                price=price,
                timestamp=self.test_time
            )
        
        # Serialize to dict
        portfolio_dict = self.portfolio.to_dict()
        
        # Create new portfolio from dict
        new_portfolio = PortfolioManager.from_dict(portfolio_dict)
        
        # Verify they match
        self.assertEqual(self.portfolio.cash, new_portfolio.cash)
        self.assertEqual(len(self.portfolio.positions), len(new_portfolio.positions))
        
        for symbol, position in self.portfolio.positions.items():
            self.assertIn(symbol, new_portfolio.positions)
            new_position = new_portfolio.positions[symbol]
            self.assertEqual(position.symbol, new_position.symbol)
            self.assertEqual(position.quantity, new_position.quantity)
            self.assertEqual(position.avg_price, new_position.avg_price)
        
        # Verify transactions
        self.assertEqual(len(self.portfolio.transactions), len(new_portfolio.transactions))
        for t1, t2 in zip(self.portfolio.transactions, new_portfolio.transactions):
            self.assertEqual(t1.id, t2.id)
            self.assertEqual(t1.symbol, t2.symbol)
            self.assertEqual(t1.quantity, t2.quantity)
            self.assertEqual(t1.price, t2.price)

if __name__ == "__main__":
    unittest.main()
