"""
Machine Learning Strategy.

This module implements a machine learning-based trading strategy that uses
various ML models to predict price movements and generate trading signals.
"""

from typing import Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler

from .base import BaseStrategy

class MLStrategy(BaseStrategy):
    """
    Machine Learning Strategy.
    
    This strategy uses machine learning models to generate trading signals
    based on various technical indicators and price patterns.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the MLStrategy.
        
        Args:
            config: Configuration dictionary with strategy parameters
        """
        super().__init__(config)
        self.name = "MLStrategy"
        self.lookback = 20  # Default lookback window for features
        self.model = None
        self.scaler = StandardScaler()
        
        if config:
            self.lookback = config.get('lookback', self.lookback)
            self._initialize_model()
    
    def _initialize_model(self):
        """Initialize the machine learning model."""
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=5,
            random_state=42
        )
    
    def _prepare_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare features for the ML model.
        
        Args:
            data: DataFrame with price data
            
        Returns:
            DataFrame with engineered features
        """
        # Simple feature engineering
        features = pd.DataFrame(index=data.index)
        
        # Price returns
        features['returns'] = data['close'].pct_change()
        
        # Moving averages
        features['ma_5'] = data['close'].rolling(window=5).mean()
        features['ma_20'] = data['close'].rolling(window=20).mean()
        
        # Volatility
        features['volatility'] = data['close'].pct_change().rolling(window=self.lookback).std()
        
        # Drop NaN values
        features = features.dropna()
        
        return features
    
    def calculate_signals(self, data: pd.DataFrame) -> pd.Series:
        """
        Calculate trading signals using machine learning model.
        
        Args:
            data: DataFrame with price data (must contain 'close' column)
            
        Returns:
            Series with trading signals (1 for buy, -1 for sell, 0 for hold)
        """
        if 'close' not in data.columns:
            raise ValueError("Input data must contain 'close' column")
        
        # Prepare features
        features = self._prepare_features(data)
        
        # If no features could be generated, return neutral signals
        if features.empty:
            return pd.Series(0, index=data.index)
        
        # Generate predictions (dummy implementation - in practice, you'd train a model)
        # Here we're just using a simple rule for demonstration
        signals = pd.Series(0, index=features.index)
        signals[features['ma_5'] > features['ma_20']] = 1  # Buy when short MA > long MA
        signals[features['ma_5'] < features['ma_20']] = -1  # Sell when short MA < long MA
        
        # Ensure we have signals for all input data points
        signals = signals.reindex(data.index, fill_value=0)
        
        return signals
    
    def update_parameters(self, params: Dict[str, Any]) -> None:
        """
        Update strategy parameters.
        
        Args:
            params: Dictionary of parameters to update
        """
        if 'lookback' in params:
            self.lookback = params['lookback']
        
        # Reinitialize model if needed
        if any(param in params for param in ['n_estimators', 'max_depth']):
            self._initialize_model()
    
    def get_parameters(self) -> Dict[str, Any]:
        """
        Get current strategy parameters.
        
        Returns:
            Dictionary of current parameters
        """
        return {
            'lookback': self.lookback,
            'model_type': 'RandomForest',
            'n_estimators': 100,
            'max_depth': 5
        }
