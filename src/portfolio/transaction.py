"""
Transaction class for tracking investment transactions.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Dict, Any, Optional, List, Union
import uuid

class TransactionType(Enum):
    """Types of transactions."""
    BUY = auto()
    SELL = auto()
    DEPOSIT = auto()
    WITHDRAWAL = auto()
    DIVIDEND = auto()
    INTEREST = auto()
    FEE = auto()
    TAX = auto()
    TRANSFER_IN = auto()
    TRANSFER_OUT = auto()
    SPLIT = auto()
    MERGER = auto()
    SPINOFF = auto()
    EXPIRATION = auto()
    ASSIGNMENT = auto()
    SETTLEMENT = auto()

class TransactionStatus(Enum):
    """Status of a transaction."""
    PENDING = auto()
    FILLED = auto()
    CANCELLED = auto()
    REJECTED = auto()
    EXPIRED = auto()

@dataclass
class Transaction:
    """
    Represents a financial transaction in the portfolio.
    
    This could be a trade, deposit, withdrawal, dividend, fee, etc.
    """
    
    # Required fields
    transaction_type: TransactionType
    symbol: str
    quantity: float
    price: float
    
    # Optional fields with defaults
    transaction_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    account_id: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    status: TransactionStatus = TransactionStatus.FILLED
    fees: float = 0.0
    currency: str = "USD"
    exchange: Optional[str] = None
    order_id: Optional[str] = None
    parent_transaction_id: Optional[str] = None
    notes: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Calculated properties
    @property
    def notional(self) -> float:
        """Calculate the total notional value of the transaction."""
        return self.quantity * self.price
    
    @property
    def total_amount(self) -> float:
        """Calculate the total amount including fees."""
        if self.transaction_type in [TransactionType.BUY, TransactionType.FEE, TransactionType.TAX]:
            return self.notional + self.fees
        elif self.transaction_type in [TransactionType.SELL, TransactionType.DIVIDEND, TransactionType.INTEREST, TransactionType.WITHDRAWAL]:
            return self.notional - self.fees
        return self.notional
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the transaction to a dictionary.
        
        Returns:
            dict: Dictionary representation of the transaction
        """
        return {
            'transaction_id': self.transaction_id,
            'transaction_type': self.transaction_type.name,
            'symbol': self.symbol,
            'quantity': self.quantity,
            'price': self.price,
            'notional': self.notional,
            'fees': self.fees,
            'total_amount': self.total_amount,
            'currency': self.currency,
            'account_id': self.account_id,
            'timestamp': self.timestamp.isoformat(),
            'status': self.status.name,
            'exchange': self.exchange,
            'order_id': self.order_id,
            'parent_transaction_id': self.parent_transaction_id,
            'notes': self.notes,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Transaction':
        """
        Create a Transaction instance from a dictionary.
        
        Args:
            data: Dictionary containing transaction data
            
        Returns:
            Transaction: A new Transaction instance
        """
        # Convert string enums back to enum values
        if isinstance(data.get('transaction_type'), str):
            data['transaction_type'] = TransactionType[data['transaction_type']]
        if isinstance(data.get('status'), str):
            data['status'] = TransactionStatus[data['status']]
        
        # Parse timestamp if it's a string
        if 'timestamp' in data and isinstance(data['timestamp'], str):
            from dateutil.parser import parse
            data['timestamp'] = parse(data['timestamp'])
        
        # Remove calculated fields that shouldn't be in __init__
        data.pop('notional', None)
        data.pop('total_amount', None)
        
        return cls(**data)
    
    def __repr__(self) -> str:
        """String representation of the transaction."""
        return (
            f"{self.__class__.__name__}["
            f"id={self.transaction_id[:8]}, "
            f"type={self.transaction_type.name}, "
            f"symbol={self.symbol}, "
            f"qty={self.quantity}, "
            f"price={self.price:.2f}, "
            f"amount={self.total_amount:.2f} {self.currency}, "
            f"status={self.status.name}, "
            f"time={self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}]"
        )
    
    def __eq__(self, other: object) -> bool:
        """Check if two transactions are equal based on their ID."""
        if not isinstance(other, Transaction):
            return False
        return self.transaction_id == other.transaction_id
    
    def __hash__(self) -> int:
        """Hash the transaction based on its ID."""
        return hash(self.transaction_id)
    
    def is_buy(self) -> bool:
        """Check if this is a buy transaction."""
        return self.transaction_type == TransactionType.BUY
    
    def is_sell(self) -> bool:
        """Check if this is a sell transaction."""
        return self.transaction_type == TransactionType.SELL
    
    def is_deposit(self) -> bool:
        """Check if this is a deposit transaction."""
        return self.transaction_type == TransactionType.DEPOSIT
    
    def is_withdrawal(self) -> bool:
        """Check if this is a withdrawal transaction."""
        return self.transaction_type == TransactionType.WITHDRAWAL
    
    def is_dividend(self) -> bool:
        """Check if this is a dividend transaction."""
        return self.transaction_type == TransactionType.DIVIDEND
    
    def is_fee(self) -> bool:
        """Check if this is a fee transaction."""
        return self.transaction_type == TransactionType.FEE
    
    def is_tax(self) -> bool:
        """Check if this is a tax transaction."""
        return self.transaction_type == TransactionType.TAX
    
    def is_filled(self) -> bool:
        """Check if the transaction has been filled."""
        return self.status == TransactionStatus.FILLED
    
    def is_pending(self) -> bool:
        """Check if the transaction is pending."""
        return self.status == TransactionStatus.PENDING
    
    def is_cancelled(self) -> bool:
        """Check if the transaction was cancelled."""
        return self.status == TransactionStatus.CANCELLED
    
    def is_rejected(self) -> bool:
        """Check if the transaction was rejected."""
        return self.status == TransactionStatus.REJECTED
    
    def is_expired(self) -> bool:
        """Check if the transaction has expired."""
        return self.status == TransactionStatus.EXPIRED
