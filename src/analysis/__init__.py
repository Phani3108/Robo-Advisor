"""
Portfolio analysis and management for the Robo-Advisor.

This module provides functionality to track, analyze, and manage investment portfolios
across different asset classes and brokers.
"""

# Make the analysis package available for import
from .portfolio import PortfolioManager, PortfolioAnalyzer

__all__ = ['PortfolioManager', 'PortfolioAnalyzer']
