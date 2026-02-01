"""
Moving Average Crossover Strategy.

This module implements a simple moving average crossover strategy that generates
buy signals when a short-term moving average crosses above a long-term moving average
and sell signals when the opposite occurs.
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, Tuple

from .base import BaseStrategy

class MovingAverageCrossover(BaseStrategy):
    """
    Moving Average Crossover Strategy.
    
    This strategy generates signals based on the crossover of two moving averages:
    - Buy when the short-term MA crosses above the long-term MA
    - Sell when the short-term MA crosses below the long-term MA
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the Moving Average Crossover strategy.
        
        Args:
            config: Strategy configuration parameters. Expected keys:
                   - short_window: Window for short-term moving average (default: 20)
                   - long_window: Window for long-term moving average (default: 50)
                   - price: Price field to use ('close', 'open', 'high', 'low', 'vwap') (default: 'close')
        """
        super().__init__(config)
        
        # Default parameters
        self.short_window = 20
        self.long_window = 50
        self.price_field = 'close'
        
        # Update with any provided configuration
        if config:
            self.short_window = config.get('short_window', self.short_window)
            self.long_window = config.get('long_window', self.long_window)
            self.price_field = config.get('price', self.price_field)
            
            # Validate parameters
            if self.short_window >= self.long_window:
                raise ValueError("short_window must be less than long_window")
        
        self.name = f"MovingAverageCrossover_{self.short_window}_{self.long_window}"
        self.initialized = False
        
        # Internal state
        self._short_ma = None
        self._long_ma = None
        self._prev_signal = 0
    
    def initialize(self, data: pd.DataFrame) -> None:
        """
        Initialize the strategy with historical data.
        
        Args:
            data: Historical price/volume data with columns: 'open', 'high', 'low', 'close', 'volume'
        """
        if self.price_field not in data.columns:
            raise ValueError(f"Price field '{self.price_field}' not found in data")
        
        # Calculate moving averages
        self._short_ma = data[self.price_field].rolling(window=self.short_window, min_periods=1).mean()
        self._long_ma = data[self.price_field].rolling(window=self.long_window, min_periods=1).mean()
        
        self.initialized = True
    
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        Generate trading signals based on moving average crossovers.
        
        Args:
            data: Market data (OHLCV)
            
        Returns:
            pd.Series: Trading signals (1 for buy, -1 for sell, 0 for hold)
        """
        if not self.initialized:
            self.initialize(data)
        
        # Ensure we have enough data
        if len(data) < self.long_window:
            return pd.Series(0, index=data.index)
        
        # Calculate moving averages if not already done
        if self._short_ma is None or self._long_ma is None:
            self._short_ma = data[self.price_field].rolling(window=self.short_window, min_periods=1).mean()
            self._long_ma = data[self.price_field].rolling(window=self.long_window, min_periods=1).mean()
        
        # Generate signals based on crossovers
        signals = pd.Series(0, index=data.index)
        
        # Buy signal: short MA crosses above long MA
        buy_signals = (self._short_ma > self._long_ma) & (self._short_ma.shift(1) <= self._long_ma.shift(1))
        
        # Sell signal: short MA crosses below long MA
        sell_signals = (self._short_ma < self._long_ma) & (self._short_ma.shift(1) >= self._long_ma.shift(1))
        
        # Set signals
        signals[buy_signals] = 1
        signals[sell_signals] = -1
        
        # Ensure we don't have multiple signals in a row (only take the first crossover)
        signals = signals.replace(to_replace=0, method='ffill')
        
        # No signal at the beginning
        signals.iloc[:self.long_window] = 0
        
        return signals
    
    def get_parameters(self) -> Dict[str, Any]:
        """
        Get the current strategy parameters.
        
        Returns:
            dict: Strategy parameters
        """
        return {
            'short_window': self.short_window,
            'long_window': self.long_window,
            'price_field': self.price_field,
            'strategy_name': self.name
        }
    
    def update_parameters(self, params: Dict[str, Any]) -> None:
        """
        Update strategy parameters.
        
        Args:
            params: New parameter values
        """
        if 'short_window' in params:
            self.short_window = int(params['short_window'])
        if 'long_window' in params:
            self.long_window = int(params['long_window'])
        if 'price' in params:
            self.price_field = str(params['price'])
        
        # Validate parameters
        if self.short_window >= self.long_window:
            raise ValueError("short_window must be less than long_window")
        
        # Reset state
        self._short_ma = None
        self._long_ma = None
        self.initialized = False
    
    def get_signal_strength(self, data: pd.DataFrame) -> pd.Series:
        """
        Get the strength of the trading signal based on the distance between MAs.
        
        Args:
            data: Market data (OHLCV)
            
        Returns:
            pd.Series: Signal strengths (0 to 1)
        """
        if not self.initialized:
            self.initialize(data)
        
        # Calculate moving averages if not already done
        if self._short_ma is None or self._long_ma is None:
            self._short_ma = data[self.price_field].rolling(window=self.short_window, min_periods=1).mean()
            self._long_ma = data[self.price_field].rolling(window=self.long_window, min_periods=1).mean()
        
        # Calculate the distance between MAs as a percentage of the long MA
        ma_distance = (self._short_ma - self._long_ma) / self._long_ma
        
        # Normalize to 0-1 range (sigmoid function)
        signal_strength = 1 / (1 + np.exp(-ma_distance * 10))  # Scaling factor of 10 for better sensitivity
        
        # No signal at the beginning
        signal_strength.iloc[:self.long_window] = 0
        
        return signal_strength
    
    def plot_signals(self, data: pd.DataFrame, ax_price=None, ax_signal=None):
        """
        Plot the price chart with buy/sell signals.
        
        Args:
            data: Market data (OHLCV)
            ax_price: Matplotlib axis for price chart (optional)
            ax_signal: Matplotlib axis for signal chart (optional)
            
        Returns:
            tuple: (fig, (ax1, ax2)) - Figure and axes objects
        """
        import matplotlib.pyplot as plt
        
        if not self.initialized:
            self.initialize(data)
        
        # Generate signals
        signals = self.generate_signals(data)
        
        # Create figure and axes if not provided
        if ax_price is None or ax_signal is None:
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), gridspec_kw={'height_ratios': [3, 1]})
        else:
            fig = ax_price.get_figure()
            ax1, ax2 = ax_price, ax_signal
        
        # Plot price and moving averages
        ax1.plot(data.index, data[self.price_field], label='Price', color='black', alpha=0.7)
        ax1.plot(data.index, self._short_ma, label=f'{self.short_window}-day MA', color='blue', alpha=0.7)
        ax1.plot(data.index, self._long_ma, label=f'{self.long_window}-day MA', color='orange', alpha=0.7)
        
        # Plot buy/sell signals
        buy_signals = signals[signals > 0]
        sell_signals = signals[signals < 0]
        
        ax1.scatter(buy_signals.index, data.loc[buy_signals.index, self.price_field], 
                   marker='^', color='green', label='Buy Signal', alpha=0.8, s=100)
        ax1.scatter(sell_signals.index, data.loc[sell_signals.index, self.price_field], 
                   marker='v', color='red', label='Sell Signal', alpha=0.8, s=100)
        
        # Add title and labels
        ax1.set_title(f'Moving Average Crossover Strategy ({self.short_window}/{self.long_window})')
        ax1.set_ylabel('Price')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Plot signal strength
        signal_strength = self.get_signal_strength(data)
        ax2.fill_between(data.index, 0, signal_strength, 
                        where=(signals > 0), 
                        color='green', alpha=0.3, label='Bullish')
        ax2.fill_between(data.index, -signal_strength, 0, 
                        where=(signals < 0), 
                        color='red', alpha=0.3, label='Bearish')
        
        ax2.axhline(0, color='black', linestyle='--', alpha=0.5)
        ax2.set_ylabel('Signal Strength')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        return fig, (ax1, ax2)
