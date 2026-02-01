"""
Data collection and processing module for the Robo-Advisor.

This module handles fetching, processing, and managing market data from various sources.
"""

# Make the data package available for import
from .market_data import MarketDataManager

__all__ = ['MarketDataManager']
