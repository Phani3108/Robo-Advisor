"""
Risk management implementation for the Robo-Advisor.

This module provides the RiskManager class which is responsible for assessing,
monitoring, and managing investment risks across different asset classes and strategies.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any, Tuple
from loguru import logger

from utils.config import load_config

class RiskManager:
    """
    Manages investment risks by monitoring positions, calculating risk metrics,
    and enforcing risk management rules.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the RiskManager.
        
        Args:
            config: Configuration dictionary. If None, loads default config.
        """
        self.config = config or load_config()
        self.risk_config = self.config.get('risk', {})
        
        # Initialize risk metrics
        self.risk_metrics = {
            'max_position_size': self.risk_config.get('max_position_size', 0.1),  # 10% of portfolio
            'max_daily_loss': self.risk_config.get('max_daily_loss', 0.02),  # 2% of portfolio
            'max_drawdown': self.risk_config.get('max_drawdown', 0.15),  # 15% max drawdown
            'stop_loss': self.risk_config.get('stop_loss', 0.05),  # 5% stop loss
            'take_profit': self.risk_config.get('take_profit', 0.10),  # 10% take profit
            'max_leverage': self.risk_config.get('max_leverage', 1.0),  # No leverage by default
            'volatility_threshold': self.risk_config.get('volatility_threshold', 0.3),  # 30% annualized vol
            'sector_exposure': self.risk_config.get('sector_exposure', 0.3),  # Max 30% per sector
            'asset_allocation': self.risk_config.get('asset_allocation', {})  # Target asset allocation
        }
        
        # Track daily metrics
        self.daily_metrics = {
            'date': datetime.utcnow().date(),
            'starting_equity': 0.0,
            'max_equity': 0.0,
            'daily_pnl': 0.0,
            'drawdown': 0.0,
            'positions': {}
        }
        
        logger.info("RiskManager initialized")
    
    def update_daily_metrics(self, portfolio_value: float) -> None:
        """
        Update daily risk metrics.
        
        Args:
            portfolio_value: Current total portfolio value
        """
        today = datetime.utcnow().date()
        
        # Reset metrics for a new day
        if today != self.daily_metrics['date']:
            self.daily_metrics = {
                'date': today,
                'starting_equity': portfolio_value,
                'max_equity': portfolio_value,
                'daily_pnl': 0.0,
                'drawdown': 0.0,
                'positions': {}
            }
        else:
            # Update max equity and drawdown for the current day
            self.daily_metrics['max_equity'] = max(
                self.daily_metrics['max_equity'], 
                portfolio_value
            )
            
            # Calculate drawdown from the day's peak
            self.daily_metrics['drawdown'] = (
                self.daily_metrics['max_equity'] - portfolio_value
            ) / self.daily_metrics['max_equity']
            
            # Update daily P&L
            self.daily_metrics['daily_pnl'] = (
                portfolio_value - self.daily_metrics['starting_equity']
            )
    
    def check_position_risk(
        self, 
        symbol: str, 
        quantity: float, 
        price: float, 
        portfolio_value: float,
        current_positions: Dict[str, Dict[str, float]]
    ) -> Dict[str, Any]:
        """
        Check if a new position would violate any risk parameters.
        
        Args:
            symbol: Asset symbol
            quantity: Number of shares/units
            price: Price per unit
            portfolio_value: Total portfolio value
            current_positions: Dictionary of current positions
            
        Returns:
            dict: Risk assessment with 'allowed' flag and 'reason' if not allowed
        """
        position_value = abs(quantity) * price
        position_size = position_value / portfolio_value if portfolio_value > 0 else 0
        
        # Check maximum position size
        if position_size > self.risk_metrics['max_position_size']:
            return {
                'allowed': False,
                'reason': f"Position size {position_size:.2%} exceeds maximum {self.risk_metrics['max_position_size']:.2%}"
            }
        
        # Check sector exposure (simplified example)
        # In a real implementation, you would map symbols to sectors
        sector_exposure = self._calculate_sector_exposure(symbol, position_value, current_positions, portfolio_value)
        if sector_exposure > self.risk_metrics['sector_exposure']:
            return {
                'allowed': False,
                'reason': f"Sector exposure {sector_exposure:.2%} exceeds maximum {self.risk_metrics['sector_exposure']:.2%}"
            }
        
        # Check if this would exceed maximum daily loss
        potential_loss = self._estimate_potential_loss(symbol, quantity, price, current_positions)
        if potential_loss > (portfolio_value * self.risk_metrics['max_daily_loss']):
            return {
                'allowed': False,
                'reason': f"Potential loss {potential_loss:.2f} exceeds daily limit {portfolio_value * self.risk_metrics['max_daily_loss']:.2f}"
            }
        
        return {'allowed': True, 'reason': 'Within risk limits'}
    
    def _calculate_sector_exposure(
        self, 
        symbol: str, 
        position_value: float, 
        current_positions: Dict[str, Dict[str, float]],
        portfolio_value: float
    ) -> float:
        """
        Calculate exposure to a specific sector.
        
        This is a simplified example. In a real implementation, you would:
        1. Map symbols to sectors/industries
        2. Calculate total exposure to each sector
        3. Return the exposure for the sector of the given symbol
        
        Args:
            symbol: Asset symbol
            position_value: Value of the new position
            current_positions: Dictionary of current positions
            portfolio_value: Total portfolio value
            
        Returns:
            float: Sector exposure as a percentage of portfolio
        """
        # This is a placeholder. In a real implementation, you would:
        # 1. Map symbols to sectors (e.g., using a database or API)
        # 2. Calculate total exposure to each sector
        # 3. Return the exposure for the symbol's sector
        
        # For now, we'll just return a dummy value
        return 0.1  # 10% sector exposure
    
    def _estimate_potential_loss(
        self, 
        symbol: str, 
        quantity: float, 
        price: float, 
        current_positions: Dict[str, Dict[str, float]]
    ) -> float:
        """
        Estimate potential loss for a position using Value at Risk (VaR) or similar.
        
        Args:
            symbol: Asset symbol
            quantity: Number of shares/units
            price: Price per unit
            current_positions: Dictionary of current positions
            
        Returns:
            float: Estimated potential loss
        """
        # This is a simplified example. In a real implementation, you would:
        # 1. Calculate historical volatility
        # 2. Use VaR or CVaR to estimate potential loss
        # 3. Consider correlations with other positions
        
        # For now, we'll use a simple stop-loss based approach
        position_value = abs(quantity) * price
        return position_value * self.risk_metrics['stop_loss']
    
    def generate_risk_report(self, portfolio: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a comprehensive risk report for the portfolio.
        
        Args:
            portfolio: Portfolio data including positions and values
            
        Returns:
            dict: Risk report with various metrics and assessments
        """
        report = {
            'timestamp': datetime.utcnow().isoformat(),
            'portfolio_value': 0.0,
            'risk_metrics': {},
            'position_risks': [],
            'sector_exposures': {},
            'asset_allocation': {},
            'stress_test_results': {}
        }
        
        # Calculate portfolio value
        portfolio_value = sum(
            pos['market_value'] 
            for account in portfolio.get('accounts', {}).values() 
            for pos in account.get('positions', {}).values()
        )
        
        report['portfolio_value'] = portfolio_value
        
        # Calculate position-level risks
        for account_id, account in portfolio.get('accounts', {}).items():
            for symbol, position in account.get('positions', {}).items():
                if position.get('quantity', 0) == 0:
                    continue
                    
                position_value = position.get('market_value', 0)
                position_size = position_value / portfolio_value if portfolio_value > 0 else 0
                
                report['position_risks'].append({
                    'account': account_id,
                    'symbol': symbol,
                    'quantity': position.get('quantity', 0),
                    'avg_price': position.get('avg_price', 0),
                    'market_price': position.get('market_price', 0),
                    'market_value': position_value,
                    'unrealized_pnl': position.get('unrealized_pnl', 0),
                    'position_size': position_size,
                    'stop_loss': position.get('avg_price', 0) * (1 - self.risk_metrics['stop_loss']),
                    'take_profit': position.get('avg_price', 0) * (1 + self.risk_metrics['take_profit']),
                    'risk_reward_ratio': self.risk_metrics['take_profit'] / self.risk_metrics['stop_loss']
                })
        
        # Calculate sector exposures (simplified)
        report['sector_exposures'] = self._calculate_sector_exposures(portfolio)
        
        # Calculate asset allocation
        report['asset_allocation'] = self._calculate_asset_allocation(portfolio)
        
        # Run stress tests
        report['stress_test_results'] = self._run_stress_tests(portfolio)
        
        # Check risk limits
        report['risk_metrics'] = self._check_risk_limits(report)
        
        return report
    
    def _calculate_sector_exposures(self, portfolio: Dict[str, Any]) -> Dict[str, float]:
        """Calculate portfolio exposure to different sectors."""
        # This is a placeholder. In a real implementation, you would:
        # 1. Map symbols to sectors
        # 2. Calculate total exposure to each sector
        
        return {
            'technology': 0.35,
            'financials': 0.25,
            'healthcare': 0.15,
            'consumer': 0.15,
            'other': 0.10
        }
    
    def _calculate_asset_allocation(self, portfolio: Dict[str, Any]) -> Dict[str, float]:
        """Calculate current asset allocation."""
        # This is a placeholder. In a real implementation, you would:
        # 1. Categorize assets (stocks, bonds, cash, crypto, etc.)
        # 2. Calculate allocation percentages
        
        return {
            'equities': 0.60,
            'fixed_income': 0.20,
            'crypto': 0.10,
            'cash': 0.10
        }
    
    def _run_stress_tests(self, portfolio: Dict[str, Any]) -> Dict[str, Any]:
        """Run stress tests on the portfolio."""
        # This is a placeholder. In a real implementation, you would:
        # 1. Simulate market crashes (e.g., -10%, -20%, -30%)
        # 2. Simulate interest rate changes
        # 3. Simulate sector-specific shocks
        
        return {
            'market_crash_10': {'impact': -0.15, 'liquidity_impact': 'low'},
            'market_crash_20': {'impact': -0.30, 'liquidity_impact': 'medium'},
            'interest_rate_up_1': {'impact': -0.05, 'liquidity_impact': 'low'},
            'sector_shock_tech': {'impact': -0.10, 'liquidity_impact': 'medium'}
        }
    
    def _check_risk_limits(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """Check if any risk limits are being violated."""
        risk_metrics = {
            'max_position_size_violations': [],
            'sector_exposure_violations': [],
            'drawdown_warning': False,
            'liquidity_concerns': False
        }
        
        # Check position size limits
        for position in report.get('position_risks', []):
            if position['position_size'] > self.risk_metrics['max_position_size']:
                risk_metrics['max_position_size_violations'].append({
                    'symbol': position['symbol'],
                    'position_size': position['position_size'],
                    'limit': self.risk_metrics['max_position_size']
                })
        
        # Check sector exposure limits
        for sector, exposure in report.get('sector_exposures', {}).items():
            if exposure > self.risk_metrics['sector_exposure']:
                risk_metrics['sector_exposure_violations'].append({
                    'sector': sector,
                    'exposure': exposure,
                    'limit': self.risk_metrics['sector_exposure']
                })
        
        # Check drawdown
        if 'drawdown' in self.daily_metrics and self.daily_metrics['drawdown'] > self.risk_metrics['max_drawdown']:
            risk_metrics['drawdown_warning'] = True
        
        return risk_metrics
    
    def generate_risk_limits(self) -> Dict[str, Any]:
        """
        Generate recommended risk limits based on current market conditions.
        
        Returns:
            dict: Recommended risk limits
        """
        # This is a simplified example. In a real implementation, you would:
        # 1. Analyze market volatility
        # 2. Consider portfolio composition
        # 3. Adjust risk parameters accordingly
        
        return {
            'max_position_size': 0.1,  # 10% of portfolio
            'max_daily_loss': 0.02,    # 2% of portfolio
            'max_drawdown': 0.15,      # 15% max drawdown
            'stop_loss': 0.05,         # 5% stop loss
            'take_profit': 0.10,       # 10% take profit
            'max_leverage': 1.0,       # No leverage
            'volatility_threshold': 0.3,  # 30% annualized vol
            'sector_exposure': 0.3,    # Max 30% per sector
            'recommended_actions': [
                'Reduce position sizes in high-volatility assets',
                'Diversify across uncorrelated assets',
                'Consider adding hedge positions'
            ]
        }
