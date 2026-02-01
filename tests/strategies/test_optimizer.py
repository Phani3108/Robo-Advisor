"""
Tests for the StrategyOptimizer class.
"""
import unittest
from unittest.mock import MagicMock, patch, call
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta

from src.strategies.optimizer import StrategyOptimizer
from src.strategies.moving_average import MovingAverageCrossover

class TestStrategyOptimizer(unittest.TestCase):
    """Test cases for StrategyOptimizer."""

    def setUp(self):
        """Set up test fixtures before each test method."""
        # Create sample price data
        np.random.seed(42)
        dates = pd.date_range('2023-01-01', '2023-12-31', freq='B')
        prices = np.cumprod(1 + np.random.normal(0.0005, 0.01, len(dates))) * 100
        
        self.market_data = pd.DataFrame({
            'open': prices,
            'high': prices * 1.01,
            'low': prices * 0.99,
            'close': prices,
            'volume': np.random.randint(1000, 10000, len(dates))
        }, index=dates)
        
        # Mock strategy class
        self.strategy_class = MovingAverageCrossover
        
        # Default optimization parameters
        self.param_grid = {
            'short_window': [5, 10, 20],
            'long_window': [20, 50, 100],
            'smoothing': [1, 2, 3]
        }
        
        # Create StrategyOptimizer instance
        self.optimizer = StrategyOptimizer(
            strategy_class=self.strategy_class,
            param_grid=self.param_grid
        )
        
        # Mock backtest results
        self.mock_results = {
            'returns': pd.Series(np.random.uniform(-0.02, 0.03, 100)),
            'trades': [
                {'symbol': 'AAPL', 'side': 'BUY', 'quantity': 10, 'price': 100, 'timestamp': '2023-01-01'},
                {'symbol': 'AAPL', 'side': 'SELL', 'quantity': 10, 'price': 110, 'timestamp': '2023-01-31'}
            ],
            'positions': pd.DataFrame({
                'AAPL': [10, 10, 0],
                'CASH': [90000, 90000, 90100],
                'TOTAL': [91000, 91100, 90100]
            }, index=pd.date_range('2023-01-01', periods=3, freq='D'))
        }
    
    def test_initialization(self):
        """Test StrategyOptimizer initialization."""
        self.assertEqual(self.optimizer.strategy_class, self.strategy_class)
        self.assertEqual(self.optimizer.param_grid, self.param_grid)
        self.assertEqual(self.optimizer.optimization_method, 'grid_search')
        self.assertEqual(self.optimizer.scoring_metric, 'sharpe_ratio')
        self.assertEqual(self.optimizer.n_jobs, -1)
    
    def test_calculate_metrics(self):
        """Test calculation of performance metrics."""
        metrics = self.optimizer._calculate_metrics(self.mock_results)
        
        # Check that all expected metrics are present
        expected_metrics = [
            'total_return', 'annualized_return', 'annualized_volatility',
            'sharpe_ratio', 'sortino_ratio', 'max_drawdown',
            'win_rate', 'profit_factor', 'expectancy',
            'total_trades', 'winning_trades', 'losing_trades',
            'avg_win', 'avg_loss', 'avg_trade',
            'max_win', 'max_loss', 'avg_holding_period'
        ]
        
        for metric in expected_metrics:
            self.assertIn(metric, metrics)
        
        # Check some specific calculations
        self.assertGreaterEqual(metrics['win_rate'], 0)
        self.assertLessEqual(metrics['win_rate'], 1)
        self.assertGreaterEqual(metrics['sharpe_ratio'], -10)  # Allow for negative Sharpe ratios
    
    @patch('sklearn.model_selection.ParameterGrid')
    def test_grid_search(self, mock_param_grid):
        """Test grid search optimization."""
        # Mock parameter grid
        mock_param_grid.return_value = [
            {'short_window': 10, 'long_window': 50, 'smoothing': 1},
            {'short_window': 20, 'long_window': 100, 'smoothing': 2}
        ]
        
        # Mock backtest function
        with patch.object(self.optimizer, '_run_backtest') as mock_backtest:
            # Configure mock backtest results
            mock_backtest.return_value = self.mock_results
            
            # Run grid search
            results = self.optimizer.optimize(
                market_data=self.market_data,
                optimization_method='grid_search',
                scoring_metric='sharpe_ratio',
                n_jobs=1
            )
            
            # Verify results
            self.assertIsInstance(results, pd.DataFrame)
            self.assertEqual(len(results), 2)  # Two parameter combinations
            
            # Check that all expected columns are present
            expected_columns = [
                'params', 'short_window', 'long_window', 'smoothing',
                'total_return', 'annualized_return', 'sharpe_ratio',
                'max_drawdown', 'win_rate', 'total_trades'
            ]
            
            for col in expected_columns:
                self.assertIn(col, results.columns)
            
            # Verify backtest was called for each parameter combination
            self.assertEqual(mock_backtest.call_count, 2)
    
    @patch('skopt.BayesSearchCV')
    def test_bayesian_optimization(self, mock_bayes_search):
        """Test Bayesian optimization."""
        # Mock BayesSearchCV
        mock_search = MagicMock()
        mock_search.best_params_ = {'short_window': 15, 'long_window': 60, 'smoothing': 2}
        mock_search.best_score_ = 1.5
        mock_bayes_search.return_value = mock_search
        
        # Run Bayesian optimization
        results = self.optimizer.optimize(
            market_data=self.market_data,
            optimization_method='bayesian',
            scoring_metric='sharpe_ratio',
            n_iter=10,
            n_jobs=1
        )
        
        # Verify results
        self.assertIsInstance(results, dict)
        self.assertIn('best_params', results)
        self.assertIn('best_score', results)
        self.assertIn('optimization_results', results)
        
        # Check that BayesSearchCV was called with correct parameters
        mock_bayes_search.assert_called_once()
    
    @patch('deap.algorithms.eaSimple')
    def test_genetic_optimization(self, mock_ea_simple):
        """Test genetic algorithm optimization."""
        # Mock genetic algorithm results
        mock_population = [
            (0, {'short_window': 12, 'long_window': 55, 'smoothing': 1}),
            (0, {'short_window': 15, 'long_window': 60, 'smoothing': 2})
        ]
        mock_logbook = MagicMock()
        mock_ea_simple.return_value = (mock_population, mock_logbook)
        
        # Run genetic optimization
        results = self.optimizer.optimize(
            market_data=self.market_data,
            optimization_method='genetic',
            scoring_metric='sharpe_ratio',
            population_size=10,
            n_generations=5,
            n_jobs=1
        )
        
        # Verify results
        self.assertIsInstance(results, dict)
        self.assertIn('best_params', results)
        self.assertIn('best_score', results)
        self.assertIn('optimization_results', results)
        
        # Check that genetic algorithm was called
        mock_ea_simple.assert_called_once()
    
    def test_validate_parameters(self):
        """Test parameter validation."""
        # Valid parameters
        valid_params = {'short_window': 10, 'long_window': 50, 'smoothing': 1}
        self.assertTrue(self.optimizer._validate_parameters(valid_params))
        
        # Invalid parameters (short_window > long_window)
        invalid_params = {'short_window': 50, 'long_window': 10, 'smoothing': 1}
        self.assertFalse(self.optimizer._validate_parameters(invalid_params))
        
        # Missing required parameter
        incomplete_params = {'short_window': 10, 'long_window': 50}
        self.assertFalse(self.optimizer._validate_parameters(incomplete_params))
    
    def test_plot_optimization_results(self):
        """Test plotting optimization results."""
        # Create sample optimization results
        results = pd.DataFrame({
            'short_window': [5, 10, 20],
            'long_window': [20, 50, 100],
            'sharpe_ratio': [1.2, 1.5, 1.3],
            'max_drawdown': [-0.1, -0.08, -0.12],
            'total_return': [0.15, 0.20, 0.18]
        })
        
        # Mock matplotlib functions to avoid displaying plots during tests
        with patch('matplotlib.pyplot.show') as mock_show, \
             patch('matplotlib.pyplot.figure') as mock_figure, \
             patch('pandas.plotting.scatter_matrix') as mock_scatter_matrix:
            
            # Call the plotting method
            self.optimizer.plot_optimization_results(results)
            
            # Verify plots were created
            mock_figure.assert_called()
            mock_scatter_matrix.assert_called()
    
    def test_get_best_parameters(self):
        """Test getting best parameters from optimization results."""
        # Create sample optimization results
        results = pd.DataFrame({
            'params': [
                {'short_window': 5, 'long_window': 20, 'smoothing': 1},
                {'short_window': 10, 'long_window': 50, 'smoothing': 2},
                {'short_window': 20, 'long_window': 100, 'smoothing': 3}
            ],
            'sharpe_ratio': [1.2, 1.5, 1.3],
            'total_return': [0.15, 0.20, 0.18],
            'max_drawdown': [-0.12, -0.08, -0.10]
        })
        
        # Test getting best by Sharpe ratio (default)
        best_params = self.optimizer.get_best_parameters(results)
        self.assertEqual(best_params['sharpe_ratio'], 1.5)
        self.assertEqual(best_params['params']['short_window'], 10)
        
        # Test getting best by total return
        best_params = self.optimizer.get_best_parameters(results, metric='total_return')
        self.assertEqual(best_params['total_return'], 0.20)
        
        # Test getting best by minimum drawdown
        best_params = self.optimizer.get_best_parameters(results, metric='max_drawdown', maximize=False)
        self.assertEqual(best_params['max_drawdown'], -0.08)

if __name__ == "__main__":
    unittest.main()
