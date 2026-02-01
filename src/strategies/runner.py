"""
Strategy runner module.

This module provides functionality for executing trading strategies in different
modes (backtest, paper trading, live trading) and managing strategy lifecycle.
"""

from typing import Dict, Any, Optional, List, Tuple, Union
import pandas as pd
import numpy as np
from datetime import datetime
from ..utils.logging import get_logger
from ..portfolio.manager import PortfolioManager
from ..brokers.base import BaseBroker

logger = get_logger(__name__)

class StrategyRunner:
    """
    Handles the execution of trading strategies in different modes.
    """
    
    def __init__(
        self,
        strategy: Any,  # Should be a strategy instance
        portfolio: PortfolioManager,
        broker: Optional[BaseBroker] = None,
        mode: str = 'backtest',
        initial_capital: float = 10000.0
    ):
        """
        Initialize the StrategyRunner.
        
        Args:
            strategy: Strategy instance to run
            portfolio: Portfolio manager instance
            broker: Broker instance (required for paper/live trading)
            mode: Execution mode ('backtest', 'paper', 'live')
            initial_capital: Initial capital for backtesting
        """
        self.strategy = strategy
        self.portfolio = portfolio
        self.broker = broker
        self.mode = mode.lower()
        self.initial_capital = initial_capital
        
        if self.mode not in ['backtest', 'paper', 'live']:
            raise ValueError("Invalid mode. Must be one of: 'backtest', 'paper', 'live'")
        
        if self.mode in ['paper', 'live'] and broker is None:
            raise ValueError(f"Broker is required for {self.mode} trading mode")
    
    def run_backtest(
        self,
        data: pd.DataFrame,
        commission: float = 0.001,
        slippage: float = 0.0005,
        position_sizing: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Run strategy backtest on historical data.
        
        Args:
            data: Historical price data
            commission: Commission per trade (fraction of trade value)
            slippage: Slippage per trade (fraction of trade value)
            position_sizing: Position sizing rules (optional)
            
        Returns:
            Dictionary with backtest results
        """
        if self.mode != 'backtest':
            logger.warning(f"Running backtest in {self.mode} mode. Switching to backtest mode.")
            self.mode = 'backtest'
        
        # Reset portfolio
        self.portfolio.reset(initial_cash=self.initial_capital)
        
        # Generate signals
        signals = self.strategy.calculate_signals(data)
        
        # Execute trades based on signals
        for i in range(1, len(data)):
            current_date = data.index[i]
            current_price = data['close'].iloc[i]
            current_signal = signals.iloc[i]
            
            # Skip if no signal
            if current_signal == 0:
                continue
                
            # Calculate position size (simple 100% allocation for now)
            position_size = 1.0
            
            # Execute trade
            if current_signal > 0:  # Buy signal
                self.portfolio.enter_position(
                    symbol='asset',
                    quantity=position_size * self.portfolio.cash / current_price,
                    price=current_price,
                    timestamp=current_date,
                    commission=commission,
                    slippage=slippage
                )
            else:  # Sell signal
                if 'asset' in self.portfolio.positions:
                    self.portfolio.exit_position(
                        symbol='asset',
                        price=current_price,
                        timestamp=current_date,
                        commission=commission,
                        slippage=slippage
                    )
        
        # Calculate performance metrics
        results = self._calculate_performance_metrics(data, signals)
        return results
    
    def run_paper_trading(
        self,
        data: pd.DataFrame,
        interval: str = '1d',
        **kwargs
    ) -> Dict[str, Any]:
        """
        Run strategy in paper trading mode.
        
        Args:
            data: Initial historical data
            interval: Data update interval
            **kwargs: Additional arguments
            
        Returns:
            Dictionary with paper trading results
        """
        if self.mode != 'paper':
            logger.warning(f"Switching to paper trading mode.")
            self.mode = 'paper'
        
        # Initialize paper trading
        self.portfolio.reset(initial_cash=self.initial_capital)
        
        # In a real implementation, this would connect to a paper trading API
        # and run in a loop, updating with real-time data
        logger.info("Paper trading mode started. This is a placeholder implementation.")
        
        # For now, just run a backtest
        return self.run_backtest(data, **kwargs)
    
    def run_live_trading(
        self,
        symbols: List[str],
        interval: str = '1d',
        **kwargs
    ) -> Dict[str, Any]:
        """
        Run strategy in live trading mode.
        
        Args:
            symbols: List of symbols to trade
            interval: Data update interval
            **kwargs: Additional arguments
            
        Returns:
            Dictionary with live trading results
        """
        if self.mode != 'live':
            logger.warning("Switching to live trading mode.")
            self.mode = 'live'
        
        if self.broker is None:
            raise ValueError("Broker is required for live trading")
        
        # Initialize live trading
        logger.info("Live trading mode started. This is a placeholder implementation.")
        
        # In a real implementation, this would connect to the broker's API,
        # set up real-time data streams, and execute live trades
        return {
            'status': 'live_trading_started',
            'symbols': symbols,
            'interval': interval,
            'timestamp': datetime.now().isoformat()
        }
    
    def _calculate_performance_metrics(
        self,
        data: pd.DataFrame,
        signals: pd.Series
    ) -> Dict[str, Any]:
        """
        Calculate performance metrics for the backtest.
        
        Args:
            data: Price data
            signals: Trading signals
            
        Returns:
            Dictionary with performance metrics
        """
        # Calculate strategy returns
        returns = data['close'].pct_change() * signals.shift(1)
        
        # Calculate benchmark returns (buy and hold)
        benchmark_returns = data['close'].pct_change()
        
        # Basic metrics
        total_return = (1 + returns).prod() - 1
        annualized_return = (1 + returns).prod() ** (252 / len(returns)) - 1
        annualized_vol = returns.std() * np.sqrt(252)
        sharpe_ratio = annualized_return / (annualized_vol + 1e-10)
        
        # Maximum drawdown
        cum_returns = (1 + returns).cumprod()
        peak = cum_returns.expanding(min_periods=1).max()
        drawdown = (cum_returns - peak) / peak
        max_drawdown = drawdown.min()
        
        # Win rate
        win_trades = returns > 0
        win_rate = win_trades.mean() if len(returns) > 0 else 0
        
        # Compare to benchmark
        benchmark_total_return = (1 + benchmark_returns).prod() - 1
        alpha = total_return - benchmark_total_return
        
        return {
            'total_return': total_return,
            'annualized_return': annualized_return,
            'annualized_volatility': annualized_vol,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'benchmark_return': benchmark_total_return,
            'alpha': alpha,
            'num_trades': (signals.diff() != 0).sum(),
            'final_portfolio_value': self.portfolio.get_portfolio_value()
        }
    
    def optimize_parameters(
        self,
        data: pd.DataFrame,
        param_grid: Dict[str, List[Any]],
        metric: Optional[callable] = None,
        method: str = 'grid_search',
        **kwargs
    ) -> Dict[str, Any]:
        """
        Optimize strategy parameters.
        
        Args:
            data: Historical data for optimization
            param_grid: Parameter grid for optimization
            metric: Performance metric to optimize
            method: Optimization method ('grid_search', 'bayesian', 'genetic')
            **kwargs: Additional arguments for optimization
            
        Returns:
            Dictionary with optimization results
        """
        from .optimizer import StrategyOptimizer
        
        optimizer = StrategyOptimizer(
            strategy_class=type(self.strategy),
            default_params=self.strategy.get_parameters() if hasattr(self.strategy, 'get_parameters') else {}
        )
        
        return optimizer.optimize(
            data=data,
            optimization_method=method,
            param_grid=param_grid,
            metric=metric,
            **kwargs
        )
    
    def generate_report(
        self,
        results: Dict[str, Any],
        output_format: str = 'console'
    ) -> str:
        """
        Generate a performance report.
        
        Args:
            results: Results dictionary from run_backtest
            output_format: Output format ('console', 'html', 'json')
            
        Returns:
            Formatted report string
        """
        if output_format == 'console':
            report = [
                "\n=== Strategy Performance Report ===",
                f"Strategy: {self.strategy.name if hasattr(self.strategy, 'name') else 'Unnamed'}",
                f"Mode: {self.mode}",
                f"Total Return: {results.get('total_return', 0) * 100:.2f}%",
                f"Annualized Return: {results.get('annualized_return', 0) * 100:.2f}%",
                f"Volatility (annualized): {results.get('annualized_volatility', 0) * 100:.2f}%",
                f"Sharpe Ratio: {results.get('sharpe_ratio', 0):.2f}",
                f"Max Drawdown: {results.get('max_drawdown', 0) * 100:.2f}%",
                f"Win Rate: {results.get('win_rate', 0) * 100:.2f}%",
                f"Number of Trades: {results.get('num_trades', 0)}",
                f"Final Portfolio Value: ${results.get('final_portfolio_value', 0):.2f}",
                "=" * 35
            ]
            return "\n".join(report)
        
        elif output_format == 'html':
            # HTML report implementation would go here
            return "<html>Report not implemented in HTML format</html>"
        
        elif output_format == 'json':
            import json
            return json.dumps(results, indent=2)
        
        else:
            raise ValueError(f"Unsupported output format: {output_format}")
