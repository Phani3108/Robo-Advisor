"""
Robo-Advisor: An AI-powered investment advisor

This package provides tools for algorithmic trading, portfolio management,
and financial analysis. It supports multiple brokers and provides a unified
interface for automated trading strategies.
"""

__version__ = "0.1.0"
__author__ = "Robo-Advisor Team"
__email__ = "support@robo-advisor.ai"
__license__ = "MIT"

# Import main components to make them available at the package level
from .cli import main
from .portfolio import PortfolioManager
from .analysis import PortfolioAnalyzer
from .risk import RiskManager

__all__ = [
    'PortfolioManager',
    'PortfolioAnalyzer',
    'RiskManager',
    'main'
]
