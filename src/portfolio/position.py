"""
Position class for tracking individual investment positions.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, Optional, List
import pandas as pd

@dataclass
class Position:
    """
    Represents an individual investment position in a single asset.
    
    A position tracks the ownership of a financial instrument, including
    the quantity held, average entry price, and various metrics.
    """
    
    symbol: str
    quantity: float = 0.0
    avg_price: float = 0.0
    cost_basis: float = 0.0
    market_value: float = 0.0
    unrealized_pnl: float = 0.0
    unrealized_pnl_pct: float = 0.0
    realized_pnl: float = 0.0
    entry_date: Optional[datetime] = None
    last_updated: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def update(self, price: float, timestamp: Optional[datetime] = None) -> None:
        """
        Update the position with the latest market price.
        
        Args:
            price: Current market price of the asset
            timestamp: Timestamp of the update (defaults to now)
        """
        self.market_value = self.quantity * price
        
        # Calculate P&L
        if self.cost_basis != 0:
            self.unrealized_pnl = self.market_value - self.cost_basis
            self.unrealized_pnl_pct = (self.unrealized_pnl / abs(self.cost_basis)) * 100
        else:
            self.unrealized_pnl = 0.0
            self.unrealized_pnl_pct = 0.0
        
        self.last_updated = timestamp or datetime.utcnow()
    
    def add_quantity(self, quantity: float, price: float, timestamp: Optional[datetime] = None) -> None:
        """
        Add to an existing position.
        
        Args:
            quantity: Number of shares/units to add (can be negative to reduce position)
            price: Price per unit for this transaction
            timestamp: Timestamp of the transaction (defaults to now)
        """
        if self.quantity + quantity < 0:
            raise ValueError(f"Cannot reduce position by {quantity} when only {self.quantity} shares are held")
        
        # Calculate new average price and update position
        if quantity > 0:  # Adding to position
            total_cost = (self.quantity * self.avg_price) + (quantity * price)
            self.quantity += quantity
            self.avg_price = total_cost / self.quantity if self.quantity > 0 else 0.0
            self.cost_basis = self.quantity * self.avg_price
        else:  # Reducing position
            # For partial reductions, we don't change the average price
            self.quantity += quantity
            self.cost_basis = self.quantity * self.avg_price
        
        # Update market value and P&L
        self.update(price, timestamp)
        
        # Set entry date if this is a new position
        if self.entry_date is None:
            self.entry_date = timestamp or datetime.utcnow()
    
    def close(self, price: float, timestamp: Optional[datetime] = None) -> Dict[str, float]:
        """
        Close the entire position.
        
        Args:
            price: Price per unit at which to close the position
            timestamp: Timestamp of the close (defaults to now)
            
        Returns:
            dict: Dictionary with realized P&L and other metrics
        """
        if self.quantity == 0:
            return {
                'realized_pnl': 0.0,
                'realized_pnl_pct': 0.0,
                'quantity': 0.0,
                'price': price,
                'proceeds': 0.0
            }
        
        # Calculate realized P&L
        proceeds = self.quantity * price
        realized_pnl = proceeds - self.cost_basis
        realized_pnl_pct = (realized_pnl / abs(self.cost_basis)) * 100 if self.cost_basis != 0 else 0.0
        
        # Store the realized P&L before resetting
        self.realized_pnl += realized_pnl
        
        # Reset position
        quantity = self.quantity
        self.quantity = 0.0
        self.avg_price = 0.0
        self.cost_basis = 0.0
        self.market_value = 0.0
        self.unrealized_pnl = 0.0
        self.unrealized_pnl_pct = 0.0
        
        self.last_updated = timestamp or datetime.utcnow()
        
        return {
            'realized_pnl': realized_pnl,
            'realized_pnl_pct': realized_pnl_pct,
            'quantity': quantity,
            'price': price,
            'proceeds': proceeds
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the position to a dictionary.
        
        Returns:
            dict: Dictionary representation of the position
        """
        return {
            'symbol': self.symbol,
            'quantity': self.quantity,
            'avg_price': self.avg_price,
            'cost_basis': self.cost_basis,
            'market_value': self.market_value,
            'unrealized_pnl': self.unrealized_pnl,
            'unrealized_pnl_pct': self.unrealized_pnl_pct,
            'realized_pnl': self.realized_pnl,
            'entry_date': self.entry_date.isoformat() if self.entry_date else None,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Position':
        """
        Create a Position instance from a dictionary.
        
        Args:
            data: Dictionary containing position data
            
        Returns:
            Position: A new Position instance
        """
        # Handle datetime strings
        entry_date = data.get('entry_date')
        if entry_date and isinstance(entry_date, str):
            from dateutil.parser import parse
            entry_date = parse(entry_date)
            
        last_updated = data.get('last_updated')
        if last_updated and isinstance(last_updated, str):
            from dateutil.parser import parse
            last_updated = parse(last_updated)
        
        return cls(
            symbol=data['symbol'],
            quantity=data.get('quantity', 0.0),
            avg_price=data.get('avg_price', 0.0),
            cost_basis=data.get('cost_basis', 0.0),
            market_value=data.get('market_value', 0.0),
            unrealized_pnl=data.get('unrealized_pnl', 0.0),
            unrealized_pnl_pct=data.get('unrealized_pnl_pct', 0.0),
            realized_pnl=data.get('realized_pnl', 0.0),
            entry_date=entry_date,
            last_updated=last_updated,
            metadata=data.get('metadata', {})
        )
    
    def __repr__(self) -> str:
        """String representation of the position."""
        return (
            f"Position(symbol='{self.symbol}', quantity={self.quantity:.2f}, "
            f"avg_price={self.avg_price:.2f}, market_value={self.market_value:.2f}, "
            f"unrealized_pnl={self.unrealized_pnl:.2f} ({self.unrealized_pnl_pct:.2f}%))"
        )
