"""
Transaction management functionality.

This module provides the Transaction class for representing and managing
individual trade transactions in a portfolio.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Dict, Optional

# Set up logger
logger = logging.getLogger(__name__)


class TransactionType(Enum):
    """Enum representing different types of transactions."""
    BUY = auto()
    SELL = auto()
    DIVIDEND = auto()
    DEPOSIT = auto()
    WITHDRAWAL = auto()
    FEE = auto()
    OTHER = auto()


@dataclass
class Transaction:
    """
    A class representing a financial transaction in a portfolio.
    
    This class stores information about a single transaction, including the asset,
    quantity, price, fees, and metadata.
    
    Args:
        symbol: The trading symbol of the asset.
        quantity: The number of shares/units transacted.
                 Positive for buy, negative for sell.
        price: The price per share/unit.
        timestamp: The timestamp of the transaction. Default is current time.
        commission: The commission/fee for the transaction. Default is 0.0.
        transaction_type: The type of transaction. If None, inferred from quantity.
        **kwargs: Additional metadata for the transaction.
    """
    symbol: str
    quantity: float
    price: float
    timestamp: datetime = field(default_factory=datetime.now)
    commission: float = 0.0
    transaction_type: Optional[TransactionType] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Initialize transaction type based on quantity if not provided."""
        self.symbol = self.symbol.upper()
        
        # Infer transaction type from quantity if not provided
        if self.transaction_type is None:
            if self.quantity > 0:
                self.transaction_type = TransactionType.BUY
            elif self.quantity < 0:
                self.transaction_type = TransactionType.SELL
            else:
                self.transaction_type = TransactionType.OTHER
    
    def __repr__(self) -> str:
        """Return a string representation of the transaction."""
        action = "BUY" if self.quantity > 0 else "SELL"
        return (
            f"<{self.__class__.__name__} "
            f"{action} {abs(self.quantity):,.2f} {self.symbol} @ ${self.price:,.2f} "
            f"(Total: ${self.value:,.2f}, Commission: ${self.commission:,.2f}, "
            f"{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')})>"
        )
    
    @property
    def value(self) -> float:
        """Calculate the total value of the transaction (quantity * price)."""
        return abs(self.quantity) * self.price
    
    @property
    def net_value(self) -> float:
        """Calculate the net value including commission."""
        if self.quantity > 0:  # Buy
            return -self.value - self.commission
        else:  # Sell
            return self.value - self.commission
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the transaction to a dictionary."""
        return {
            'symbol': self.symbol,
            'quantity': self.quantity,
            'price': self.price,
            'timestamp': self.timestamp.isoformat(),
            'commission': self.commission,
            'transaction_type': self.transaction_type.name if self.transaction_type else None,
            'value': self.value,
            'net_value': self.net_value,
            'metadata': self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Transaction':
        """Create a Transaction from a dictionary."""
        # Make a copy to avoid modifying the input
        data = data.copy()
        
        # Convert string timestamp to datetime if needed
        if isinstance(data.get('timestamp'), str):
            from datetime import datetime
            data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        
        # Convert string transaction_type to enum if needed
        if isinstance(data.get('transaction_type'), str):
            data['transaction_type'] = TransactionType[data['transaction_type']]
        
        # Extract metadata if present
        metadata = data.pop('metadata', {}) or {}
        
        # Create and return the transaction
        return cls(**data, **metadata)


# Example usage
if __name__ == "__main__":
    # Create a buy transaction
    buy_tx = Transaction(
        symbol="AAPL",
        quantity=10,
        price=150.25,
        commission=4.95,
        metadata={"order_id": "12345", "strategy": "momentum"}
    )
    
    # Create a sell transaction
    sell_tx = Transaction(
        symbol="AAPL",
        quantity=-5,
        price=160.50,
        commission=4.95,
        transaction_type=TransactionType.SELL
    )
    
    print(buy_tx)
    print(sell_tx)
    print("Buy transaction as dict:", buy_tx.to_dict())
