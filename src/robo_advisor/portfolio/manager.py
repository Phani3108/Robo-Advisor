"""
Portfolio management functionality.

This module provides the PortfolioManager class for managing investment portfolios,
including position tracking, transaction management, and performance analysis.
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Set, Tuple, Union

import numpy as np
import pandas as pd
from pandas import DataFrame, Series

from .position import Position
from .transaction import Transaction
from .performance import PortfolioPerformance

# Set up logger
logger = logging.getLogger(__name__)


class PortfolioManager:
    """
    A class for managing an investment portfolio.
    
    This class provides methods for tracking positions, executing transactions,
    and analyzing portfolio performance.
    
    Args:
        initial_cash: The initial cash balance of the portfolio. Default is 1,000,000.
        name: The name of the portfolio. Default is "My Portfolio".
    """
    
    def __init__(self, initial_cash: float = 1_000_000.0, name: str = "My Portfolio"):
        """Initialize the PortfolioManager."""
        self.name = name
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.positions: Dict[str, Position] = {}
        self.transactions: List[Transaction] = []
        self.performance = PortfolioPerformance()
        self._position_history = []
        self._last_update = None
        
        logger.info(f"Initialized portfolio '{self.name}' with ${initial_cash:,.2f}")
    
    def __repr__(self) -> str:
        """Return a string representation of the portfolio."""
        return f"<PortfolioManager(name='{self.name}', cash=${self.cash:,.2f}, positions={len(self.positions)})>"
    
    @property
    def value(self) -> float:
        """Calculate the total value of the portfolio (cash + positions)."""
        return self.cash + sum(pos.market_value for pos in self.positions.values())
    
    @property
    def equity_curve(self) -> pd.Series:
        """Get the historical equity curve of the portfolio."""
        return self.performance.equity_curve
    
    def get_returns(self) -> pd.Series:
        """
        Get the historical returns of the portfolio.
        
        Returns:
            A pandas Series of daily returns.
        """
        return self.performance.returns
    
    def add_cash(self, amount: float) -> None:
        """
        Add cash to the portfolio.
        
        Args:
            amount: The amount of cash to add.
            
        Raises:
            ValueError: If amount is negative.
        """
        if amount < 0:
            raise ValueError("Amount must be positive.")
            
        self.cash += amount
        logger.info(f"Added ${amount:,.2f} to portfolio. New cash balance: ${self.cash:,.2f}")
    
    def remove_cash(self, amount: float) -> None:
        """
        Remove cash from the portfolio.
        
        Args:
            amount: The amount of cash to remove.
            
        Raises:
            ValueError: If amount is negative or exceeds available cash.
        """
        if amount < 0:
            raise ValueError("Amount must be positive.")
        if amount > self.cash:
            raise ValueError("Insufficient cash.")
            
        self.cash -= amount
        logger.info(f"Removed ${amount:,.2f} from portfolio. New cash balance: ${self.cash:,.2f}")
    
    def execute_order(
        self,
        symbol: str,
        quantity: float,
        price: float,
        timestamp: Optional[datetime] = None,
        commission: float = 0.0,
        **kwargs
    ) -> Transaction:
        """
        Execute a trade order.
        
        Args:
            symbol: The trading symbol of the asset.
            quantity: The number of shares/units to trade.
                     Positive for buy, negative for sell.
            price: The price per share/unit.
            timestamp: The timestamp of the trade. Default is current time.
            commission: The commission/fee for the trade. Default is 0.0.
            **kwargs: Additional trade metadata.
            
        Returns:
            The executed Transaction object.
            
        Raises:
            ValueError: If the order cannot be executed.
        """
        if timestamp is None:
            timestamp = datetime.now()
            
        # Calculate total cost (negative for sells)
        total_cost = quantity * price
        
        # Handle buy order
        if quantity > 0:
            if self.cash < (total_cost + commission):
                raise ValueError("Insufficient cash for purchase.")
                
            self.cash -= (total_cost + commission)
            
            # Add or update position
            if symbol in self.positions:
                self.positions[symbol].add_shares(quantity, price, commission)
            else:
                self.positions[symbol] = Position(
                    symbol=symbol,
                    quantity=quantity,
                    cost_basis=price,
                    commission=commission
                )
                
        # Handle sell order
        elif quantity < 0:
            if symbol not in self.positions:
                raise ValueError(f"No position found for {symbol}.")
                
            position = self.positions[symbol]
            
            if abs(quantity) > position.quantity:
                raise ValueError("Insufficient shares to sell.")
                
            # Update position
            if abs(quantity) == position.quantity:
                # Close the entire position
                total_cost = position.quantity * price
                self.cash += (total_cost - commission)
                del self.positions[symbol]
            else:
                # Partially close the position
                self.cash += (abs(quantity) * price - commission)
                position.remove_shares(abs(quantity), price, commission)
                
        # Record the transaction
        transaction = Transaction(
            symbol=symbol,
            quantity=quantity,
            price=price,
            timestamp=timestamp,
            commission=commission,
            **kwargs
        )
        
        self.transactions.append(transaction)
        
        # Update performance metrics
        self.performance.update(self.value, timestamp)
        
        logger.info(
            f"Executed {'BUY' if quantity > 0 else 'SELL'} order: "
            f"{abs(quantity):,.2f} shares of {symbol} @ ${price:,.2f} "
            f"(Total: ${abs(total_cost):,.2f}, Commission: ${commission:,.2f})"
        )
        
        return transaction
    
    def update_prices(self, prices: Dict[str, float], timestamp: Optional[datetime] = None) -> None:
        """
        Update the market prices of all positions.
        
        Args:
            prices: A dictionary mapping symbols to their current market prices.
            timestamp: The timestamp of the price update. Default is current time.
        """
        if timestamp is None:
            timestamp = datetime.now()
            
        for symbol, price in prices.items():
            if symbol in self.positions:
                self.positions[symbol].update_price(price)
                
        # Update performance metrics
        self.performance.update(self.value, timestamp)
        self._last_update = timestamp
    
    def get_position(self, symbol: str) -> Optional[Position]:
        """
        Get the current position for a symbol.
        
        Args:
            symbol: The trading symbol.
            
        Returns:
            The Position object if found, None otherwise.
        """
        return self.positions.get(symbol)
    
    def get_positions(self) -> Dict[str, Position]:
        """
        Get all current positions.
        
        Returns:
            A dictionary mapping symbols to Position objects.
        """
        return self.positions.copy()
    
    def get_transactions(self) -> List[Transaction]:
        """
        Get all executed transactions.
        
        Returns:
            A list of Transaction objects.
        """
        return self.transactions.copy()
    
    def get_performance_metrics(self) -> Dict[str, float]:
        """
        Calculate performance metrics for the portfolio.
        
        Returns:
            A dictionary of performance metrics.
        """
        return self.performance.calculate_metrics()
    
    def reset(self) -> None:
        """Reset the portfolio to its initial state."""
        self.cash = self.initial_cash
        self.positions = {}
        self.transactions = []
        self.performance = PortfolioPerformance()
        self._position_history = []
        self._last_update = None
        
        logger.info(f"Reset portfolio '{self.name}' to initial state")
