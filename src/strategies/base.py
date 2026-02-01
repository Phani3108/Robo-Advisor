"""
Base strategy class for all trading strategies.

This module defines the abstract base class that all trading strategies must implement.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Tuple
import pandas as pd

class BaseStrategy(ABC):
    """
    Abstract base class for all trading strategies.
    
    All strategies must implement the methods defined in this class.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the strategy.
        
        Args:
            config: Strategy configuration parameters
        """
        self.config = config or {}
        self.name = self.__class__.__name__
        self.initialized = False
    
    @abstractmethod
    def initialize(self, data: pd.DataFrame) -> None:
        """
        Initialize the strategy with historical data.
        
        Args:
            data: Historical price/volume data
        """
        pass
    
    @abstractmethod
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        Generate trading signals based on the strategy rules.
        
        Args:
            data: Market data (OHLCV)
            
        Returns:
            pd.Series: Trading signals (1 for buy, -1 for sell, 0 for hold)
        """
        pass
    
    @abstractmethod
    def get_parameters(self) -> Dict[str, Any]:
        """
        Get the current strategy parameters.
        
        Returns:
            dict: Strategy parameters
        """
        pass
    
    @abstractmethod
    def update_parameters(self, params: Dict[str, Any]) -> None:
        """
        Update strategy parameters.
        
        Args:
            params: New parameter values
        """
        pass
    
    def get_name(self) -> str:
        """
        Get the name of the strategy.
        
        Returns:
            str: Strategy name
        """
        return self.name
    
    def is_initialized(self) -> bool:
        """
        Check if the strategy has been initialized.
        
        Returns:
            bool: True if initialized, False otherwise
        """
        return self.initialized
    
    def get_signal_strength(self, data: pd.DataFrame) -> pd.Series:
        """
        Get the strength of the trading signal (optional).
        
        This can be overridden by subclasses to provide signal strength information.
        By default, returns absolute values of the signals.
        
        Args:
            data: Market data (OHLCV)
            
        Returns:
            pd.Series: Signal strengths (0 to 1)
        """
        signals = self.generate_signals(data)
        return signals.abs()
