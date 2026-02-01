"""
Mean Reversion Strategy.

This module implements a mean reversion trading strategy that identifies
overbought and oversold conditions based on price deviations from a moving average.
"""

from typing import Dict, Any, Optional
import numpy as np
import pandas as pd
from .base import BaseStrategy

class MeanReversion(BaseStrategy):
    """
    Mean Reversion Strategy.
    
    This strategy generates signals based on price deviations from a moving average:
    - Buy when price is significantly below the moving average (oversold)
    - Sell when price is significantly above the moving average (overbought)
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the MeanReversion strategy.
        
        Args:
            config: Configuration dictionary with strategy parameters
        """
        super().__init__(config)
        self.name = "MeanReversion"
        self.window = 20  # Default lookback window for moving average
        self.std_dev = 2.0  # Default number of standard deviations for bands
        
        if config:
            self.window = config.get('window', self.window)
            self.std_dev = config.get('std_dev', self.std_dev)
    
    def calculate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        Calculate trading signals based on mean reversion strategy.
        
        Args:
            data: DataFrame with price data (must contain 'close' column)
            
        Returns:
            Series with trading signals (1 for buy, -1 for sell, 0 for hold)
        """
        if 'close' not in data.columns:
            raise ValueError("Input data must contain 'close' column")
            
        # Calculate moving average and standard deviation
        data['ma'] = data['close'].rolling(window=self.window).mean()
        data['std'] = data['close'].rolling(window=self.window).std()
        
        # Calculate upper and lower bands
        data['upper_band'] = data['ma'] + (self.std_dev * data['std'])
        data['lower_band'] = data['ma'] - (self.std_dev * data['std'])
        
        # Generate signals
        signals = pd.Series(0, index=data.index)
        signals[data['close'] < data['lower_band']] = 1  # Buy signal
        signals[data['close'] > data['upper_band']] = -1  # Sell signal
        
        return signals
    
    def update_parameters(self, params: Dict[str, Any]) -> None:
        """
        Update strategy parameters.
        
        Args:
            params: Dictionary of parameters to update
        """
        if 'window' in params:
            self.window = params['window']
        if 'std_dev' in params:
            self.std_dev = params['std_dev']
    
    def get_parameters(self) -> Dict[str, Any]:
        """
        Get current strategy parameters.
        
        Returns:
            Dictionary of current parameters
        """
        return {
            'window': self.window,
            'std_dev': self.std_dev
        }
