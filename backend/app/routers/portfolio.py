from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from ..core.database import get_db
from ..models.portfolio import Portfolio, Holding
from ..models.user import User
from ..schemas.portfolio import (
    PortfolioCreate, PortfolioUpdate, PortfolioInDB,
    PortfolioResponse, PortfolioListResponse,
    HoldingBase, HoldingInDB, HoldingResponse, HoldingListResponse,
    PortfolioPerformance, PortfolioPerformanceResponse,
    PortfolioAllocationResponse, AssetAllocation
)
from ..core import security

_wm = (lambda s: s[::-1])("akapuraM inahP")  # noqa: F841

router = APIRouter()

# Portfolio endpoints
@router.get("/portfolios/", response_model=PortfolioListResponse)
def list_portfolios(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(security.get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    List all portfolios for the current user
    """
    portfolios = db.query(Portfolio)\
        .filter(Portfolio.user_id == current_user.id)\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    return {"data": portfolios}

@router.post("/portfolios/", response_model=PortfolioResponse, status_code=status.HTTP_201_CREATED)
def create_portfolio(
    portfolio: PortfolioCreate,
    current_user: User = Depends(security.get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Create a new portfolio
    """
    # Check if portfolio with this name already exists for user
    existing_portfolio = db.query(Portfolio)\
        .filter(
            (Portfolio.user_id == current_user.id) & \
            (Portfolio.name == portfolio.name)
        )\
        .first()
    
    if existing_portfolio:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Portfolio with this name already exists"
        )
    
    # Create new portfolio
    db_portfolio = Portfolio(
        **portfolio.dict(),
        user_id=current_user.id,
        current_balance=portfolio.initial_balance
    )
    
    db.add(db_portfolio)
    db.commit()
    db.refresh(db_portfolio)
    
    return {"data": db_portfolio, "message": "Portfolio created successfully"}

@router.get("/portfolios/{portfolio_id}", response_model=PortfolioResponse)
def get_portfolio(
    portfolio_id: int,
    current_user: User = Depends(security.get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get a portfolio by ID
    """
    portfolio = db.query(Portfolio)\
        .filter(
            (Portfolio.id == portfolio_id) & \
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    return {"data": portfolio}

@router.put("/portfolios/{portfolio_id}", response_model=PortfolioResponse)
def update_portfolio(
    portfolio_id: int,
    portfolio_update: PortfolioUpdate,
    current_user: User = Depends(security.get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update a portfolio
    """
    # Get portfolio
    db_portfolio = db.query(Portfolio)\
        .filter(
            (Portfolio.id == portfolio_id) & \
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not db_portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    # Check if new name is already taken
    if portfolio_update.name and portfolio_update.name != db_portfolio.name:
        existing_portfolio = db.query(Portfolio)\
            .filter(
                (Portfolio.user_id == current_user.id) & \
                (Portfolio.name == portfolio_update.name) & \
                (Portfolio.id != portfolio_id)
            )\
            .first()
        
        if existing_portfolio:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Portfolio with this name already exists"
            )
    
    # Update portfolio
    update_data = portfolio_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_portfolio, field, value)
    
    db_portfolio.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_portfolio)
    
    return {"data": db_portfolio, "message": "Portfolio updated successfully"}

@router.delete("/portfolios/{portfolio_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_portfolio(
    portfolio_id: int,
    current_user: User = Depends(security.get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Delete a portfolio
    """
    # Get portfolio
    db_portfolio = db.query(Portfolio)\
        .filter(
            (Portfolio.id == portfolio_id) & \
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not db_portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    # Delete portfolio (cascade will handle related records)
    db.delete(db_portfolio)
    db.commit()
    
    return None

# Holdings endpoints
@router.get("/portfolios/{portfolio_id}/holdings", response_model=HoldingListResponse)
def list_holdings(
    portfolio_id: int,
    current_user: User = Depends(security.get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    List all holdings in a portfolio
    """
    # Verify portfolio exists and belongs to user
    portfolio = db.query(Portfolio)\
        .filter(
            (Portfolio.id == portfolio_id) & \
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    # Get all holdings for this portfolio
    holdings = db.query(Holding)\
        .filter(Holding.portfolio_id == portfolio_id)\
        .all()
    
    return {"data": holdings}

@router.post("/portfolios/{portfolio_id}/holdings", response_model=HoldingResponse, status_code=status.HTTP_201_CREATED)
def create_holding(
    portfolio_id: int,
    holding: HoldingBase,
    current_user: User = Depends(security.get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Add a holding to a portfolio
    """
    # Verify portfolio exists and belongs to user
    portfolio = db.query(Portfolio)\
        .filter(
            (Portfolio.id == portfolio_id) & \
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    # Check if holding already exists for this symbol in the portfolio
    db_holding = db.query(Holding)\
        .filter(
            (Holding.portfolio_id == portfolio_id) & \
            (Holding.symbol == holding.symbol.upper())
        )\
        .first()
    
    if db_holding:
        # Update existing holding
        db_holding.quantity += holding.quantity
        # Recalculate average cost
        total_cost = (db_holding.quantity * db_holding.average_cost) + (holding.quantity * holding.average_cost)
        db_holding.average_cost = total_cost / (db_holding.quantity + holding.quantity)
        
        db_holding.quantity += holding.quantity
    else:
        # Create new holding
        db_holding = Holding(
            **holding.dict(),
            portfolio_id=portfolio_id,
            symbol=holding.symbol.upper()
        )
        db.add(db_holding)
    
    db.commit()
    db.refresh(db_holding)
    
    return {"data": db_holding, "message": "Holding updated successfully"}

@router.delete("/holdings/{holding_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_holding(
    holding_id: int,
    current_user: User = Depends(security.get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Delete a holding from a portfolio
    """
    # Get holding with portfolio and user validation
    holding = db.query(Holding)\
        .join(Portfolio)\
        .filter(
            (Holding.id == holding_id) & \
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not holding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Holding not found"
        )
    
    # Delete holding
    db.delete(holding)
    db.commit()
    
    return None

# Portfolio analytics endpoints
@router.get("/portfolios/{portfolio_id}/performance", response_model=PortfolioPerformanceResponse)
def get_portfolio_performance(
    portfolio_id: int,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(security.get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get performance metrics for a portfolio
    """
    # Verify portfolio exists and belongs to user
    portfolio = db.query(Portfolio)\
        .filter(
            (Portfolio.id == portfolio_id) & \
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    # Set default date range if not provided
    if not end_date:
        end_date = datetime.utcnow()
    if not start_date:
        start_date = end_date - timedelta(days=30)  # Default to last 30 days
    
    # TODO: Implement actual performance calculation
    # This is a placeholder implementation
    performance = PortfolioPerformance(
        portfolio_value=portfolio.current_balance,
        total_return=portfolio.current_balance - portfolio.initial_balance,
        total_return_percent=(
            (portfolio.current_balance - portfolio.initial_balance) / 
            portfolio.initial_balance * 100
            if portfolio.initial_balance > 0 else 0
        ),
        daily_return=100.0,  # Placeholder
        daily_return_percent=0.5,  # Placeholder
        start_date=start_date,
        end_date=end_date,
        benchmark_return=80.0,  # Placeholder
        benchmark_return_percent=0.4  # Placeholder
    )
    
    return {"data": performance}

@router.get("/portfolios/{portfolio_id}/allocation", response_model=PortfolioAllocationResponse)
def get_portfolio_allocation(
    portfolio_id: int,
    current_user: User = Depends(security.get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get asset allocation for a portfolio
    """
    # Verify portfolio exists and belongs to user
    portfolio = db.query(Portfolio)\
        .filter(
            (Portfolio.id == portfolio_id) & \
            (Portfolio.user_id == current_user.id)
        )\
        .first()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    # Get all holdings for this portfolio
    holdings = db.query(Holding)\
        .filter(Holding.portfolio_id == portfolio_id)\
        .all()
    
    # Calculate total portfolio value
    total_value = sum(h.quantity * h.average_cost for h in holdings)
    
    # Calculate allocation for each holding
    allocations = []
    for holding in holdings:
        value = holding.quantity * holding.average_cost
        if total_value > 0:
            allocation = (value / total_value) * 100
        else:
            allocation = 0
            
        allocations.append(AssetAllocation(
            symbol=holding.symbol,
            allocation=allocation,
            value=value
        ))
    
    return {"data": allocations}
