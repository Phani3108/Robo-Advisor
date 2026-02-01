#!/usr/bin/env python3
"""
Seed the database with initial data.
"""
import asyncio
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any
from uuid import UUID, uuid4

# Add the project root to the Python path
project_root = str(Path(__file__).parent.parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.database import engine, db
from app.models import (
    User, Portfolio, Asset, Holding, Order, Trade, Position, 
    MarketData, MarketDataAggregate, UserRole, AssetType, 
    OrderStatus, OrderSide, OrderType, TimeInForce, PositionSide
)
from app.repositories import (
    UserRepository, PortfolioRepository, TradingRepository, MarketDataRepository
)

# Sample data
SAMPLE_USERS = [
    {
        "email": "admin@roboadvisor.com",
        "username": "admin",
        "hashed_password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # password: "secret"
        "full_name": "Admin User",
        "is_active": True,
        "is_verified": True,
        "role": UserRole.ADMIN,
    },
    {
        "email": "user@example.com",
        "username": "user1",
        "hashed_password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # password: "secret"
        "full_name": "Test User",
        "is_active": True,
        "is_verified": True,
        "role": UserRole.USER,
    },
]

SAMPLE_ASSETS = [
    {"symbol": "BTC/USD", "name": "Bitcoin", "type": AssetType.CRYPTO, "exchange": "binance"},
    {"symbol": "ETH/USD", "name": "Ethereum", "type": AssetType.CRYPTO, "exchange": "binance"},
    {"symbol": "AAPL", "name": "Apple Inc.", "type": AssetType.STOCK, "exchange": "nasdaq"},
    {"symbol": "GOOGL", "name": "Alphabet Inc.", "type": AssetType.STOCK, "exchange": "nasdaq"},
    {"symbol": "MSFT", "name": "Microsoft Corporation", "type": AssetType.STOCK, "exchange": "nasdaq"},
    {"symbol": "AMZN", "name": "Amazon.com, Inc.", "type": AssetType.STOCK, "exchange": "nasdaq"},
    {"symbol": "TSLA", "name": "Tesla, Inc.", "type": AssetType.STOCK, "exchange": "nasdaq"},
    {"symbol": "SPY", "name": "SPDR S&P 500 ETF", "type": AssetType.ETF, "exchange": "nyse"},
    {"symbol": "QQQ", "name": "Invesco QQQ Trust", "type": AssetType.ETF, "exchange": "nasdaq"},
    {"symbol": "GLD", "name": "SPDR Gold Shares", "type": AssetType.ETF, "exchange": "nyse"},
]

SAMPLE_PORTFOLIOS = [
    {
        "name": "Long-Term Growth",
        "description": "Long-term investment portfolio with a focus on growth",
        "initial_balance": 100000.0,
        "current_balance": 100000.0,
        "is_default": True,
        "risk_level": 4,
    },
    {
        "name": "Dividend Income",
        "description": "Portfolio focused on generating dividend income",
        "initial_balance": 50000.0,
        "current_balance": 50000.0,
        "is_default": False,
        "risk_level": 3,
    },
]

async def create_sample_users() -> Dict[str, User]:
    """Create sample users."""
    print("Creating sample users...")
    users = {}
    
    for user_data in SAMPLE_USERS:
        # Check if user already exists
        existing_user = await db.execute(
            select(User).where(User.email == user_data["email"])
        )
        existing_user = existing_user.scalar_one_or_none()
        
        if existing_user:
            print(f"User {user_data['email']} already exists, skipping...")
            users[user_data["email"]] = existing_user
            continue
        
        # Create new user
        user = User(**user_data)
        db.add(user)
        await db.flush()
        users[user_data["email"]] = user
        print(f"Created user: {user.email}")
    
    await db.commit()
    return users

async def create_sample_assets() -> Dict[str, Asset]:
    """Create sample assets."""
    print("Creating sample assets...")
    assets = {}
    
    for asset_data in SAMPLE_ASSETS:
        # Check if asset already exists
        existing_asset = await db.execute(
            select(Asset).where(
                (Asset.symbol == asset_data["symbol"]) & 
                (Asset.exchange == asset_data["exchange"])
            )
        )
        existing_asset = existing_asset.scalar_one_or_none()
        
        if existing_asset:
            print(f"Asset {asset_data['symbol']} on {asset_data['exchange']} already exists, skipping...")
            assets[asset_data["symbol"]] = existing_asset
            continue
        
        # Create new asset
        asset = Asset(**asset_data)
        db.add(asset)
        await db.flush()
        assets[asset_data["symbol"]] = asset
        print(f"Created asset: {asset.symbol} ({asset.name})")
    
    await db.commit()
    return assets

async def create_sample_portfolios(users: Dict[str, User]) -> Dict[str, Portfolio]:
    """Create sample portfolios."""
    print("Creating sample portfolios...")
    portfolios = {}
    
    # Get the test user
    test_user = users.get("user@example.com")
    if not test_user:
        print("Test user not found, skipping portfolio creation")
        return {}
    
    portfolio_repo = PortfolioRepository(db)
    
    for i, portfolio_data in enumerate(SAMPLE_PORTFOLIOS):
        # Check if portfolio already exists for this user
        existing_portfolio = await db.execute(
            select(Portfolio).where(
                (Portfolio.user_id == test_user.id) &
                (Portfolio.name == portfolio_data["name"])
            )
        )
        existing_portfolio = existing_portfolio.scalar_one_or_none()
        
        if existing_portfolio:
            print(f"Portfolio {portfolio_data['name']} already exists for user {test_user.email}, skipping...")
            portfolios[portfolio_data["name"]] = existing_portfolio
            continue
        
        # Create new portfolio
        portfolio = Portfolio(user_id=test_user.id, **portfolio_data)
        db.add(portfolio)
        await db.flush()
        
        # Set as default if it's the first one
        if i == 0:
            await portfolio_repo.set_default_portfolio(test_user.id, portfolio.id)
        
        portfolios[portfolio_data["name"]] = portfolio
        print(f"Created portfolio: {portfolio.name}")
    
    await db.commit()
    return portfolios

async def create_sample_market_data(assets: Dict[str, Asset]):
    """Create sample market data for assets."""
    print("Creating sample market data...")
    
    # Generate OHLCV data for the last 30 days
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=30)
    
    for symbol, asset in assets.items():
        # Check if we already have market data for this asset
        existing_data = await db.execute(
            select(MarketData)
            .where(MarketData.asset_id == asset.id)
            .limit(1)
        )
        existing_data = existing_data.scalar_one_or_none()
        
        if existing_data:
            print(f"Market data already exists for {symbol}, skipping...")
            continue
        
        print(f"Generating market data for {symbol}...")
        
        # Generate daily OHLCV data
        current_date = start_date
        base_price = 100.0  # Base price for the asset
        
        while current_date <= end_date:
            # Skip weekends for stocks and ETFs
            if asset.type in [AssetType.STOCK, AssetType.ETF] and current_date.weekday() >= 5:
                current_date += timedelta(days=1)
                continue
            
            # Generate random price movement
            price_change = (np.random.random() - 0.5) * 0.02  # -1% to +1% change
            open_price = base_price
            close_price = open_price * (1 + price_change)
            high_price = max(open_price, close_price) * (1 + np.random.random() * 0.01)  # Up to 1% higher
            low_price = min(open_price, close_price) * (1 - np.random.random() * 0.01)  # Up to 1% lower
            volume = int(np.random.normal(1000, 200))  # Random volume around 1000
            
            # Create market data record
            market_data = MarketData(
                asset_id=asset.id,
                timestamp=current_date,
                open=open_price,
                high=high_price,
                low=low_price,
                close=close_price,
                volume=volume,
                vwap=(high_price + low_price + close_price) / 3
            )
            db.add(market_data)
            
            # Update base price for next day
            base_price = close_price
            current_date += timedelta(days=1)
        
        await db.commit()
    
    print("Market data generation complete!")

async def create_sample_holdings(portfolios: Dict[str, Portfolio], assets: Dict[str, Asset]):
    """Create sample holdings for portfolios."""
    print("Creating sample holdings...")
    
    if not portfolios:
        print("No portfolios found, skipping holdings creation")
        return
    
    # Get the long-term growth portfolio
    growth_portfolio = portfolios.get("Long-Term Growth")
    if not growth_portfolio:
        print("Long-Term Growth portfolio not found, skipping holdings creation")
        return
    
    # Create holdings for the growth portfolio
    symbols_to_hold = ["BTC/USD", "ETH/USD", "AAPL", "GOOGL", "MSFT", "SPY"]
    
    for symbol in symbols_to_hold:
        asset = assets.get(symbol)
        if not asset:
            print(f"Asset {symbol} not found, skipping...")
            continue
        
        # Check if holding already exists
        existing_holding = await db.execute(
            select(Holding).where(
                (Holding.portfolio_id == growth_portfolio.id) &
                (Holding.asset_id == asset.id)
            )
        )
        existing_holding = existing_holding.scalar_one_or_none()
        
        if existing_holding:
            print(f"Holding for {symbol} already exists in portfolio {growth_portfolio.name}, skipping...")
            continue
        
        # Create holding with random quantity and average buy price
        quantity = float(np.random.randint(1, 10))
        average_buy_price = float(np.random.uniform(50, 500))
        
        holding = Holding(
            portfolio_id=growth_portfolio.id,
            asset_id=asset.id,
            quantity=quantity,
            average_buy_price=average_buy_price,
            current_price=average_buy_price * np.random.uniform(0.9, 1.1)  # +/- 10% from buy price
        )
        db.add(holding)
        
        # Create corresponding position
        position = Position(
            portfolio_id=growth_portfolio.id,
            asset_id=asset.id,
            symbol=asset.symbol,
            side=PositionSide.LONG,
            quantity=quantity,
            average_entry_price=average_buy_price,
            current_price=average_buy_price * np.random.uniform(0.9, 1.1),
            unrealized_pnl=quantity * (average_buy_price * 0.05),  # Random PnL
            realized_pnl=0.0
        )
        db.add(position)
        
        print(f"Created holding for {symbol} in portfolio {growth_portfolio.name}")
    
    await db.commit()

async def create_sample_orders(portfolios: Dict[str, Portfolio], assets: Dict[str, Asset]):
    """Create sample orders for portfolios."""
    print("Creating sample orders...")
    
    if not portfolios:
        print("No portfolios found, skipping orders creation")
        return
    
    # Get the long-term growth portfolio
    growth_portfolio = portfolios.get("Long-Term Growth")
    if not growth_portfolio:
        print("Long-Term Growth portfolio not found, skipping orders creation")
        return
    
    # Create some sample orders
    symbols_to_order = ["AMZN", "TSLA", "QQQ", "GLD"]
    
    for i, symbol in enumerate(symbols_order):
        asset = assets.get(symbol)
        if not asset:
            print(f"Asset {symbol} not found, skipping...")
            continue
        
        # Create order
        order_type = OrderType.LIMIT if i % 2 == 0 else OrderType.MARKET
        side = OrderSide.BUY if i % 2 == 0 else OrderSide.SELL
        quantity = float(np.random.randint(1, 5))
        price = float(np.random.uniform(50, 500)) if order_type == OrderType.LIMIT else None
        
        order = Order(
            client_order_id=f"ORDER-{uuid4().hex[:8].upper()}",
            user_id=growth_portfolio.user_id,
            portfolio_id=growth_portfolio.id,
            asset_id=asset.id,
            symbol=asset.symbol,
            type=order_type,
            side=side,
            quantity=quantity,
            price=price,
            status=OrderStatus.FILLED if i % 3 == 0 else OrderStatus.NEW,
            time_in_force=TimeInForce.GTC,
            filled_quantity=quantity if i % 3 == 0 else 0.0,
            average_fill_price=price * np.random.uniform(0.99, 1.01) if i % 3 == 0 else None,
            created_at=datetime.utcnow() - timedelta(days=np.random.randint(1, 30)),
            closed_at=datetime.utcnow() if i % 3 == 0 else None
        )
        db.add(order)
        
        # Create trade if order is filled
        if i % 3 == 0:
            trade = Trade(
                order_id=order.id,
                trade_id=f"TRADE-{uuid4().hex[:8].upper()}",
                symbol=asset.symbol,
                side=side,
                price=order.average_fill_price,
                quantity=quantity,
                commission=quantity * order.average_fill_price * 0.001,  # 0.1% commission
                commission_asset="USD",
                executed_at=order.closed_at
            )
            db.add(trade)
        
        print(f"Created {order_type.value} order for {quantity} {symbol} at {price or 'market'}")
    
    await db.commit()

async def main():
    """Main function to seed the database."""
    print("Starting database seeding...")
    
    try:
        # Create sample data
        users = await create_sample_users()
        assets = await create_sample_assets()
        portfolios = await create_sample_portfolios(users)
        await create_sample_market_data(assets)
        await create_sample_holdings(portfolios, assets)
        await create_sample_orders(portfolios, assets)
        
        print("\nDatabase seeding completed successfully!")
        
    except Exception as e:
        print(f"Error seeding database: {e}")
        await db.rollback()
        raise
    finally:
        await db.close()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
