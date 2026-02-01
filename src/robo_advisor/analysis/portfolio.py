"""
Portfolio analysis and performance metrics.

This module provides the PortfolioAnalyzer class for analyzing portfolio performance,
calculating risk metrics, and generating reports.
"""

import logging
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
from pandas import DataFrame, Series

# Import the existing PortfolioAnalyzer class from the original location
# We'll refactor this into our new structure
from src.analysis.portfolio import PortfolioAnalyzer as OriginalPortfolioAnalyzer

# Set up logger
logger = logging.getLogger(__name__)


class PortfolioAnalyzer:
    """
    A class for analyzing portfolio performance and calculating risk metrics.
    
    This class provides methods for analyzing portfolio returns, calculating
    performance metrics, and generating reports.
    
    Args:
        portfolio: The portfolio to analyze. Must implement a `get_returns()` method
                 that returns a pandas Series of returns.
    """
    
    def __init__(self, portfolio):
        """Initialize the PortfolioAnalyzer with a portfolio."""
        self.portfolio = portfolio
        
    def calculate_returns(self, period: str = 'D') -> pd.Series:
        """
        Calculate portfolio returns for the specified period.
        
        Args:
            period: The period for calculating returns. Can be 'D' for daily,
                  'W' for weekly, 'M' for monthly, or 'A' for annual.
                  
        Returns:
            A pandas Series of portfolio returns.
        """
        try:
            returns = self.portfolio.get_returns()
            
            if period.upper() == 'D':
                return returns
            elif period.upper() == 'W':
                return returns.resample('W-FRI').last().pct_change().dropna()
            elif period.upper() == 'M':
                return returns.resample('M').last().pct_change().dropna()
            elif period.upper() == 'A':
                return returns.resample('A').last().pct_change().dropna()
            else:
                raise ValueError(f"Unsupported period: {period}")
                
        except Exception as e:
            logger.error(f"Error calculating returns: {e}")
            raise
    
    def calculate_volatility(self, annualize: bool = True, period: str = 'D') -> float:
        """
        Calculate the volatility (standard deviation) of portfolio returns.
        
        Args:
            annualize: Whether to annualize the volatility. Default is True.
            period: The period of the returns. Used for annualization.
                   Can be 'D' for daily, 'W' for weekly, 'M' for monthly.
                   
        Returns:
            The volatility as a float.
        """
        try:
            returns = self.calculate_returns(period)
            volatility = returns.std()
            
            if annualize:
                if period.upper() == 'D':
                    return volatility * np.sqrt(252)  # 252 trading days in a year
                elif period.upper() == 'W':
                    return volatility * np.sqrt(52)   # 52 weeks in a year
                elif period.upper() == 'M':
                    return volatility * np.sqrt(12)   # 12 months in a year
                
            return volatility
            
        except Exception as e:
            logger.error(f"Error calculating volatility: {e}")
            raise
    
    def calculate_sharpe_ratio(self, risk_free_rate: float = 0.0, 
                              period: str = 'D') -> float:
        """
        Calculate the Sharpe ratio of the portfolio.
        
        Args:
            risk_free_rate: The risk-free rate of return. Default is 0.0.
            period: The period of the returns. Used for annualization.
                   Can be 'D' for daily, 'W' for weekly, 'M' for monthly.
                   
        Returns:
            The Sharpe ratio as a float.
        """
        try:
            returns = self.calculate_returns(period)
            excess_returns = returns - risk_free_rate
            
            # Calculate annualization factor
            if period.upper() == 'D':
                factor = 252
            elif period.upper() == 'W':
                factor = 52
            elif period.upper() == 'M':
                factor = 12
            else:
                factor = 1
            
            # Calculate Sharpe ratio
            sharpe_ratio = np.sqrt(factor) * excess_returns.mean() / returns.std()
            
            return sharpe_ratio
            
        except Exception as e:
            logger.error(f"Error calculating Sharpe ratio: {e}")
            raise
    
    def calculate_max_drawdown(self) -> float:
        """
        Calculate the maximum drawdown of the portfolio.
        
        Returns:
            The maximum drawdown as a float between 0 and 1.
        """
        try:
            returns = self.calculate_returns()
            cum_returns = (1 + returns).cumprod()
            rolling_max = cum_returns.cummax()
            drawdowns = (cum_returns - rolling_max) / rolling_max
            max_drawdown = drawdowns.min()
            
            return abs(max_drawdown)
            
        except Exception as e:
            logger.error(f"Error calculating max drawdown: {e}")
            raise
    
    def calculate_risk_metrics(self, risk_free_rate: float = 0.0) -> Dict[str, float]:
        """
        Calculate a comprehensive set of risk metrics for the portfolio.
        
        Args:
            risk_free_rate: The risk-free rate of return. Default is 0.0.
            
        Returns:
            A dictionary containing various risk metrics.
        """
        try:
            returns = self.calculate_returns()
            
            metrics = {
                'volatility': self.calculate_volatility(),
                'sharpe_ratio': self.calculate_sharpe_ratio(risk_free_rate),
                'max_drawdown': self.calculate_max_drawdown(),
                'total_return': (1 + returns).prod() - 1,
                'avg_daily_return': returns.mean(),
                'win_rate': (returns > 0).mean(),
                'avg_win': returns[returns > 0].mean(),
                'avg_loss': returns[returns < 0].mean(),
                'profit_factor': -returns[returns > 0].sum() / returns[returns < 0].sum() if returns[returns < 0].sum() != 0 else float('inf'),
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating risk metrics: {e}")
            raise
    
    def analyze_sector_allocation(self) -> Dict[str, float]:
        """
        Analyze the sector allocation of the portfolio.
        
        Returns:
            A dictionary mapping sectors to their weights in the portfolio.
        """
        try:
            # This is a placeholder implementation
            # In a real implementation, you would get the sector information
            # from your data source or API
            return {
                'Technology': 0.35,
                'Healthcare': 0.25,
                'Financials': 0.20,
                'Consumer Discretionary': 0.10,
                'Other': 0.10
            }
            
        except Exception as e:
            logger.error(f"Error analyzing sector allocation: {e}")
            raise
    
    def analyze_trades(self) -> Dict[str, float]:
        """
        Analyze the performance of individual trades.
        
        Returns:
            A dictionary containing trade analysis metrics.
        """
        try:
            # This is a placeholder implementation
            # In a real implementation, you would analyze the trade history
            return {
                'total_trades': 100,
                'winning_trades': 60,
                'losing_trades': 40,
                'win_rate': 0.60,
                'avg_profit': 0.015,
                'avg_loss': 0.008,
                'profit_factor': 1.8,
                'max_consecutive_wins': 8,
                'max_consecutive_losses': 4
            }
            
        except Exception as e:
            logger.error(f"Error analyzing trades: {e}")
            raise
    
    def generate_performance_report(self) -> str:
        """
        Generate a performance report for the portfolio.
        
        Returns:
            A string containing the performance report.
        """
        try:
            # Calculate metrics
            risk_metrics = self.calculate_risk_metrics()
            sector_allocation = self.analyze_sector_allocation()
            trade_analysis = self.analyze_trades()
            
            # Format the report
            report = """
            ========================
            PORTFOLIO PERFORMANCE REPORT
            ========================
            
            [RISK METRICS]
            Total Return: {total_return:.2%}
            Volatility: {volatility:.2%}
            Sharpe Ratio: {sharpe_ratio:.2f}
            Max Drawdown: {max_drawdown:.2%}
            
            [SECTOR ALLOCATION]
            {sectors}
            
            [TRADE ANALYSIS]
            Win Rate: {win_rate:.1%}
            Profit Factor: {profit_factor:.2f}
            Avg Win / Avg Loss: {avg_win_ratio:.2f}
            """.format(
                total_return=risk_metrics['total_return'],
                volatility=risk_metrics['volatility'],
                sharpe_ratio=risk_metrics['sharpe_ratio'],
                max_drawdown=risk_metrics['max_drawdown'],
                sectors='\n'.join([f"{sector}: {weight:.1%}" for sector, weight in sector_allocation.items()]),
                win_rate=trade_analysis['win_rate'],
                profit_factor=trade_analysis['profit_factor'],
                avg_win_ratio=abs(trade_analysis['avg_profit'] / trade_analysis['avg_loss']) if trade_analysis['avg_loss'] != 0 else float('inf')
            )
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            raise
    
    def plot_performance(self, benchmark_returns: Optional[pd.Series] = None, 
                        title: str = "Portfolio Performance") -> None:
        """
        Plot the cumulative returns of the portfolio and optionally a benchmark.
        
        Args:
            benchmark_returns: A pandas Series of benchmark returns. If provided,
                             the benchmark will be plotted alongside the portfolio.
            title: The title of the plot.
        """
        try:
            import matplotlib.pyplot as plt
            import seaborn as sns
            
            # Set style
            sns.set_style("whitegrid")
            plt.figure(figsize=(12, 6))
            
            # Calculate cumulative returns
            portfolio_returns = self.calculate_returns()
            cum_returns = (1 + portfolio_returns).cumprod()
            
            # Plot portfolio returns
            plt.plot(cum_returns.index, cum_returns, label='Portfolio', linewidth=2)
            
            # Plot benchmark if provided
            if benchmark_returns is not None:
                if not isinstance(benchmark_returns, pd.Series):
                    benchmark_returns = pd.Series(benchmark_returns, index=portfolio_returns.index)
                
                # Align benchmark returns with portfolio returns
                benchmark_returns = benchmark_returns.reindex(portfolio_returns.index, method='ffill')
                benchmark_cum_returns = (1 + benchmark_returns).cumprod()
                
                plt.plot(benchmark_cum_returns.index, benchmark_cum_returns, 
                        label='Benchmark', linewidth=2, alpha=0.7)
            
            # Add title and labels
            plt.title(title, fontsize=14)
            plt.xlabel('Date')
            plt.ylabel('Cumulative Returns')
            plt.legend()
            
            # Rotate x-axis labels for better readability
            plt.xticks(rotation=45)
            
            # Show the plot
            plt.tight_layout()
            plt.show()
            
        except ImportError:
            logger.warning("matplotlib or seaborn not available. Cannot generate performance plot.")
        except Exception as e:
            logger.error(f"Error plotting performance: {e}")
            raise
