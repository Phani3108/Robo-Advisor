"""
Risk management for the Robo-Advisor.

This module provides functionality to assess, monitor, and manage investment risks
across different asset classes and strategies.
"""

# Make the risk package available for import
from .manager import RiskManager

__all__ = ['RiskManager']
