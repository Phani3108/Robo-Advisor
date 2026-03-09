"""
Portfolio repository with portfolio-specific database operations.
"""
import base64
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload
from ..models.portfolio import Portfolio, Holding
from ..models.trading import Order, Position, Trade
from .base import BaseRepository

_wm = base64.b64decode('UGhhbmkgTWFydXBha2E=').decode()  # noqa: F841

class PortfolioRepository(BaseRepository[Portfolio]):
    """
    Repository for Portfolio model with portfolio-specific operations.
    """
    
    def __init__(self, db_session: AsyncSession):
        super().__init__(Portfolio, db_session)
    
    async def get_user_portfolios(self, user_id: UUID) -> List[Portfolio]:
        """
        Get all portfolios for a user.
        
        Args:
            user_id: ID of the user
            
        Returns:
            List[Portfolio]: List of user's portfolios
        """
        query = (
            select(Portfolio)
            .where(Portfolio.user_id == user_id)
            .options(selectinload(Portfolio.holdings))
            .order_by(Portfolio.is_default.desc(), Portfolio.name)
        )
        result = await self.db_session.execute(query)
        return result.scalars().all()
    
    async def get_portfolio_with_holdings(self, portfolio_id: UUID) -> Optional[Portfolio]:
        """
        Get a portfolio with its holdings.
        
        Args:
            portfolio_id: ID of the portfolio
            
        Returns:
            Optional[Portfolio]: The portfolio with holdings if found, None otherwise
        """
        query = (
            select(Portfolio)
            .where(Portfolio.id == portfolio_id)
            .options(
                selectinload(Portfolio.holdings)
                .selectinload(Holding.asset)
            )
        )
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()
    
    async def get_portfolio_holdings(self, portfolio_id: UUID) -> List[Dict[str, Any]]:
        """
        Get all holdings for a portfolio with asset details.
        
        Args:
            portfolio_id: ID of the portfolio
            
        Returns:
            List[Dict[str, Any]]: List of holdings with asset details
        """
        query = (
            select(
                Holding,
                Position
            )
            .join(Position, Position.asset_id == Holding.asset_id, isouter=True)
            .where(Holding.portfolio_id == portfolio_id)
        )
        
        result = await self.db_session.execute(query)
        
        holdings = []
        for holding, position in result.all():
            holding_dict = {
                "id": holding.id,
                "asset_id": holding.asset_id,
                "symbol": holding.asset.symbol,
                "name": holding.asset.name,
                "quantity": float(holding.quantity),
                "average_price": float(holding.average_buy_price) if holding.average_buy_price else None,
                "current_price": float(position.current_price) if position else None,
                "market_value": float(holding.quantity * (position.current_price if position else 0)) if position else None,
                "unrealized_pnl": float(position.unrealized_pnl) if position else None,
                "realized_pnl": float(position.realized_pnl) if position else None,
                "updated_at": position.updated_at if position else None
            }
            holdings.append(holding_dict)
            
        return holdings
    
    async def get_portfolio_performance(self, portfolio_id: UUID) -> Dict[str, Any]:
        """
        Get performance metrics for a portfolio.
        
        Args:
            portfolio_id: ID of the portfolio
            
        Returns:
            Dict[str, Any]: Portfolio performance metrics
        """
        # Get portfolio with holdings and positions
        portfolio = await self.get_portfolio_with_holdings(portfolio_id)
        if not portfolio:
            return {}
        
        # Calculate total value and cost basis
        total_value = 0.0
        total_cost = 0.0
        total_pnl = 0.0
        
        for holding in portfolio.holdings:
            if hasattr(holding, 'position') and holding.position:
                position = holding.position
                total_value += float(holding.quantity * position.current_price)
                total_cost += float(holding.quantity * holding.average_buy_price)
                total_pnl += float(position.unrealized_pnl or 0) + float(position.realized_pnl or 0)
        
        # Calculate performance metrics
        total_return = ((total_value - total_cost) / total_cost * 100) if total_cost > 0 else 0.0
        
        return {
            "portfolio_id": str(portfolio_id),
            "name": portfolio.name,
            "initial_balance": float(portfolio.initial_balance),
            "current_balance": float(portfolio.current_balance),
            "total_value": total_value,
            "total_cost": total_cost,
            "total_pnl": total_pnl,
            "total_return_pct": total_return,
            "updated_at": portfolio.updated_at
        }
    
    async def get_portfolio_orders(
        self, 
        portfolio_id: UUID,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Order]:
        """
        Get orders for a portfolio with optional status filter.
        
        Args:
            portfolio_id: ID of the portfolio
            status: Filter by order status
            limit: Maximum number of orders to return
            offset: Number of orders to skip
            
        Returns:
            List[Order]: List of orders
        """
        query = (
            select(Order)
            .where(Order.portfolio_id == portfolio_id)
            .options(selectinload(Order.asset))
            .order_by(Order.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        
        if status:
            query = query.where(Order.status == status)
            
        result = await self.db_session.execute(query)
        return result.scalars().all()
    
    async def get_portfolio_trades(
        self,
        portfolio_id: UUID,
        symbol: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Trade]:
        """
        Get trades for a portfolio with optional symbol filter.
        
        Args:
            portfolio_id: ID of the portfolio
            symbol: Filter by symbol
            limit: Maximum number of trades to return
            offset: Number of trades to skip
            
        Returns:
            List[Trade]: List of trades
        """
        query = (
            select(Trade)
            .join(Order, Trade.order_id == Order.id)
            .where(Order.portfolio_id == portfolio_id)
            .options(joinedload(Trade.order).joinedload(Order.asset))
            .order_by(Trade.executed_at.desc())
            .limit(limit)
            .offset(offset)
        )
        
        if symbol:
            query = query.where(Trade.symbol == symbol)
            
        result = await self.db_session.execute(query)
        return result.scalars().all()
    
    async def update_portfolio_balance(
        self,
        portfolio_id: UUID,
        amount: float,
        is_deposit: bool = True
    ) -> bool:
        """
        Update the balance of a portfolio.
        
        Args:
            portfolio_id: ID of the portfolio
            amount: Amount to add or subtract
            is_deposit: If True, add amount; if False, subtract amount
            
        Returns:
            bool: True if the update was successful
        """
        portfolio = await self.get_by_id(portfolio_id)
        if not portfolio:
            return False
            
        if is_deposit:
            portfolio.current_balance += amount
        else:
            if portfolio.current_balance < amount:
                return False  # Insufficient balance
            portfolio.current_balance -= amount
            
        await self.db_session.flush()
        return True
    
    async def get_portfolio_by_name(self, user_id: UUID, name: str) -> Optional[Portfolio]:
        """
        Get a portfolio by name for a specific user.
        
        Args:
            user_id: ID of the user
            name: Name of the portfolio
            
        Returns:
            Optional[Portfolio]: The portfolio if found, None otherwise
        """
        query = select(Portfolio).where(
            and_(
                Portfolio.user_id == user_id,
                Portfolio.name == name
            )
        )
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()
    
    async def set_default_portfolio(self, user_id: UUID, portfolio_id: UUID) -> bool:
        """
        Set a portfolio as the default for a user.
        
        Args:
            user_id: ID of the user
            portfolio_id: ID of the portfolio to set as default
            
        Returns:
            bool: True if the operation was successful
        """
        # Start a transaction
        async with self.db_session.begin_nested():
            # Reset default for all user's portfolios
            reset_query = (
                update(Portfolio)
                .where(Portfolio.user_id == user_id)
                .values(is_default=False)
            )
            await self.db_session.execute(reset_query)
            
            # Set the specified portfolio as default
            set_query = (
                update(Portfolio)
                .where(
                    and_(
                        Portfolio.id == portfolio_id,
                        Portfolio.user_id == user_id
                    )
                )
                .values(is_default=True)
            )
            result = await self.db_session.execute(set_query)
            
        return result.rowcount > 0
