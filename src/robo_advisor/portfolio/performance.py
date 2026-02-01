"""
Portfolio performance tracking and analysis.

This module provides the PortfolioPerformance class for tracking and analyzing
the performance of an investment portfolio over time.
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
from pandas import DataFrame, Series

# Set up logger
logger = logging.getLogger(__name__)


class PortfolioPerformance:
    """
    A class for tracking and analyzing portfolio performance over time.
    
    This class maintains a history of portfolio values and provides methods
    for calculating various performance metrics.
    """
    
    def __init__(self):
        """Initialize the PortfolioPerformance tracker."""
        self._equity_curve = pd.Series(dtype=float)
        self._returns = pd.Series(dtype=float)
        self._dates = []
        self._values = []
        self._last_value = None
        self._last_date = None
    
    def __repr__(self) -> str:
        """Return a string representation of the performance tracker."""
        return (
            f"<{self.__class__.__name__} "
            f"periods={len(self._equity_curve)}, "
            f"from={self._equity_curve.index.min().date() if not self._equity_curve.empty else 'N/A'}, "
            f"to={self._equity_curve.index.max().date() if not self._equity_curve.empty else 'N/A'}>"
        )
    
    @property
    def equity_curve(self) -> Series:
        """Get the historical equity curve as a pandas Series."""
        return self._equity_curve
    
    @property
    def returns(self) -> Series:
        """Get the historical returns as a pandas Series."""
        return self._returns
    
    def update(self, value: float, timestamp: Optional[datetime] = None) -> None:
        """
        Update the performance tracker with a new portfolio value.
        
        Args:
            value: The current portfolio value.
            timestamp: The timestamp of the update. Default is current time.
        """
        if timestamp is None:
            timestamp = datetime.now()
            
        # Skip if value hasn't changed and we have at least one value
        if self._last_value is not None and value == self._last_value:
            return
            
        # Store the raw data
        self._dates.append(timestamp)
        self._values.append(value)
        
        # Update the equity curve
        self._equity_curve = pd.Series(self._values, index=pd.DatetimeIndex(self._dates))
        
        # Calculate returns if we have at least two values
        if len(self._values) >= 2:
            self._returns = self._equity_curve.pct_change().dropna()
        
        # Update the last values
        self._last_value = value
        self._last_date = timestamp
    
    def calculate_metrics(self, risk_free_rate: float = 0.0) -> Dict[str, float]:
        """
        Calculate performance metrics for the portfolio.
        
        Args:
            risk_free_rate: The risk-free rate of return. Default is 0.0.
            
        Returns:
            A dictionary of performance metrics.
        """
        if len(self._returns) < 2:
            return {}
            
        # Basic metrics
        total_return = (self._equity_curve.iloc[-1] / self._equity_curve.iloc[0]) - 1
        cagr = self._calculate_cagr()
        
        # Risk metrics
        volatility = self._returns.std() * np.sqrt(252)  # Annualized
        max_drawdown = self._calculate_max_drawdown()
        
        # Risk-adjusted returns
        sharpe_ratio = self._calculate_sharpe_ratio(risk_free_rate)
        sortino_ratio = self._calculate_sortino_ratio(risk_free_rate)
        
        # Other metrics
        win_rate = (self._returns > 0).mean()
        avg_win = self._returns[self._returns > 0].mean()
        avg_loss = self._returns[self._returns < 0].mean()
        profit_factor = -avg_win / avg_loss if avg_loss != 0 else float('inf')
        
        return {
            'total_return': total_return,
            'cagr': cagr,
            'volatility': volatility,
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'start_date': self._equity_curve.index[0],
            'end_date': self._equity_curve.index[-1],
            'periods': len(self._returns)
        }
    
    def _calculate_cagr(self) -> float:
        """Calculate the Compound Annual Growth Rate (CAGR)."""
        if len(self._equity_curve) < 2:
            return 0.0
            
        start_value = self._equity_curve.iloc[0]
        end_value = self._equity_curve.iloc[-1]
        years = (self._equity_curve.index[-1] - self._equity_curve.index[0]).days / 365.25
        
        if years <= 0 or start_value == 0:
            return 0.0
            
        return (end_value / start_value) ** (1 / years) - 1
    
    def _calculate_sharpe_ratio(self, risk_free_rate: float = 0.0) -> float:
        """Calculate the annualized Sharpe ratio."""
        if len(self._returns) < 2:
            return 0.0
            
        excess_returns = self._returns - (risk_free_rate / 252)  # Daily risk-free rate
        sharpe = np.sqrt(252) * excess_returns.mean() / (self._returns.std() + 1e-9)
        return sharpe
    
    def _calculate_sortino_ratio(self, risk_free_rate: float = 0.0) -> float:
        """Calculate the annualized Sortino ratio."""
        if len(self._returns) < 2:
            return 0.0
            
        excess_returns = self._returns - (risk_free_rate / 252)  # Daily risk-free rate
        downside_returns = excess_returns[excess_returns < 0]
        
        if len(downside_returns) == 0:
            return float('inf')
            
        downside_std = downside_returns.std()
        sortino = np.sqrt(252) * excess_returns.mean() / (downside_std + 1e-9)
        return sortino
    
    def _calculate_max_drawdown(self) -> float:
        """Calculate the maximum drawdown."""
        if len(self._equity_curve) < 2:
            return 0.0
            
        # Calculate the running maximum
        running_max = self._equity_curve.cummax()
        
        # Calculate drawdowns
        drawdowns = (self._equity_curve - running_max) / running_max
        
        # Return the maximum drawdown (as a positive number)
        return abs(drawdowns.min()) if not drawdowns.empty else 0.0
    
    def get_drawdowns(self) -> Series:
        """
        Calculate the drawdown series.
        
        Returns:
            A pandas Series of drawdowns.
        """
        if len(self._equity_curve) < 2:
            return pd.Series()
            
        running_max = self._equity_curve.cummax()
        drawdowns = (self._equity_curve - running_max) / running_max
        return drawdowns
    
    def get_rolling_volatility(self, window: int = 21) -> Series:
        """
        Calculate rolling volatility.
        
        Args:
            window: The window size in trading days. Default is 21 (approx. 1 month).
            
        Returns:
            A pandas Series of rolling volatility.
        """
        if len(self._returns) < window:
            return pd.Series()
            
        return self._returns.rolling(window=window).std() * np.sqrt(252)  # Annualized
    
    def get_rolling_sharpe(self, window: int = 21, risk_free_rate: float = 0.0) -> Series:
        """
        Calculate rolling Sharpe ratio.
        
        Args:
            window: The window size in trading days. Default is 21 (approx. 1 month).
            risk_free_rate: The annual risk-free rate. Default is 0.0.
            
        Returns:
            A pandas Series of rolling Sharpe ratios.
        """
        if len(self._returns) < window:
            return pd.Series()
            
        # Calculate excess returns (daily)
        excess_returns = self._returns - (risk_free_rate / 252)
        
        # Calculate rolling mean and std
        rolling_mean = excess_returns.rolling(window=window).mean()
        rolling_std = self._returns.rolling(window=window).std()
        
        # Calculate annualized Sharpe ratio
        sharpe = np.sqrt(252) * rolling_mean / (rolling_std + 1e-9)
        return sharpe
