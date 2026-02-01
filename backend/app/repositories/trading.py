"""
Trading repository with trading-specific database operations.
"""
from typing import List, Optional, Dict, Any, Tuple
from uuid import UUID
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import select, func, and_, or_, case, text
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.expression import cast
from ..models.trading import Order, Trade, Position, OrderStatus, OrderSide, OrderType, TimeInForce
from ..models.portfolio import Portfolio, Holding
from ..models.asset import Asset
from .base import BaseRepository

class TradingRepository:
    """
    Repository for trading operations including orders, trades, and positions.
    """
    
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
    
    # Order Operations
    
    async def create_order(self, order_data: Dict[str, Any]) -> Order:
        """
        Create a new order.
        
        Args:
            order_data: Dictionary containing order data
            
        Returns:
            Order: The created order
        """
        order = Order(**order_data)
        self.db_session.add(order)
        await self.db_session.flush()
        await self.db_session.refresh(order)
        return order
    
    async def get_order(self, order_id: UUID) -> Optional[Order]:
        """
        Get an order by ID with related data.
        
        Args:
            order_id: ID of the order
            
        Returns:
            Optional[Order]: The order if found, None otherwise
        """
        query = (
            select(Order)
            .where(Order.id == order_id)
            .options(
                selectinload(Order.portfolio),
                selectinload(Order.asset),
                selectinload(Order.trades)
            )
        )
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()
    
    async def update_order_status(
        self, 
        order_id: UUID, 
        status: OrderStatus,
        filled_quantity: Optional[Decimal] = None,
        average_price: Optional[Decimal] = None
    ) -> bool:
        """
        Update an order's status and related fields.
        
        Args:
            order_id: ID of the order to update
            status: New status for the order
            filled_quantity: New filled quantity (optional)
            average_price: New average fill price (optional)
            
        Returns:
            bool: True if the update was successful
        """
        update_data = {"status": status}
        
        if filled_quantity is not None:
            update_data["filled_quantity"] = filled_quantity
            update_data["remaining_quantity"] = Order.quantity - filled_quantity
            
        if average_price is not None:
            update_data["average_fill_price"] = average_price
            
        if status in [OrderStatus.FILLED, OrderStatus.CANCELED, OrderStatus.REJECTED, OrderStatus.EXPIRED]:
            update_data["closed_at"] = func.now()
        
        query = (
            update(Order)
            .where(Order.id == order_id)
            .values(**update_data)
            .returning(Order.id)
        )
        
        result = await self.db_session.execute(query)
        return result.scalar() is not None
    
    # Trade Operations
    
    async def create_trade(self, trade_data: Dict[str, Any]) -> Trade:
        """
        Create a new trade.
        
        Args:
            trade_data: Dictionary containing trade data
            
        Returns:
            Trade: The created trade
        """
        trade = Trade(**trade_data)
        self.db_session.add(trade)
        await self.db_session.flush()
        await self.db_session.refresh(trade)
        return trade
    
    async def get_trades_for_order(self, order_id: UUID) -> List[Trade]:
        """
        Get all trades for an order.
        
        Args:
            order_id: ID of the order
            
        Returns:
            List[Trade]: List of trades
        """
        query = (
            select(Trade)
            .where(Trade.order_id == order_id)
            .order_by(Trade.executed_at)
        )
        result = await self.db_session.execute(query)
        return result.scalars().all()
    
    # Position Operations
    
    async def get_position(
        self, 
        portfolio_id: UUID, 
        asset_id: UUID,
        side: str = "long"
    ) -> Optional[Position]:
        """
        Get a position by portfolio ID and asset ID.
        
        Args:
            portfolio_id: ID of the portfolio
            asset_id: ID of the asset
            side: Position side ('long' or 'short')
            
        Returns:
            Optional[Position]: The position if found, None otherwise
        """
        query = (
            select(Position)
            .where(
                and_(
                    Position.portfolio_id == portfolio_id,
                    Position.asset_id == asset_id,
                    Position.side == side
                )
            )
        )
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()
    
    async def update_position(
        self,
        position_id: UUID,
        update_data: Dict[str, Any]
    ) -> bool:
        """
        Update a position.
        
        Args:
            position_id: ID of the position to update
            update_data: Dictionary of fields to update
            
        Returns:
            bool: True if the update was successful
        """
        query = (
            update(Position)
            .where(Position.id == position_id)
            .values(**update_data)
            .returning(Position.id)
        )
        result = await self.db_session.execute(query)
        return result.scalar() is not None
    
    async def get_portfolio_positions(self, portfolio_id: UUID) -> List[Dict[str, Any]]:
        """
        Get all positions for a portfolio with asset details.
        
        Args:
            portfolio_id: ID of the portfolio
            
        Returns:
            List[Dict[str, Any]]: List of positions with asset details
        """
        query = (
            select(
                Position,
                Asset.symbol,
                Asset.name,
                Asset.currency
            )
            .join(Asset, Position.asset_id == Asset.id)
            .where(Position.portfolio_id == portfolio_id)
            .order_by(Asset.symbol)
        )
        
        result = await self.db_session.execute(query)
        
        positions = []
        for position, symbol, name, currency in result.all():
            position_dict = {
                "id": position.id,
                "asset_id": position.asset_id,
                "symbol": symbol,
                "name": name,
                "currency": currency,
                "side": position.side,
                "quantity": float(position.quantity),
                "average_entry_price": float(position.average_entry_price),
                "current_price": float(position.current_price) if position.current_price else None,
                "market_value": float(position.quantity * (position.current_price or 0)),
                "unrealized_pnl": float(position.unrealized_pnl) if position.unrealized_pnl else 0.0,
                "realized_pnl": float(position.realized_pnl) if position.realized_pnl else 0.0,
                "updated_at": position.updated_at
            }
            positions.append(position_dict)
            
        return positions
    
    async def get_open_orders(
        self,
        portfolio_id: Optional[UUID] = None,
        asset_id: Optional[UUID] = None,
        limit: int = 100
    ) -> List[Order]:
        """
        Get open orders with optional filters.
        
        Args:
            portfolio_id: Filter by portfolio ID
            asset_id: Filter by asset ID
            limit: Maximum number of orders to return
            
        Returns:
            List[Order]: List of open orders
        """
        query = (
            select(Order)
            .where(Order.status.in_([OrderStatus.NEW, OrderStatus.PARTIALLY_FILLED]))
            .options(
                selectinload(Order.portfolio),
                selectinload(Order.asset)
            )
            .order_by(Order.created_at.asc())
            .limit(limit)
        )
        
        if portfolio_id:
            query = query.where(Order.portfolio_id == portfolio_id)
            
        if asset_id:
            query = query.where(Order.asset_id == asset_id)
            
        result = await self.db_session.execute(query)
        return result.scalars().all()
    
    async def get_trade_history(
        self,
        portfolio_id: Optional[UUID] = None,
        asset_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Get trade history with pagination and filters.
        
        Args:
            portfolio_id: Filter by portfolio ID
            asset_id: Filter by asset ID
            start_date: Filter by start date
            end_date: Filter by end date
            limit: Maximum number of trades to return
            offset: Number of trades to skip
            
        Returns:
            Tuple[List[Dict[str, Any]], int]: List of trades and total count
        """
        # Base query with joins
        query = (
            select(
                Trade,
                Order.side,
                Order.type,
                Order.portfolio_id,
                Asset.symbol,
                Asset.name
            )
            .join(Order, Trade.order_id == Order.id)
            .join(Asset, Order.asset_id == Asset.id)
            .order_by(Trade.executed_at.desc())
            .limit(limit)
            .offset(offset)
        )
        
        # Count query for pagination
        count_query = (
            select(func.count())
            .select_from(Trade)
            .join(Order, Trade.order_id == Order.id)
        )
        
        # Apply filters
        if portfolio_id:
            query = query.where(Order.portfolio_id == portfolio_id)
            count_query = count_query.where(Order.portfolio_id == portfolio_id)
            
        if asset_id:
            query = query.where(Order.asset_id == asset_id)
            count_query = count_query.where(Order.asset_id == asset_id)
            
        if start_date:
            query = query.where(Trade.executed_at >= start_date)
            count_query = count_query.where(Trade.executed_at >= start_date)
            
        if end_date:
            end_date = end_date.replace(hour=23, minute=59, second=59, microsecond=999999)
            query = query.where(Trade.executed_at <= end_date)
            count_query = count_query.where(Trade.executed_at <= end_date)
        
        # Execute queries
        result = await self.db_session.execute(query)
        count_result = await self.db_session.execute(count_query)
        
        # Format results
        trades = []
        for trade, side, order_type, portfolio_id, symbol, name in result.all():
            trades.append({
                "id": trade.id,
                "order_id": trade.order_id,
                "portfolio_id": portfolio_id,
                "symbol": symbol,
                "name": name,
                "side": side,
                "type": order_type,
                "price": float(trade.price),
                "quantity": float(trade.quantity),
                "commission": float(trade.commission) if trade.commission else 0.0,
                "commission_asset": trade.commission_asset,
                "executed_at": trade.executed_at,
                "created_at": trade.created_at
            })
        
        total_count = count_result.scalar() or 0
        
        return trades, total_count
    
    async def get_portfolio_performance(
        self,
        portfolio_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get performance metrics for a portfolio over a time period.
        
        Args:
            portfolio_id: ID of the portfolio
            start_date: Start date for the performance period
            end_date: End date for the performance period
            
        Returns:
            Dict[str, Any]: Performance metrics
        """
        # Get portfolio
        portfolio = await self.db_session.get(Portfolio, portfolio_id)
        if not portfolio:
            return {}
        
        # Set default date range if not provided
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
        
        # Get trades in the date range
        trades_query = (
            select(
                Trade,
                Order.side,
                Order.asset_id,
                Asset.symbol
            )
            .join(Order, Trade.order_id == Order.id)
            .join(Asset, Order.asset_id == Asset.id)
            .where(
                and_(
                    Order.portfolio_id == portfolio_id,
                    Trade.executed_at.between(start_date, end_date)
                )
            )
        )
        
        trades_result = await self.db_session.execute(trades_query)
        
        # Calculate performance metrics
        total_trades = 0
        winning_trades = 0
        losing_trades = 0
        total_pnl = Decimal('0')
        
        asset_pnl = {}
        
        for trade, side, asset_id, symbol in trades_result.all():
            total_trades += 1
            
            # Calculate P&L for this trade
            if side == OrderSide.BUY:
                pnl = -trade.price * trade.quantity  # Negative for buys
            else:  # SELL
                pnl = trade.price * trade.quantity  # Positive for sells
            
            # Update total P&L
            total_pnl += pnl
            
            # Track P&L by asset
            if asset_id not in asset_pnl:
                asset_pnl[asset_id] = {
                    'symbol': symbol,
                    'pnl': Decimal('0'),
                    'trades': 0
                }
            
            asset_pnl[asset_id]['pnl'] += pnl
            asset_pnl[asset_id]['trades'] += 1
            
            # Track winning/losing trades
            if pnl > 0:
                winning_trades += 1
            elif pnl < 0:
                losing_trades += 1
        
        # Calculate win rate
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        
        # Get current positions
        positions = await self.get_portfolio_positions(portfolio_id)
        
        # Calculate current portfolio value
        current_value = Decimal('0')
        for position in positions:
            if position['current_price'] is not None:
                current_value += Decimal(str(position['quantity'])) * Decimal(str(position['current_price']))
        
        # Calculate return
        initial_balance = portfolio.initial_balance or Decimal('0')
        total_return = ((current_value - initial_balance) / initial_balance * 100) if initial_balance > 0 else Decimal('0')
        
        return {
            'portfolio_id': str(portfolio_id),
            'portfolio_name': portfolio.name,
            'start_date': start_date,
            'end_date': end_date,
            'initial_balance': float(initial_balance),
            'current_value': float(current_value),
            'total_return_pct': float(total_return),
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate_pct': float(win_rate),
            'total_pnl': float(total_pnl),
            'assets': [
                {
                    'asset_id': str(asset_id),
                    'symbol': data['symbol'],
                    'pnl': float(data['pnl']),
                    'trades': data['trades']
                }
                for asset_id, data in asset_pnl.items()
            ],
            'positions': positions,
            'updated_at': datetime.utcnow()
        }
