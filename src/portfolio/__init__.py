"""
Portfolio management for the Robo-Advisor.

This module provides functionality to manage investment portfolios, including
position tracking, transaction management, portfolio analytics, and performance
reporting.
"""

# Make the portfolio package available for import
from .manager import PortfolioManager
from .position import Position
from .transaction import Transaction
from .performance import (
    PortfolioPerformance,
    calculate_returns,
    calculate_sharpe_ratio,
    calculate_max_drawdown
)

__all__ = [
    'PortfolioManager',
    'Position',
    'Transaction',
    'PortfolioPerformance',
    'calculate_returns',
    'calculate_sharpe_ratio',
    'calculate_max_drawdown'
]
