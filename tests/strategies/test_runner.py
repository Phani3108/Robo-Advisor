"""
Tests for the StrategyRunner class.
"""
import unittest
from unittest.mock import MagicMock, patch, call
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta

from src.strategies.runner import StrategyRunner
from src.strategies.moving_average import MovingAverageCrossover
from src.portfolio.manager import PortfolioManager
from src.risk.manager import RiskManager

class TestStrategyRunner(unittest.TestCase):
    """Test cases for StrategyRunner."""

    def setUp(self):
        """Set up test fixtures before each test method."""
        # Mock configuration
        self.config = {
            'strategy': {
                'name': 'MovingAverageCrossover',
                'params': {
                    'short_window': 10,
                    'long_window': 30
                }
            },
            'trading': {
                'initial_capital': 100000.0,
                'commission': 0.001,  # 0.1% commission
                'slippage': 0.001     # 0.1% slippage
            },
            'risk': {
                'max_position_size': 0.1,  # 10% of portfolio
                'stop_loss': 0.05,        # 5% stop loss
                'take_profit': 0.1        # 10% take profit
            }
        }
        
        # Mock components
        self.mock_portfolio = MagicMock(spec=PortfolioManager)
        self.mock_risk = MagicMock(spec=RiskManager)
        
        # Set up default return values
        self.mock_portfolio.get_cash.return_value = 100000.0
        self.mock_portfolio.get_total_value.return_value = 100000.0
        self.mock_portfolio.get_position.return_value = None
        
        self.components = {
            'portfolio': self.mock_portfolio,
            'risk': self.mock_risk
        }
        
        # Create StrategyRunner instance
        self.runner = StrategyRunner(self.config, self.components)
        
        # Create sample market data
        dates = pd.date_range('2023-01-01', '2023-03-31', freq='B')
        np.random.seed(42)
        prices = np.cumprod(1 + np.random.normal(0.001, 0.01, len(dates))) * 100
        
        self.market_data = pd.DataFrame({
            'open': prices,
            'high': prices * 1.01,
            'low': prices * 0.99,
            'close': prices,
            'volume': np.random.randint(1000, 10000, len(dates))
        }, index=dates)
    
    def test_initialization(self):
        """Test StrategyRunner initialization."""
        self.assertIsInstance(self.runner.strategy, MovingAverageCrossover)
        self.assertEqual(self.runner.initial_capital, 100000.0)
        self.assertEqual(self.runner.commission, 0.001)
        self.assertEqual(self.runner.slippage, 0.001)
    
    def test_initialize_strategy(self):
        """Test strategy initialization."""
        # Test with a different strategy
        config = self.config.copy()
        config['strategy'] = {
            'name': 'MovingAverageCrossover',
            'params': {
                'short_window': 5,
                'long_window': 20
            }
        }
        
        runner = StrategyRunner(config, self.components)
        self.assertEqual(runner.strategy.short_window, 5)
        self.assertEqual(runner.strategy.long_window, 20)
    
    def test_run_backtest(self):
        """Test running a backtest."""
        # Mock the strategy's generate_signals method
        signals = pd.Series(0, index=self.market_data.index)
        signals.iloc[30:] = 1  # Buy signal after warmup period
        signals.iloc[40:45] = -1  # Sell signal
        signals.iloc[50:] = 1  # Buy signal again
        
        self.runner.strategy.generate_signals = MagicMock(return_value=signals)
        
        # Run backtest
        results = self.runner.run_backtest(
            data=self.market_data,
            strategy_name='MovingAverageCrossover',
            initial_cash=100000.0
        )
        
        # Verify results
        self.assertIn('returns', results)
        self.assertIn('trades', results)
        self.assertIn('positions', results)
        
        # Verify portfolio methods were called
        self.mock_portfolio.place_order.assert_called()
        self.mock_portfolio.update_prices.assert_called()
    
    def test_run_paper_trading_cycle(self):
        """Test running a single paper trading cycle."""
        # Mock the strategy's generate_signals method to return a buy signal
        self.runner.strategy.generate_signals = MagicMock(return_value=pd.Series([1], index=[pd.Timestamp('2023-01-03')]))
        
        # Mock market data
        mock_data = pd.DataFrame({
            'open': [100],
            'high': [101],
            'low': [99],
            'close': [100.5],
            'volume': [10000]
        }, index=[pd.Timestamp('2023-01-03')])
        
        # Run paper trading cycle
        self.runner.run_paper_trading_cycle(
            data=mock_data,
            symbol='AAPL',
            current_time=pd.Timestamp('2023-01-03')
        )
        
        # Verify order was placed
        self.mock_portfolio.place_order.assert_called_once()
        args, kwargs = self.mock_portfolio.place_order.call_args
        self.assertEqual(kwargs['symbol'], 'AAPL')
        self.assertEqual(kwargs['side'], 'BUY')
    
    def test_run_live_trading_cycle(self):
        """Test running a single live trading cycle."""
        # Mock the strategy's generate_signals method to return a sell signal
        self.runner.strategy.generate_signals = MagicMock(return_value=pd.Series([-1], index=[pd.Timestamp('2023-01-03')]))
        
        # Mock market data
        mock_data = pd.DataFrame({
            'open': [105],
            'high': [106],
            'low': [104],
            'close': [105.5],
            'volume': [15000]
        }, index=[pd.Timestamp('2023-01-03')])
        
        # Mock position exists
        mock_position = MagicMock()
        mock_position.quantity = 100
        self.mock_portfolio.get_position.return_value = mock_position
        
        # Run live trading cycle
        self.runner.run_live_trading_cycle(
            data=mock_data,
            symbol='AAPL',
            current_time=pd.Timestamp('2023-01-03')
        )
        
        # Verify order was placed to sell
        self.mock_portfolio.place_order.assert_called_once()
        args, kwargs = self.mock_portfolio.place_order.call_args
        self.assertEqual(kwargs['symbol'], 'AAPL')
        self.assertEqual(kwargs['side'], 'SELL')
    
    def test_generate_report(self):
        """Test generating a performance report."""
        # Mock backtest results
        results = {
            'returns': pd.Series([0.01, -0.005, 0.02], 
                              index=pd.date_range('2023-01-01', periods=3)),
            'trades': [
                {'symbol': 'AAPL', 'side': 'BUY', 'quantity': 10, 'price': 100, 'timestamp': '2023-01-01'},
                {'symbol': 'AAPL', 'side': 'SELL', 'quantity': 10, 'price': 105, 'timestamp': '2023-01-03'}
            ],
            'positions': pd.DataFrame({
                'AAPL': [10, 10, 0],
                'CASH': [90000, 90000, 90000 + 10*105]
            }, index=pd.date_range('2023-01-01', periods=3))
        }
        
        # Generate report
        report = self.runner.generate_report(results)
        
        # Verify report contains expected metrics
        self.assertIn('Total Return', report)
        self.assertIn('Annualized Return', report)
        self.assertIn('Sharpe Ratio', report)
        self.assertIn('Max Drawdown', report)
        self.assertIn('Total Trades', report)
        self.assertIn('Win Rate', report)
    
    def test_plot_results(self):
        """Test plotting backtest results."""
        # Mock backtest results
        results = {
            'returns': pd.Series([0.01, -0.005, 0.02], 
                              index=pd.date_range('2023-01-01', periods=3)),
            'trades': [
                {'symbol': 'AAPL', 'side': 'BUY', 'quantity': 10, 'price': 100, 'timestamp': '2023-01-01'},
                {'symbol': 'AAPL', 'side': 'SELL', 'quantity': 10, 'price': 105, 'timestamp': '2023-01-03'}
            ],
            'positions': pd.DataFrame({
                'AAPL': [10, 10, 0],
                'CASH': [90000, 90000, 90000 + 10*105],
                'TOTAL': [91000, 91050, 91050 + 10*5]  # Include TOTAL column
            }, index=pd.date_range('2023-01-01', periods=3))
        }
        
        # Mock matplotlib functions to avoid displaying plots during tests
        with patch('matplotlib.pyplot.show') as mock_show, \
             patch('matplotlib.pyplot.figure') as mock_figure, \
             patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('pandas.DataFrame.plot') as mock_plot:
            
            # Call the method
            self.runner.plot_results(results)
            
            # Verify plots were created
            mock_figure.assert_called()
            mock_subplots.assert_called()
            mock_plot.assert_called()
    
    def test_risk_management_integration(self):
        """Test integration with risk management."""
        # Configure risk manager to reject all trades
        self.mock_risk.validate_order.return_value = (False, 'Risk limit exceeded')
        
        # Mock the strategy's generate_signals method to return a buy signal
        self.runner.strategy.generate_signals = MagicMock(
            return_value=pd.Series([1], index=[pd.Timestamp('2023-01-03')])
        )
        
        # Mock market data
        mock_data = pd.DataFrame({
            'open': [100],
            'high': [101],
            'low': [99],
            'close': [100.5],
            'volume': [10000]
        }, index=[pd.Timestamp('2023-01-03')])
        
        # Run paper trading cycle
        self.runner.run_paper_trading_cycle(
            data=mock_data,
            symbol='AAPL',
            current_time=pd.Timestamp('2023-01-03')
        )
        
        # Verify risk manager was consulted
        self.mock_risk.validate_order.assert_called_once()
        
        # Verify no order was placed due to risk limits
        self.mock_portfolio.place_order.assert_not_called()

if __name__ == "__main__":
    unittest.main()
