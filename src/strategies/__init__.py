"""
Trading strategies for the Robo-Advisor.

This module contains various trading strategies that can be used by the robo-advisor
to generate buy/sell signals based on technical indicators, machine learning models,
or other quantitative methods.
"""

# Make the strategies package available for import
from .base import BaseStrategy
from .moving_average import MovingAverageCrossover
from .mean_reversion import MeanReversion
from .momentum import MomentumStrategy
from .machine_learning import MLStrategy

__all__ = [
    'BaseStrategy',
    'MovingAverageCrossover',
    'MeanReversion',
    'MomentumStrategy',
    'MLStrategy'
]
