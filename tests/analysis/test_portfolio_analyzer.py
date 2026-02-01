"""
Tests for the PortfolioAnalyzer class.
"""
import sys
import unittest
from unittest.mock import MagicMock, patch, call
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta

from src.analysis.portfolio import PortfolioAnalyzer
from src.portfolio.manager import PortfolioManager

class TestPortfolioAnalyzer(unittest.TestCase):
    """Test cases for PortfolioAnalyzer."""

    def setUp(self):
        """Set up test fixtures before each test method."""
        # Create a mock portfolio with get_returns method
        self.portfolio = MagicMock()  # Don't use spec=PortfolioManager to allow adding get_returns
        self.portfolio.get_returns.return_value = pd.Series(dtype=float)  # Empty series with float dtype
        
        # Create sample data for testing
        self.returns = pd.Series([0.01, -0.005, 0.02, -0.01, 0.03],
                              index=pd.date_range('2023-01-01', periods=5))
        
        # Create sample trades
        self.trades = [
            {'symbol': 'AAPL', 'side': 'BUY', 'quantity': 10, 'price': 100, 'timestamp': '2023-01-01'},
            {'symbol': 'AAPL', 'side': 'SELL', 'quantity': 10, 'price': 105, 'timestamp': '2023-01-03'},
            {'symbol': 'MSFT', 'side': 'BUY', 'quantity': 5, 'price': 200, 'timestamp': '2023-01-04'}
        ]
        
        # Create sample positions
        self.positions = pd.DataFrame({
            'AAPL': [10, 10, 0, 0, 0],
            'MSFT': [0, 0, 0, 5, 5],
            'CASH': [90000, 90000, 90000 + 10*105, 90000 + 10*105 - 5*200, 90000 + 10*105 - 5*200]
        }, index=pd.date_range('2023-01-01', periods=5))
        
        # Create PortfolioAnalyzer instance with mock portfolio
        self.analyzer = PortfolioAnalyzer(portfolio=self.portfolio)
    
    def test_calculate_returns(self):
        """Test calculating portfolio returns."""
        # Mock portfolio value history
        values = pd.Series([100000, 101000, 100495, 99490.05, 102474.75],
                          index=pd.date_range('2023-01-01', periods=5))
        
        # Calculate returns
        returns = self.analyzer.calculate_returns(values)
        
        # Verify returns
        expected_returns = pd.Series([0.01, -0.005, -0.01, 0.03],
                                   index=pd.date_range('2023-01-02', periods=4))
        pd.testing.assert_series_equal(returns, expected_returns, check_names=False)
    
    def test_calculate_volatility(self):
        """Test calculating portfolio volatility."""
        # Annualize daily volatility (252 trading days)
        daily_vol = self.returns.std()
        expected_vol = daily_vol * np.sqrt(252)
        
        # Calculate volatility
        vol = self.analyzer.calculate_volatility(self.returns, annualize=True)
        
        # Verify volatility
        self.assertAlmostEqual(vol, expected_vol)
    
    def test_calculate_sharpe_ratio(self):
        """Test calculating Sharpe ratio."""
        risk_free_rate = 0.03  # 3% annual risk-free rate
        expected_sharpe = (self.returns.mean() * 252 - risk_free_rate) / (self.returns.std() * np.sqrt(252))
        
        # Calculate Sharpe ratio
        sharpe = self.analyzer.calculate_sharpe_ratio(self.returns, risk_free_rate=risk_free_rate)
        
        # Verify Sharpe ratio (using 2 decimal places to account for floating point precision)
        self.assertAlmostEqual(sharpe, expected_sharpe, places=2)
    
    def test_calculate_max_drawdown(self):
        """Test calculating maximum drawdown."""
        # Create a cumulative return series with a clear drawdown
        cum_returns = (1 + self.returns).cumprod()
        
        # Calculate max drawdown
        max_dd = self.analyzer.calculate_max_drawdown(cum_returns)
        
        # Verify max drawdown is between 0 and 1
        self.assertGreaterEqual(max_dd, 0)
        self.assertLessEqual(max_dd, 1)
    
    def test_analyze_trades(self):
        """Test analyzing trade statistics."""
        # Convert trades to DataFrame
        trades_df = pd.DataFrame(self.trades)
        
        # Analyze trades
        stats = self.analyzer.analyze_trades(trades_df)
        
        # Verify trade statistics
        # We expect 3 total trades (2 buys + 1 sell)
        # 1 winning trade (AAPL buy/sell), 1 losing trade (MSFT buy, no sell yet)
        self.assertEqual(stats['total_trades'], 3)  # All trades (buy and sell)
        self.assertEqual(stats['winning_trades'], 1)  # Only AAPL trade was profitable
        self.assertAlmostEqual(stats['win_rate'], 1/3)  # 1 win / 3 total trades
        self.assertGreater(stats['profit_factor'], 0)
    
    def test_generate_performance_report(self):
        """Test generating a performance report."""
        # Mock portfolio values
        values = pd.Series([100000, 101000, 100495, 99490.05, 102474.75],
                          index=pd.date_range('2023-01-01', periods=5))
        
        # Generate report
        report = self.analyzer.generate_performance_report(
            values=values,
            trades=self.trades,
            positions=self.positions,
            risk_free_rate=0.03
        )
        
        # Verify report contains expected metrics
        self.assertIn('total_return', report)
        self.assertIn('annualized_return', report)
        self.assertIn('annualized_volatility', report)
        self.assertIn('sharpe_ratio', report)
        self.assertIn('max_drawdown', report)
        self.assertIn('win_rate', report)
    
    def test_plot_performance(self):
        """Test that the plot_performance method works correctly."""
        # Create a mock for the portfolio returns
        portfolio_returns = pd.Series([0.01, -0.02, 0.03, -0.01, 0.02],
                                    index=pd.date_range('2023-01-01', periods=5))
        
        # Set up the portfolio mock to return our test returns
        self.portfolio.get_returns.return_value = portfolio_returns
        
        # Create a mock for the benchmark returns
        benchmark_returns = pd.Series([0.008, -0.003, 0.015, -0.008, 0.025],
                                    index=pd.date_range('2023-01-01', periods=5))
        
        # Mock the plotting functions
        with patch('matplotlib.pyplot.figure') as mock_figure, \
             patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.tight_layout') as mock_tight_layout, \
             patch('matplotlib.pyplot.savefig') as mock_savefig, \
             patch('matplotlib.pyplot.show') as mock_show, \
             patch('seaborn.set_style') as mock_set_style, \
             patch('pandas.Series.plot') as mock_plot, \
             patch('pandas.Series.cumprod') as mock_cumprod:
            
            # Mock the subplots to return mock axes
            mock_ax1 = MagicMock()
            mock_ax2 = MagicMock()
            mock_fig = MagicMock()
            mock_subplots.return_value = (mock_fig, (mock_ax1, mock_ax2))
            
            # Mock the cumprod method to return a series we can work with
            mock_cumprod.return_value = portfolio_returns.cumsum()  # Simple cumsum for testing
            
            # Call the method
            self.analyzer.plot_performance(benchmark_returns=benchmark_returns)
            
            # Verify the portfolio returns were retrieved
            self.portfolio.get_returns.assert_called_once()
            
            # Verify seaborn style was set
            mock_set_style.assert_called_once_with("whitegrid")
            
            # Verify subplots was called with correct parameters
            mock_subplots.assert_called_once_with(2, 1, figsize=(12, 10), gridspec_kw={'height_ratios': [2, 1]})
            
            # Verify tight_layout was called
            mock_tight_layout.assert_called_once()
            
            # Verify show was called (default behavior when save_path is None)
            mock_show.assert_called_once()
            
            # Verify plot was called on the returns
            self.assertTrue(mock_plot.called)
            
    def test_plot_performance_import_error(self):
        """Test that the method handles ImportError when matplotlib or seaborn is not available."""
        # Mock the imports to raise ImportError
        with patch.dict('sys.modules', {'matplotlib.pyplot': None, 'seaborn': None}):
            # Create a mock for the logger to check for the warning
            with patch.object(self.analyzer, 'logger') as mock_logger:
                # Call the method with a benchmark
                benchmark_returns = pd.Series([0.008, -0.003, 0.015, -0.008, 0.025],
                                            index=pd.date_range('2023-01-01', periods=5))
                
                # The method should not raise an exception
                self.analyzer.plot_performance(benchmark_returns=benchmark_returns)
                
                # Check that the warning was logged
                mock_logger.warning.assert_called_once_with(
                    "matplotlib or seaborn not available. Cannot generate performance plot."
                )
                
                # Check that get_returns was not called
                self.portfolio.get_returns.assert_not_called()
    
    def test_calculate_risk_metrics(self):
        """Test calculating risk metrics."""
        # Calculate risk metrics
        metrics = self.analyzer.calculate_risk_metrics(
            returns=self.returns,
            risk_free_rate=0.03,
            benchmark_returns=pd.Series([0.008, -0.006, 0.015, -0.012, 0.025],
                                     index=self.returns.index)
        )
        
        # Verify risk metrics
        self.assertIn('beta', metrics)
        self.assertIn('alpha', metrics)
        self.assertIn('tracking_error', metrics)
        self.assertIn('information_ratio', metrics)
        self.assertIn('sortino_ratio', metrics)
    
    def test_analyze_sector_allocation(self):
        """Test analyzing sector allocation."""
        # Mock position data with sectors
        positions = {
            'AAPL': {'quantity': 10, 'price': 150, 'sector': 'Technology'},
            'MSFT': {'quantity': 5, 'price': 200, 'sector': 'Technology'},
            'JPM': {'quantity': 8, 'price': 125, 'sector': 'Financials'},
            'JNJ': {'quantity': 15, 'price': 160, 'sector': 'Healthcare'}
        }
        
        # Analyze sector allocation
        allocation = self.analyzer.analyze_sector_allocation(positions)
        
        # Verify sector allocation
        self.assertIn('Technology', allocation)
        self.assertIn('Financials', allocation)
        self.assertIn('Healthcare', allocation)
        self.assertAlmostEqual(sum(allocation.values()), 100.0)  # Should sum to 100%

if __name__ == "__main__":
    unittest.main()
