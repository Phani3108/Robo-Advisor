"""
Portfolio Manager Module

This module provides the PortfolioManager class for managing investment portfolios,
including positions, transactions, and performance tracking.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import asdict
import pandas as pd
import numpy as np
from loguru import logger

from .position import Position
from .transaction import Transaction, TransactionStatus, TransactionType
from .performance import PortfolioPerformance
from ..risk.manager import RiskManager

class PortfolioManager:
    """
    A class to manage an investment portfolio, including positions, transactions,
    and performance tracking.
    
    The PortfolioManager maintains the current state of the portfolio, processes
    transactions, updates positions, and calculates performance metrics.
    """
    
    def __init__(
        self,
        initial_cash: float = 100000.0,
        base_currency: str = "USD",
        risk_manager: Optional[RiskManager] = None,
        account_id: str = "default"
    ) -> None:
        """
        Initialize the PortfolioManager.
        
        Args:
            initial_cash: Initial cash balance in the portfolio
            base_currency: Base currency of the portfolio (default: "USD")
            risk_manager: Optional RiskManager instance for risk management
            account_id: Unique identifier for the account/portfolio
        """
        self.account_id = account_id
        self.base_currency = base_currency
        self.positions: Dict[str, Position] = {}
        self.transactions: List[Transaction] = []
        self.cash = initial_cash
        self.initial_cash = initial_cash
        self.risk_manager = risk_manager
        self.performance = PortfolioPerformance()
        self._last_update = datetime.now(timezone.utc)
        
        # Initialize performance tracking
        self._update_performance()
    
    @property
    def equity(self) -> float:
        """Calculate the total portfolio equity (cash + market value of positions)."""
        return self.cash + sum(pos.market_value for pos in self.positions.values())
    
    @property
    def total_invested(self) -> float:
        """Calculate total amount invested in all positions."""
        return sum(pos.cost_basis for pos in self.positions.values())
    
    @property
    def total_unrealized_pnl(self) -> float:
        """Calculate total unrealized profit/loss."""
        return sum(pos.unrealized_pnl for pos in self.positions.values())
    
    @property
    def total_realized_pnl(self) -> float:
        """Calculate total realized profit/loss from closed positions."""
        return sum(
            txn.realized_pnl or 0
            for txn in self.transactions
            if txn.txn_type in (TransactionType.SELL, TransactionType.EXPIRATION)
        )
    
    def get_position(self, symbol: str) -> Optional[Position]:
        """Get position for a given symbol."""
        return self.positions.get(symbol.upper())
    
    def get_positions(self) -> List[Position]:
        """Get all current positions."""
        return list(self.positions.values())
    
    def get_transactions(
        self,
        symbol: Optional[str] = None,
        txn_type: Optional[Union[TransactionType, List[TransactionType]]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Transaction]:
        """
        Get filtered list of transactions.
        
        Args:
            symbol: Filter by symbol
            txn_type: Filter by transaction type(s)
            start_date: Filter transactions after this date
            end_date: Filter transactions before this date
            
        Returns:
            List of filtered transactions
        """
        filtered = self.transactions
        
        if symbol is not None:
            filtered = [t for t in filtered if t.symbol == symbol.upper()]
            
        if txn_type is not None:
            if isinstance(txn_type, TransactionType):
                txn_type = [txn_type]
            filtered = [t for t in filtered if t.txn_type in txn_type]
            
        if start_date is not None:
            filtered = [t for t in filtered if t.timestamp >= start_date]
            
        if end_date is not None:
            filtered = [t for t in filtered if t.timestamp <= end_date]
            
        return filtered
    
    def execute_transaction(self, transaction: Transaction) -> bool:
        """
        Execute a transaction and update portfolio state.
        
        Args:
            transaction: The transaction to execute
            
        Returns:
            bool: True if transaction was executed successfully, False otherwise
        """
        try:
            # Validate transaction
            if not self._validate_transaction(transaction):
                return False
                
            # Process transaction based on type
            if transaction.txn_type == TransactionType.BUY:
                self._process_buy(transaction)
            elif transaction.txn_type == TransactionType.SELL:
                self._process_sell(transaction)
            elif transaction.txn_type == TransactionType.DEPOSIT:
                self._process_deposit(transaction)
            elif transaction.txn_type == TransactionType.WITHDRAWAL:
                self._process_withdrawal(transaction)
            elif transaction.txn_type == TransactionType.DIVIDEND:
                self._process_dividend(transaction)
            elif transaction.txn_type == TransactionType.FEE:
                self._process_fee(transaction)
            elif transaction.txn_type == TransactionType.TAX:
                self._process_tax(transaction)
            else:
                logger.warning(f"Unsupported transaction type: {transaction.txn_type}")
                return False
            
            # Update transaction status
            transaction.status = TransactionStatus.EXECUTED
            transaction.executed_at = datetime.now(timezone.utc)
            self.transactions.append(transaction)
            
            # Update performance metrics
            self._update_performance()
            
            logger.info(f"Executed {transaction}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to execute transaction {transaction.id}: {str(e)}")
            transaction.status = TransactionStatus.REJECTED
            transaction.notes = str(e)
            self.transactions.append(transaction)
            return False
    
    def _validate_transaction(self, transaction: Transaction) -> bool:
        """Validate a transaction before execution."""
        if transaction.status != TransactionStatus.PENDING:
            logger.warning(f"Transaction {transaction.id} is not in PENDING status")
            return False
            
        # Check if we have enough cash for buy transactions
        if transaction.txn_type == TransactionType.BUY:
            total_cost = (transaction.quantity * transaction.price) + (transaction.fees or 0)
            if total_cost > self.cash:
                raise ValueError(f"Insufficient cash for buy order. Required: {total_cost:.2f}, Available: {self.cash:.2f}")
        
        # Check if we have enough quantity to sell
        elif transaction.txn_type == TransactionType.SELL:
            position = self.get_position(transaction.symbol)
            if not position or position.quantity < transaction.quantity:
                raise ValueError(f"Insufficient quantity to sell. Requested: {transaction.quantity}, Available: {position.quantity if position else 0}")
        
        # Check if we have enough cash for withdrawal
        elif transaction.txn_type == TransactionType.WITHDRAWAL:
            if transaction.amount > self.cash:
                raise ValueError(f"Insufficient cash for withdrawal. Requested: {transaction.amount}, Available: {self.cash}")
        
        return True
    
    def _process_buy(self, transaction: Transaction) -> None:
        """Process a buy transaction."""
        symbol = transaction.symbol.upper()
        cost = (transaction.quantity * transaction.price) + (transaction.fees or 0)
        
        # Update cash
        self.cash -= cost
        
        # Update or create position
        if symbol in self.positions:
            self.positions[symbol].add_quantity(transaction.quantity, transaction.price, transaction.fees or 0)
        else:
            self.positions[symbol] = Position(
                symbol=symbol,
                quantity=transaction.quantity,
                avg_price=transaction.price,
                cost_basis=(transaction.quantity * transaction.price) + (transaction.fees or 0),
                currency=transaction.currency or self.base_currency,
                asset_type=transaction.asset_type,
                entry_price=transaction.price,
                entry_time=transaction.timestamp,
                last_update=datetime.now(timezone.utc),
                metadata=transaction.metadata
            )
    
    def _process_sell(self, transaction: Transaction) -> None:
        """Process a sell transaction."""
        symbol = transaction.symbol.upper()
        position = self.positions.get(symbol)
        
        if not position:
            raise ValueError(f"No position found for symbol {symbol}")
        
        # Calculate realized P&L
        realized_pnl = (transaction.price - position.avg_price) * transaction.quantity
        
        # Update cash (add proceeds from sale, subtract fees)
        self.cash += (transaction.quantity * transaction.price) - (transaction.fees or 0)
        
        # Update position
        position.remove_quantity(transaction.quantity, transaction.price, transaction.fees or 0)
        
        # If position is closed, remove it
        if position.quantity == 0:
            del self.positions[symbol]
        
        # Store realized P&L in transaction
        transaction.realized_pnl = realized_pnl
    
    def _process_deposit(self, transaction: Transaction) -> None:
        """Process a cash deposit."""
        self.cash += transaction.amount
    
    def _process_withdrawal(self, transaction: Transaction) -> None:
        """Process a cash withdrawal."""
        self.cash -= transaction.amount + (transaction.fees or 0)
    
    def _process_dividend(self, transaction: Transaction) -> None:
        """Process a dividend payment."""
        self.cash += transaction.amount
    
    def _process_fee(self, transaction: Transaction) -> None:
        """Process a fee payment."""
        self.cash -= transaction.amount
    
    def _process_tax(self, transaction: Transaction) -> None:
        """Process a tax payment."""
        self.cash -= transaction.amount
    
    def update_prices(self, prices: Dict[str, float]) -> None:
        """
        Update market prices for positions.
        
        Args:
            prices: Dictionary of symbol -> price
        """
        now = datetime.now(timezone.utc)
        
        for symbol, price in prices.items():
            if symbol in self.positions:
                self.positions[symbol].update_price(price, now)
        
        self._update_performance()
    
    def _update_performance(self) -> None:
        """Update performance metrics."""
        now = datetime.now(timezone.utc)
        self.performance.update(
            timestamp=now,
            equity=self.equity,
            cash=self.cash,
            positions={symbol: pos.to_dict() for symbol, pos in self.positions.items()},
            transactions=[txn.to_dict() for txn in self.transactions if txn.status == TransactionStatus.EXECUTED]
        )
        self._last_update = now
    
    def get_portfolio_summary(self) -> Dict[str, Any]:
        """
        Generate a summary of the portfolio.
        
        Returns:
            Dictionary containing portfolio summary
        """
        return {
            "account_id": self.account_id,
            "timestamp": self._last_update.isoformat(),
            "equity": self.equity,
            "cash": self.cash,
            "invested": self.total_invested,
            "unrealized_pnl": self.total_unrealized_pnl,
            "realized_pnl": self.total_realized_pnl,
            "num_positions": len(self.positions),
            "num_transactions": len(self.transactions),
            "positions": [pos.to_dict() for pos in self.positions.values()],
            "performance": self.performance.get_summary()
        }
    
    def get_historical_performance(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        freq: str = 'D'
    ) -> pd.DataFrame:
        """
        Get historical performance data.
        
        Args:
            start_date: Start date for historical data
            end_date: End date for historical data
            freq: Frequency of data ('D' for daily, 'W' for weekly, 'M' for monthly)
            
        Returns:
            DataFrame with historical performance data
        """
        return self.performance.get_historical_data(start_date, end_date, freq)
    
    def generate_report(self) -> Dict[str, Any]:
        """
        Generate a comprehensive portfolio report.
        
        Returns:
            Dictionary containing portfolio report
        """
        return {
            "summary": self.get_portfolio_summary(),
            "performance": self.performance.get_detailed_report(),
            "risk_metrics": self.risk_manager.get_risk_report() if self.risk_manager else {},
            "transactions": [txn.to_dict() for txn in self.transactions],
            "positions": [pos.to_dict() for pos in self.positions.values()]
        }
