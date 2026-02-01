from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
from typing import List, Optional, Dict, Any
import uuid

from ..core.database import get_db
from ..core.security import get_current_active_user
from ..models.user import User
from ..models.portfolio import Portfolio, Holding, Order, OrderStatus, OrderType, OrderSide
from ..models.market import MarketData
from ..schemas.order import (
    OrderCreate, OrderUpdate, OrderInDB, OrderResponse, OrderListResponse,
    Trade, TradeResponse, TradeListResponse, OrderExecution, OrderExecutionResponse,
    OrderBook, OrderBookResponse, TradingPair, TradingPairResponse, TradingPairListResponse
)
from ..core.config import settings

router = APIRouter()

# Helper functions
def get_portfolio_for_user(db: Session, portfolio_id: int, user_id: int):
    """Helper to get a portfolio and verify ownership"""
    portfolio = db.query(Portfolio).filter(
        (Portfolio.id == portfolio_id) & 
        (Portfolio.user_id == user_id)
    ).first()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    return portfolio

def get_market_price(symbol: str) -> float:
    """Get current market price for a symbol"""
    # TODO: Replace with actual market data integration
    # This is a mock implementation
    mock_prices = {
        "AAPL": 185.64,
        "MSFT": 423.56,
        "GOOGL": 168.76,
        "AMZN": 178.75,
        "TSLA": 876.54
    }
    return mock_prices.get(symbol.upper(), 100.0)

# Order endpoints
@router.post("/orders/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    order: OrderCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Create a new order
    """
    # Verify portfolio exists and belongs to user
    portfolio = get_portfolio_for_user(db, order.portfolio_id, current_user.id)
    
    # Get current market price if not provided
    if order.order_type == OrderType.MARKET and order.limit_price is None:
        current_price = get_market_price(order.symbol)
        if current_price is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Could not get market price for {order.symbol}"
            )
        order.limit_price = current_price
    
    # For market orders, set limit price to current market price
    if order.order_type == OrderType.MARKET:
        order.limit_price = get_market_price(order.symbol)
    
    # For stop orders, verify stop price is provided
    if order.order_type in [OrderType.STOP, OrderType.STOP_LIMIT] and order.stop_price is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"stop_price is required for {order.order_type} orders"
        )
    
    # For limit and stop-limit orders, verify limit price is provided
    if order.order_type in [OrderType.LIMIT, OrderType.STOP_LIMIT] and order.limit_price is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"limit_price is required for {order.order_type} orders"
        )
    
    # Calculate order value
    if order.side == OrderSide.BUY:
        # For buy orders, check if user has enough buying power
        order_value = order.quantity * (order.limit_price or get_market_price(order.symbol))
        if portfolio.current_balance < order_value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient funds"
            )
    else:  # SELL order
        # For sell orders, check if user has enough shares
        holding = db.query(Holding).filter(
            (Holding.portfolio_id == order.portfolio_id) &
            (Holding.symbol == order.symbol.upper())
        ).first()
        
        if not holding or holding.quantity < order.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient {order.symbol} shares to sell"
            )
    
    # Create the order
    db_order = Order(
        **order.dict(exclude={"portfolio_id"}),
        portfolio_id=portfolio.id,
        status=OrderStatus.PENDING,
        symbol=order.symbol.upper()
    )
    
    try:
        db.add(db_order)
        db.commit()
        db.refresh(db_order)
        
        # Process market orders immediately
        if order.order_type == OrderType.MARKET:
            # In a real system, this would be processed by a background task
            # For now, we'll process it synchronously
            db_order.status = OrderStatus.FILLED
            db_order.filled_quantity = order.quantity
            db_order.filled_price = order.limit_price
            db_order.filled_at = datetime.utcnow()
            
            # Update portfolio and holdings
            if order.side == OrderSide.BUY:
                # Deduct cash
                portfolio.current_balance -= order.quantity * order.limit_price
                
                # Add to holdings
                holding = db.query(Holding).filter(
                    (Holding.portfolio_id == order.portfolio_id) &
                    (Holding.symbol == order.symbol.upper())
                ).first()
                
                if holding:
                    # Update existing holding
                    total_cost = (holding.quantity * holding.average_cost) + \
                                (order.quantity * order.limit_price)
                    holding.quantity += order.quantity
                    holding.average_cost = total_cost / holding.quantity
                else:
                    # Create new holding
                    holding = Holding(
                        portfolio_id=order.portfolio_id,
                        symbol=order.symbol.upper(),
                        quantity=order.quantity,
                        average_cost=order.limit_price
                    )
                    db.add(holding)
            else:  # SELL
                # Add cash
                portfolio.current_balance += order.quantity * order.limit_price
                
                # Update holding
                holding = db.query(Holding).filter(
                    (Holding.portfolio_id == order.portfolio_id) &
                    (Holding.symbol == order.symbol.upper())
                ).first()
                
                if holding:
                    # Update holding
                    holding.quantity -= order.quantity
                    if holding.quantity <= 0:
                        # Remove holding if quantity is zero
                        db.delete(holding)
            
            db.commit()
        
        return {"data": db_order, "message": "Order created successfully"}
        
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating order: {str(e)}"
        )

@router.get("/orders/", response_model=OrderListResponse)
def list_orders(
    portfolio_id: Optional[int] = None,
    status: Optional[OrderStatus] = None,
    symbol: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    List orders with optional filtering
    """
    query = db.query(Order).join(Portfolio).filter(
        Portfolio.user_id == current_user.id
    )
    
    if portfolio_id is not None:
        query = query.filter(Order.portfolio_id == portfolio_id)
    
    if status is not None:
        query = query.filter(Order.status == status)
    
    if symbol is not None:
        query = query.filter(Order.symbol == symbol.upper())
    
    orders = query.offset(skip).limit(limit).all()
    
    return {"data": orders}

@router.get("/orders/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get order by ID
    """
    order = db.query(Order)\
        .join(Portfolio)\
        .filter(
            (Order.id == order_id) &
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    return {"data": order}

@router.put("/orders/{order_id}", response_model=OrderResponse)
def update_order(
    order_id: int,
    order_update: OrderUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update an order (cancel or modify)
    """
    # Get the order with portfolio and user validation
    order = db.query(Order)\
        .join(Portfolio)\
        .filter(
            (Order.id == order_id) &
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Only allow updates to PENDING orders
    if order.status != OrderStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot update {order.status} order"
        )
    
    # Update order fields
    update_data = order_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(order, field, value)
    
    order.updated_at = datetime.utcnow()
    
    try:
        db.commit()
        db.refresh(order)
        return {"data": order, "message": "Order updated successfully"}
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating order: {str(e)}"
        )

@router.delete("/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_order(
    order_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Cancel an order
    """
    # Get the order with portfolio and user validation
    order = db.query(Order)\
        .join(Portfolio)\
        .filter(
            (Order.id == order_id) &
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Only allow cancellation of PENDING orders
    if order.status != OrderStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel {order.status} order"
        )
    
    # Update order status to CANCELLED
    order.status = OrderStatus.CANCELLED
    order.updated_at = datetime.utcnow()
    
    try:
        db.commit()
        return None
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error cancelling order: {str(e)}"
        )

# Trade endpoints
@router.get("/trades/", response_model=TradeListResponse)
def list_trades(
    portfolio_id: Optional[int] = None,
    symbol: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    List trades with optional filtering
    """
    # In a real system, trades would be stored in a separate table
    # For now, we'll return an empty list as a placeholder
    return {"data": []}

@router.get("/trades/{trade_id}", response_model=TradeResponse)
def get_trade(
    trade_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get trade by ID
    """
    # In a real system, this would fetch a trade from the database
    # For now, return a 404
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Trade not found"
    )

# Market data endpoints for trading
@router.get("/trading/pairs/", response_model=TradingPairListResponse)
def list_trading_pairs(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    List available trading pairs
    """
    # In a real system, this would fetch from an exchange API
    # For now, return some mock data
    mock_pairs = [
        {
            "symbol": "AAPL",
            "base_asset": "AAPL",
            "quote_asset": "USD",
            "min_price": 0.01,
            "max_price": 10000.00,
            "tick_size": 0.01,
            "min_quantity": 0.01,
            "max_quantity": 10000.00,
            "step_size": 0.01,
            "status": "trading"
        },
        {
            "symbol": "MSFT",
            "base_asset": "MSFT",
            "quote_asset": "USD",
            "min_price": 0.01,
            "max_price": 10000.00,
            "tick_size": 0.01,
            "min_quantity": 0.01,
            "max_quantity": 10000.00,
            "step_size": 0.01,
            "status": "trading"
        },
        {
            "symbol": "GOOGL",
            "base_asset": "GOOGL",
            "quote_asset": "USD",
            "min_price": 0.01,
            "max_price": 10000.00,
            "tick_size": 0.01,
            "min_quantity": 0.01,
            "max_quantity": 10000.00,
            "step_size": 0.01,
            "status": "trading"
        }
    ]
    
    return {"data": [TradingPair(**pair) for pair in mock_pairs]}

@router.get("/trading/orderbook/{symbol}", response_model=OrderBookResponse)
def get_order_book(
    symbol: str,
    limit: int = 10,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get order book for a symbol
    """
    # In a real system, this would fetch from an exchange API
    # For now, return mock data
    import random
    
    def generate_levels(price: float, count: int, is_bid: bool) -> List[Dict[str, Any]]:
        levels = []
        for i in range(count):
            if is_bid:
                price_level = price * (1 - (i * 0.01))
            else:
                price_level = price * (1 + (i * 0.01))
                
            levels.append({
                "price": round(price_level, 2),
                "quantity": round(random.uniform(1, 10), 4),
                "orders": random.randint(1, 5)
            })
        return levels
    
    current_price = get_market_price(symbol)
    
    order_book = OrderBook(
        symbol=symbol.upper(),
        timestamp=datetime.utcnow(),
        bids=generate_levels(current_price, limit, True),
        asks=generate_levels(current_price, limit, False)
    )
    
    return {"data": order_book}
