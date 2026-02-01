"""
Portfolio performance metrics and analytics.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union, Callable
import numpy as np
import pandas as pd
from scipy import stats

from .transaction import Transaction
from .position import Position


def calculate_returns(prices: pd.Series) -> pd.Series:
    """
    Calculate percentage returns from a price series.
    
    Args:
        prices: Series of prices
        
    Returns:
        Series of percentage returns
    """
    if len(prices) < 2:
        return pd.Series(dtype=float)
    return prices.pct_change().dropna()


def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.0, periods: int = 252) -> float:
    """
    Calculate the annualized Sharpe ratio from a return series.
    
    Args:
        returns: Series of returns
        risk_free_rate: Annual risk-free rate (default: 0.0)
        periods: Number of periods in a year (default: 252 for daily data)
        
    Returns:
        Annualized Sharpe ratio as float
    """
    if returns.empty or len(returns) < 2:
        return 0.0
        
    excess_returns = returns - (risk_free_rate / periods)
    
    if returns.std() == 0:
        return 0.0
        
    return np.sqrt(periods) * excess_returns.mean() / returns.std()


def calculate_max_drawdown(prices: pd.Series) -> float:
    """
    Calculate the maximum drawdown from a price series.
    
    Args:
        prices: Series of prices
        
    Returns:
        Maximum drawdown as a negative float (e.g., -0.15 for 15% drawdown)
    """
    if prices.empty or len(prices) < 2:
        return 0.0
        
    cumulative_returns = (1 + calculate_returns(prices)).cumprod()
    rolling_max = cumulative_returns.cummax()
    drawdowns = (cumulative_returns - rolling_max) / rolling_max
    
    return drawdowns.min()

@dataclass
class PortfolioPerformance:
    """
    Tracks and calculates performance metrics for a portfolio over time.
    """
    
    # Time series data
    equity_curve: pd.Series = field(default_factory=pd.Series)
    returns: pd.Series = field(default_factory=pd.Series)
    cash_balance: pd.Series = field(default_factory=pd.Series)
    
    # Performance metrics
    total_return: float = 0.0
    annualized_return: float = 0.0
    annualized_volatility: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    max_drawdown: float = 0.0
    calmar_ratio: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    value_at_risk: Dict[str, float] = field(default_factory=dict)
    
    # Risk metrics
    beta: float = 0.0
    alpha: float = 0.0
    tracking_error: float = 0.0
    information_ratio: float = 0.0
    
    def update(
        self,
        timestamp: datetime,
        equity: float,
        cash: float,
        positions: Dict[str, Any],
        transactions: List[Dict[str, Any]]
    ) -> None:
        """
        Update the portfolio performance metrics with new data.
        
        Args:
            timestamp: Timestamp of the update
            equity: Current total portfolio value (cash + positions)
            cash: Current cash balance
            positions: Dictionary of current positions
            transactions: List of executed transactions
        """
        # Update time series data
        if not hasattr(self, 'equity_curve') or not isinstance(self.equity_curve, pd.Series):
            self.equity_curve = pd.Series(dtype=float)
        if not hasattr(self, 'cash_balance') or not isinstance(self.cash_balance, pd.Series):
            self.cash_balance = pd.Series(dtype=float)
            
        self.equity_curve[timestamp] = equity
        self.cash_balance[timestamp] = cash
        
        # Store current positions
        self.positions = positions
        
        # Update transactions if provided
        if not hasattr(self, 'all_transactions'):
            self.all_transactions = []
        if transactions:
            self.all_transactions.extend(transactions)
        
        # Calculate returns if we have enough data
        if len(self.equity_curve) >= 2:
            self.returns = calculate_returns(self.equity_curve)
            
            # Update performance metrics
            self.total_return = (self.equity_curve.iloc[-1] / self.equity_curve.iloc[0]) - 1
            
            # Calculate annualized return (assuming daily data)
            days = (self.equity_curve.index[-1] - self.equity_curve.index[0]).days
            years = days / 365.25
            self.annualized_return = (1 + self.total_return) ** (1 / years) - 1 if years > 0 else 0
            
            # Calculate volatility (annualized)
            if not self.returns.empty:
                self.annualized_volatility = self.returns.std() * np.sqrt(252)  # 252 trading days
                
                # Calculate risk-adjusted returns
                risk_free_rate = 0.02  # Default 2% risk-free rate
                self.sharpe_ratio = calculate_sharpe_ratio(self.returns, risk_free_rate)
                
                # Calculate Sortino ratio (focused on downside deviation)
                excess_returns = self.returns - (risk_free_rate / 252)
                downside_returns = self.returns[self.returns < 0]
                if len(downside_returns) >= 2:
                    downside_dev = downside_returns.std() * np.sqrt(252)
                    if downside_dev > 0:
                        self.sortino_ratio = (self.annualized_return - risk_free_rate) / downside_dev
                
                # Calculate max drawdown
                self.max_drawdown = calculate_max_drawdown(self.equity_curve)
                
                # Calculate Calmar ratio (return relative to max drawdown)
                if self.max_drawdown < 0:
                    self.calmar_ratio = self.annualized_return / abs(self.max_drawdown)
                
                # Calculate win rate and profit factor
                winning_trades = self.returns[self.returns > 0]
                losing_trades = self.returns[self.returns < 0]
                
                self.win_rate = len(winning_trades) / len(self.returns) if len(self.returns) > 0 else 0
                
                if len(losing_trades) > 0:
                    self.profit_factor = abs(winning_trades.sum() / losing_trades.sum())
                elif len(winning_trades) > 0:
                    self.profit_factor = float('inf')
                else:
                    self.profit_factor = 0.0
                    
                # Calculate Value at Risk (95% confidence)
                if not self.returns.empty:
                    self.value_at_risk = {
                        '95%': np.percentile(self.returns, 5)
                    }
    
    # Trade statistics
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    win_loss_ratio: float = 0.0
    
    # Benchmark comparison
    benchmark_returns: Optional[pd.Series] = None
    benchmark_name: str = "Benchmark"
    
    def calculate_returns(self, prices: pd.Series) -> 'PortfolioPerformance':
        """
        Calculate returns from price series.
        
        Args:
            prices: Series of portfolio values over time
            
        Returns:
            self: For method chaining
        """
        self.returns = prices.pct_change().dropna()
        return self
    
    def calculate_metrics(self, risk_free_rate: float = 0.0) -> 'PortfolioPerformance':
        """
        Calculate performance metrics from returns.
        
        Args:
            risk_free_rate: Annualized risk-free rate (default: 0.0)
            
        Returns:
            self: For method chaining
        """
        if self.returns.empty:
            raise ValueError("No returns data available. Call calculate_returns() first.")
        
        # Basic metrics
        self.total_return = (1 + self.returns).prod() - 1
        
        # Annualized return and volatility (assuming 252 trading days)
        days = len(self.returns)
        if days > 1:
            self.annualized_return = (1 + self.total_return) ** (252 / days) - 1
            self.annualized_volatility = self.returns.std() * np.sqrt(252)
            
            # Risk-adjusted returns
            if self.annualized_volatility > 0:
                self.sharpe_ratio = (self.annualized_return - risk_free_rate) / self.annualized_volatility
            
            # Sortino ratio (only considers downside deviation)
            downside_returns = self.returns[self.returns < 0]
            if not downside_returns.empty:
                downside_volatility = downside_returns.std() * np.sqrt(252)
                if downside_volatility > 0:
                    self.sortino_ratio = (self.annualized_return - risk_free_rate) / downside_volatility
        
        # Maximum drawdown
        cum_returns = (1 + self.returns).cumprod()
        rolling_max = cum_returns.cummax()
        drawdowns = (cum_returns - rolling_max) / rolling_max
        self.max_drawdown = drawdowns.min()
        
        # Calmar ratio (return over max drawdown)
        if self.max_drawdown < 0:
            self.calmar_ratio = self.annualized_return / abs(self.max_drawdown)
        
        # Win rate and profit factor
        if not self.returns.empty:
            winning_days = (self.returns > 0).sum()
            losing_days = (self.returns < 0).sum()
            total_days = len(self.returns)
            
            if total_days > 0:
                self.win_rate = winning_days / total_days
                
                if losing_days > 0:
                    avg_win = self.returns[self.returns > 0].mean()
                    avg_loss = abs(self.returns[self.returns < 0].mean())
                    self.profit_factor = (self.win_rate * avg_win) / ((1 - self.win_rate) * avg_loss)
        
        # Value at Risk (VaR) - Historical method
        if not self.returns.empty:
            for confidence_level in [0.95, 0.99]:
                var = -np.percentile(self.returns, 100 * (1 - confidence_level))
                self.value_at_risk[f"{int(confidence_level*100)}%"] = var
        
        return self
    
    def calculate_benchmark_metrics(self, benchmark_returns: pd.Series, benchmark_name: str = "Benchmark") -> 'PortfolioPerformance':
        """
        Calculate metrics relative to a benchmark.
        
        Args:
            benchmark_returns: Series of benchmark returns
            benchmark_name: Name of the benchmark (default: "Benchmark")
            
        Returns:
            self: For method chaining
        """
        if self.returns.empty:
            raise ValueError("No returns data available. Call calculate_returns() first.")
        
        # Align returns with benchmark
        common_index = self.returns.index.intersection(benchmark_returns.index)
        if len(common_index) < 2:
            raise ValueError("Insufficient overlapping data with benchmark")
        
        portfolio_aligned = self.returns[common_index]
        benchmark_aligned = benchmark_returns[common_index]
        
        # Calculate excess returns
        excess_returns = portfolio_aligned - benchmark_aligned
        
        # Beta and Alpha (CAPM)
        if len(portfolio_aligned) > 1:
            # Calculate covariance and variance
            cov_matrix = np.cov(portfolio_aligned, benchmark_aligned)
            benchmark_var = np.var(benchmark_aligned, ddof=1)
            
            if benchmark_var > 0:
                self.beta = cov_matrix[0, 1] / benchmark_var
                
                # Annualize the returns for alpha calculation
                days = len(portfolio_aligned)
                annualized_portfolio_return = (1 + portfolio_aligned).prod() ** (252 / days) - 1
                annualized_benchmark_return = (1 + benchmark_aligned).prod() ** (252 / days) - 1
                
                # Risk-free rate is not used here as we're calculating raw alpha
                self.alpha = annualized_portfolio_return - (self.beta * annualized_benchmark_return)
        
        # Tracking error (standard deviation of excess returns)
        if len(excess_returns) > 1:
            self.tracking_error = excess_returns.std() * np.sqrt(252)  # Annualized
            
            # Information ratio (average excess return / tracking error)
            if self.tracking_error > 0:
                self.information_ratio = excess_returns.mean() * np.sqrt(252) / self.tracking_error
        
        # Store benchmark data
        self.benchmark_returns = benchmark_returns
        self.benchmark_name = benchmark_name
        
        return self
    
    def calculate_trade_statistics(self, trades: List[Dict[str, Any]]) -> 'PortfolioPerformance':
        """
        Calculate trade statistics from a list of trades.
        
        Args:
            trades: List of trade dictionaries with 'pnl' and 'returns' keys
            
        Returns:
            self: For method chaining
        """
        if not trades:
            return self
        
        self.total_trades = len(trades)
        winning_trades = [t for t in trades if t.get('pnl', 0) > 0]
        losing_trades = [t for t in trades if t.get('pnl', 0) < 0]
        
        self.winning_trades = len(winning_trades)
        self.losing_trades = len(losing_trades)
        
        if winning_trades:
            self.avg_win = np.mean([t.get('pnl', 0) for t in winning_trades])
        
        if losing_trades:
            self.avg_loss = np.mean([abs(t.get('pnl', 0)) for t in losing_trades])
        
        if self.avg_loss != 0:
            self.win_loss_ratio = abs(self.avg_win / self.avg_loss)
        
        return self
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get a summary of all performance metrics.
        
        Returns:
            dict: Dictionary of performance metrics
        """
        return {
            # Basic metrics
            'total_return': self.total_return,
            'annualized_return': self.annualized_return,
            'annualized_volatility': self.annualized_volatility,
            'sharpe_ratio': self.sharpe_ratio,
            'sortino_ratio': self.sortino_ratio,
            'max_drawdown': self.max_drawdown,
            'calmar_ratio': self.calmar_ratio,
            'win_rate': self.win_rate,
            'profit_factor': self.profit_factor,
            'value_at_risk': self.value_at_risk,
            
            # Benchmark metrics
            'beta': self.beta,
            'alpha': self.alpha,
            'tracking_error': self.tracking_error,
            'information_ratio': self.information_ratio,
            'benchmark_name': self.benchmark_name,
            
            # Trade statistics
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'avg_win': self.avg_win,
            'avg_loss': self.avg_loss,
            'win_loss_ratio': self.win_loss_ratio
        }
    
    def plot_equity_curve(self, benchmark_returns: Optional[pd.Series] = None) -> None:
        """
        Plot the equity curve.
        
        Args:
            benchmark_returns: Optional benchmark returns to plot alongside
        """
        import matplotlib.pyplot as plt
        
        if self.returns.empty:
            raise ValueError("No returns data available.")
        
        # Calculate cumulative returns
        cum_returns = (1 + self.returns).cumprod()
        
        plt.figure(figsize=(12, 6))
        
        # Plot portfolio returns
        plt.plot(cum_returns.index, cum_returns.values, label='Portfolio', linewidth=2)
        
        # Plot benchmark if provided
        if benchmark_returns is not None and not benchmark_returns.empty:
            # Align benchmark with portfolio returns
            common_index = cum_returns.index.intersection(benchmark_returns.index)
            if len(common_index) > 1:
                benchmark_cum = (1 + benchmark_returns[common_index]).cumprod()
                plt.plot(benchmark_cum.index, benchmark_cum.values, 
                         label=f'Benchmark ({self.benchmark_name})', 
                         linestyle='--', linewidth=1.5)
        
        # Add drawdown areas
        rolling_max = cum_returns.cummax()
        drawdown = (cum_returns - rolling_max) / rolling_max
        plt.fill_between(cum_returns.index, cum_returns.values, rolling_max.values,
                        where=(cum_returns < rolling_max), 
                        color='red', alpha=0.3, label='Drawdown')
        
        plt.title('Equity Curve')
        plt.xlabel('Date')
        plt.ylabel('Cumulative Return')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # Use a date formatter for x-axis if it's a datetime index
        if isinstance(cum_returns.index, pd.DatetimeIndex):
            plt.gcf().autofmt_xdate()
        
        plt.tight_layout()
        plt.show()
    
    def plot_drawdown(self) -> None:
        """Plot the drawdown curve."""
        if self.returns.empty:
            raise ValueError("No returns data available.")
        
        import matplotlib.pyplot as plt
        
        # Calculate drawdown
        cum_returns = (1 + self.returns).cumprod()
        rolling_max = cum_returns.cummax()
        drawdown = (cum_returns - rolling_max) / rolling_max
        
        plt.figure(figsize=(12, 4))
        plt.fill_between(drawdown.index, drawdown.values * 100, 0,
                        color='red', alpha=0.3, label='Drawdown')
        plt.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        
        plt.title('Drawdown')
        plt.xlabel('Date')
        plt.ylabel('Drawdown (%)')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # Use a date formatter for x-axis if it's a datetime index
        if isinstance(drawdown.index, pd.DatetimeIndex):
            plt.gcf().autofmt_xdate()
        
        plt.tight_layout()
        plt.show()
    
    def plot_monthly_returns_heatmap(self) -> None:
        """Plot a heatmap of monthly returns."""
        if self.returns.empty:
            raise ValueError("No returns data available.")
        
        import matplotlib.pyplot as plt
        import seaborn as sns
        
        # Create a DataFrame with year and month columns
        returns_df = pd.DataFrame({
            'returns': self.returns,
            'year': self.returns.index.year,
            'month': self.returns.index.month
        })
        
        # Pivot to create a year x month table
        monthly_returns = returns_df.pivot_table(
            index='year', 
            columns='month', 
            values='returns', 
            aggfunc=lambda x: (1 + x).prod() - 1
        )
        
        # Create a custom colormap
        cmap = sns.diverging_palette(10, 130, as_cmap=True)
        
        # Plot the heatmap
        plt.figure(figsize=(12, 8))
        sns.heatmap(
            monthly_returns * 100,  # Convert to percentage
            annot=True,
            fmt='.1f',
            cmap=cmap,
            center=0,
            linewidths=0.5,
            cbar_kws={'label': 'Monthly Return (%)'}
        )
        
        plt.title('Monthly Returns (%): {} to {}'.format(
            self.returns.index.min().year,
            self.returns.index.max().year
        ))
        plt.xlabel('Month')
        plt.ylabel('Year')
        
        # Set month names as x-tick labels
        month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                      'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        plt.xticks(ticks=range(12), labels=month_names, rotation=0)
        
        plt.tight_layout()
        plt.show()
    
    def plot_rolling_volatility(self, window: int = 21) -> None:
        """
        Plot rolling volatility.
        
        Args:
            window: Rolling window in days (default: 21 for 1 month)
        """
        if self.returns.empty:
            raise ValueError("No returns data available.")
        
        import matplotlib.pyplot as plt
        
        # Calculate rolling volatility (annualized)
        rolling_vol = self.returns.rolling(window=window).std() * np.sqrt(252)
        
        plt.figure(figsize=(12, 4))
        plt.plot(rolling_vol.index, rolling_vol.values * 100, label=f'{window}-Day Rolling Volatility')
        
        # Add a horizontal line for the average volatility
        avg_vol = self.returns.std() * np.sqrt(252)
        plt.axhline(y=avg_vol * 100, color='r', linestyle='--', 
                   label=f'Average Volatility: {avg_vol*100:.1f}%')
        
        plt.title('Rolling Volatility (Annualized)')
        plt.xlabel('Date')
        plt.ylabel('Volatility (%)')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # Use a date formatter for x-axis if it's a datetime index
        if isinstance(rolling_vol.index, pd.DatetimeIndex):
            plt.gcf().autofmt_xdate()
        
        plt.tight_layout()
        plt.show()
    
    def plot_rolling_sharpe(self, window: int = 21, risk_free_rate: float = 0.0) -> None:
        """
        Plot rolling Sharpe ratio.
        
        Args:
            window: Rolling window in days (default: 21 for 1 month)
            risk_free_rate: Annualized risk-free rate (default: 0.0)
        """
        if self.returns.empty:
            raise ValueError("No returns data available.")
        
        import matplotlib.pyplot as plt
        
        # Calculate rolling Sharpe ratio
        rolling_mean = self.returns.rolling(window=window).mean()
        rolling_std = self.returns.rolling(window=window).std()
        
        # Avoid division by zero
        rolling_sharpe = (rolling_mean - risk_free_rate/252) / (rolling_std * np.sqrt(252))
        rolling_sharpe = rolling_sharpe.replace([np.inf, -np.inf], np.nan).dropna()
        
        plt.figure(figsize=(12, 4))
        plt.plot(rolling_sharpe.index, rolling_sharpe.values, 
                label=f'{window}-Day Rolling Sharpe (Annualized)')
        
        # Add a horizontal line for the average Sharpe ratio
        avg_sharpe = (self.returns.mean() * 252 - risk_free_rate) / (self.returns.std() * np.sqrt(252))
        plt.axhline(y=avg_sharpe, color='r', linestyle='--', 
                   label=f'Average Sharpe: {avg_sharpe:.2f}')
        
        plt.title('Rolling Sharpe Ratio')
        plt.xlabel('Date')
        plt.ylabel('Sharpe Ratio')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # Use a date formatter for x-axis if it's a datetime index
        if isinstance(rolling_sharpe.index, pd.DatetimeIndex):
            plt.gcf().autofmt_xdate()
        
        plt.tight_layout()
        plt.show()
