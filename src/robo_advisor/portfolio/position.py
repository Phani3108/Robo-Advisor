"""
Position management functionality.

This module provides the Position class for managing individual positions in a portfolio.
"""

import logging
from datetime import datetime
from typing import Optional, Tuple

# Set up logger
logger = logging.getLogger(__name__)


class Position:
    """
    A class representing a position in a portfolio.
    
    This class tracks the quantity, cost basis, and market value of a position,
    as well as any realized and unrealized P&L.
    
    Args:
        symbol: The trading symbol of the asset.
        quantity: The number of shares/units in the position.
        cost_basis: The average cost per share/unit.
        commission: The total commission paid for the position.
        timestamp: The timestamp when the position was opened.
    """
    
    def __init__(
        self,
        symbol: str,
        quantity: float,
        cost_basis: float,
        commission: float = 0.0,
        timestamp: Optional[datetime] = None,
    ):
        """Initialize the Position."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive.")
            
        self.symbol = symbol.upper()
        self.quantity = quantity
        self.cost_basis = cost_basis
        self.commission = commission
        self.timestamp = timestamp or datetime.now()
        self._market_price = cost_basis
        self._last_update = self.timestamp
        
        logger.debug(
            f"Opened position: {self.quantity} shares of {self.symbol} @ ${self.cost_basis:.2f}"
        )
    
    def __repr__(self) -> str:
        """Return a string representation of the position."""
        return (
            f"<Position(symbol='{self.symbol}', quantity={self.quantity:.2f}, "
            f"cost_basis=${self.cost_basis:.2f}, market_price=${self.market_price:.2f}, "
            f"market_value=${self.market_value:,.2f}, pnl=${self.unrealized_pnl:,.2f} ({self.pnl_pct:+.2%}))>"
        )
    
    @property
    def market_price(self) -> float:
        """Get the current market price of the position."""
        return self._market_price
    
    @property
    def market_value(self) -> float:
        """Calculate the current market value of the position."""
        return self.quantity * self._market_price
    
    @property
    def cost_value(self) -> float:
        """Calculate the total cost basis of the position."""
        return self.quantity * self.cost_basis + self.commission
    
    @property
    def unrealized_pnl(self) -> float:
        """Calculate the unrealized profit and loss of the position."""
        return self.market_value - self.cost_value
    
    @property
    def pnl_pct(self) -> float:
        """Calculate the unrealized P&L as a percentage of cost."""
        if self.cost_value == 0:
            return 0.0
        return self.unrealized_pnl / self.cost_value
    
    def update_price(self, price: float, timestamp: Optional[datetime] = None) -> None:
        """
        Update the market price of the position.
        
        Args:
            price: The new market price.
            timestamp: The timestamp of the price update. Default is current time.
        """
        if price <= 0:
            raise ValueError("Price must be positive.")
            
        self._market_price = price
        self._last_update = timestamp or datetime.now()
    
    def add_shares(
        self, 
        quantity: float, 
        price: float, 
        commission: float = 0.0
    ) -> None:
        """
        Add shares to the position.
        
        Args:
            quantity: The number of shares to add.
            price: The price per share.
            commission: The commission paid for the transaction.
            
        Returns:
            The new average cost basis.
        """
        if quantity <= 0:
            raise ValueError("Quantity must be positive.")
            
        # Calculate new average cost basis
        total_shares = self.quantity + quantity
        total_cost = (self.quantity * self.cost_basis) + (quantity * price)
        
        # Update position
        self.cost_basis = total_cost / total_shares
        self.quantity = total_shares
        self.commission += commission
        
        logger.debug(
            f"Added {quantity} shares to {self.symbol} position. "
            f"New quantity: {self.quantity}, avg cost: ${self.cost_basis:.2f}"
        )
        
        return self.cost_basis
    
    def remove_shares(
        self, 
        quantity: float, 
        price: float, 
        commission: float = 0.0
    ) -> Tuple[float, float]:
        """
        Remove shares from the position.
        
        Args:
            quantity: The number of shares to remove.
            price: The price per share.
            commission: The commission paid for the transaction.
            
        Returns:
            A tuple of (realized_pnl, remaining_quantity).
            
        Raises:
            ValueError: If quantity exceeds the position size.
        """
        if quantity <= 0:
            raise ValueError("Quantity must be positive.")
        if quantity > self.quantity:
            raise ValueError("Insufficient shares to remove.")
            
        # Calculate realized P&L for the removed shares
        realized_pnl = (price - self.cost_basis) * quantity - commission
        
        # Update position
        self.quantity -= quantity
        self.commission += commission
        
        logger.debug(
            f"Removed {quantity} shares from {self.symbol} position. "
            f"Remaining: {self.quantity}, realized P&L: ${realized_pnl:,.2f}"
        )
        
        return realized_pnl, self.quantity
    
    def close(self, price: float, commission: float = 0.0) -> float:
        """
        Close the entire position.
        
        Args:
            price: The price per share to close at.
            commission: The commission paid for the transaction.
            
        Returns:
            The realized P&L from closing the position.
        """
        realized_pnl = (price - self.cost_basis) * self.quantity - commission
        
        logger.debug(
            f"Closed {self.symbol} position of {self.quantity} shares @ ${price:.2f}. "
            f"Realized P&L: ${realized_pnl:,.2f}"
        )
        
        # Reset position
        self.quantity = 0
        self.cost_basis = 0
        self.commission = 0
        
        return realized_pnl
