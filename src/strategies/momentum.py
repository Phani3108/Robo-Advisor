"""
Momentum Strategy.

This module implements a momentum-based trading strategy that identifies
assets with strong upward or downward price momentum and generates signals
based on the strength and direction of the trend.
"""

from typing import Dict, Any, Optional
import numpy as np
import pandas as pd
from .base import BaseStrategy

class MomentumStrategy(BaseStrategy):
    """
    Momentum Strategy.
    
    This strategy generates signals based on price momentum:
    - Buy when momentum is strongly positive
    - Sell when momentum is strongly negative
    - Hold otherwise
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the MomentumStrategy.
        
        Args:
            config: Configuration dictionary with strategy parameters
        """
        super().__init__(config)
        self.name = "MomentumStrategy"
        self.window = 14  # Default lookback window for momentum calculation
        self.threshold = 0.02  # Minimum momentum threshold for signals
        
        if config:
            self.window = config.get('window', self.window)
            self.threshold = config.get('threshold', self.threshold)
    
    def calculate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        Calculate trading signals based on momentum strategy.
        
        Args:
            data: DataFrame with price data (must contain 'close' column)
            
        Returns:
            Series with trading signals (1 for buy, -1 for sell, 0 for hold)
        """
        if 'close' not in data.columns:
            raise ValueError("Input data must contain 'close' column")
            
        # Calculate momentum as percentage change over the lookback window
        momentum = data['close'].pct_change(periods=self.window)
        
        # Generate signals based on momentum crossing thresholds
        signals = pd.Series(0, index=data.index)
        signals[momentum > self.threshold] = 1  # Buy signal
        signals[momentum < -self.threshold] = -1  # Sell signal
        
        return signals
    
    def update_parameters(self, params: Dict[str, Any]) -> None:
        """
        Update strategy parameters.
        
        Args:
            params: Dictionary of parameters to update
        """
        if 'window' in params:
            self.window = params['window']
        if 'threshold' in params:
            self.threshold = params['threshold']
    
    def get_parameters(self) -> Dict[str, Any]:
        """
        Get current strategy parameters.
        
        Returns:
            Dictionary of current parameters
        """
        return {
            'window': self.window,
            'threshold': self.threshold
        }
