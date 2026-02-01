# Robo Advisor Database Schema

This document outlines the database schema for the Robo Advisor application, including entity relationships, table structures, and repository usage.

## Table of Contents

1. [Database Models](#database-models)
2. [Repository Layer](#repository-layer)
3. [Migrations](#migrations)
4. [Initialization & Seeding](#initialization--seeding)
5. [Usage Examples](#usage-examples)

## Database Models

### Core Entities

#### User
- Represents application users with authentication details
- Fields: id, email, username, hashed_password, full_name, is_active, is_verified, role, preferences, created_at, updated_at

#### Portfolio
- Represents a user's investment portfolio
- Fields: id, user_id, name, description, initial_balance, current_balance, is_default, risk_level, created_at, updated_at
- Relationships: One-to-Many with User, One-to-Many with Order, One-to-Many with Position

#### Asset
- Represents tradable assets (stocks, crypto, etc.)
- Fields: id, symbol, name, type, exchange, currency, is_active, created_at, updated_at
- Types: STOCK, CRYPTO, FOREX, ETF, COMMODITY, INDEX

### Trading Entities

#### Order
- Represents trading orders
- Fields: id, client_order_id, user_id, portfolio_id, asset_id, symbol, type, side, quantity, price, status, time_in_force, filled_quantity, average_fill_price, created_at, updated_at, closed_at
- Types: MARKET, LIMIT, STOP, STOP_LIMIT, TRAILING_STOP, MARKET_IF_TOUCHED
- Sides: BUY, SELL
- Status: NEW, PARTIALLY_FILLED, FILLED, CANCELED, REJECTED, EXPIRED
- Time in Force: DAY, GTC, OPG, CLS, IOC, FOK

#### Trade
- Represents executed trades
- Fields: id, order_id, trade_id, symbol, side, price, quantity, commission, commission_asset, executed_at, created_at

#### Position
- Represents open positions in a portfolio
- Fields: id, portfolio_id, asset_id, symbol, side, quantity, average_entry_price, current_price, unrealized_pnl, realized_pnl, created_at, updated_at
- Sides: LONG, SHORT

### Market Data Entities

#### MarketData
- Raw market data points
- Fields: id, asset_id, timestamp, open, high, low, close, volume, vwap, trade_count, created_at

#### MarketDataAggregate
- Aggregated market data (OHLCV)
- Fields: id, asset_id, timestamp, timeframe, open, high, low, close, volume, vwap, trade_count, created_at

## Repository Layer

The repository layer provides an abstraction over data access and encapsulates database operations.

### BaseRepository
Base class providing common CRUD operations.

### Specialized Repositories

#### UserRepository
- User management and authentication
- Methods: get_by_email, get_by_username, authenticate, create, update, delete, etc.

#### PortfolioRepository
- Portfolio management
- Methods: get_user_portfolios, get_portfolio_holdings, update_balance, set_default_portfolio, etc.

#### TradingRepository
- Trading operations
- Methods: create_order, update_order_status, get_trades_for_order, get_position, update_position, get_portfolio_positions, etc.

#### MarketDataRepository
- Market data operations
- Methods: get_latest_price, get_historical_data, get_assets_with_market_data, get_asset_price_history, get_correlation_matrix, etc.

## Migrations

Database migrations are managed using Alembic.

### Initializing Migrations
```bash
alembic init migrations
```

### Creating a New Migration
```bash
alembic revision --autogenerate -m "description of changes"
```

### Applying Migrations
```bash
alembic upgrade head
```

### Reverting a Migration
```bash
alembic downgrade -1
```

## Initialization & Seeding

### Initialize Database
```bash
python -m scripts.init_db
```

### Seed with Sample Data
```bash
python -m scripts.seed_db
```

## Usage Examples

### Using Repositories

```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.repositories import UserRepository, PortfolioRepository, TradingRepository
from app.db.database import get_db_session

# Initialize database session
engine = create_async_engine("postgresql+asyncpg://user:password@localhost/dbname")
SessionLocal = async_sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Get a session
async with SessionLocal() as session:
    # User operations
    user_repo = UserRepository(session)
    user = await user_repo.get_by_email("user@example.com")
    
    # Portfolio operations
    portfolio_repo = PortfolioRepository(session)
    portfolios = await portfolio_repo.get_user_portfolios(user.id)
    
    # Trading operations
    trading_repo = TradingRepository(session)
    orders = await trading_repo.get_open_orders(portfolio_id=portfolios[0].id)
    
    # Market data operations
    market_data_repo = MarketDataRepository(session)
    btc_data = await market_data_repo.get_asset_price_history(
        asset_id=btc_asset.id,
        start_date=datetime.utcnow() - timedelta(days=30),
        end_date=datetime.utcnow(),
        interval='1d',
        price_type='close'
    )
```

### Transaction Management

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import User

async def transfer_funds(session: AsyncSession, from_user_id: int, to_user_id: int, amount: float):
    async with session.begin():
        # Get users with row-level locking
        from_user = await session.execute(
            select(User).where(User.id == from_user_id).with_for_update()
        )
        to_user = await session.execute(
            select(User).where(User.id == to_user_id).with_for_update()
        )
        
        from_user = from_user.scalar_one()
        to_user = to_user.scalar_one()
        
        # Perform transfer
        from_user.balance -= amount
        to_user.balance += amount
        
        # Changes will be committed when the context manager exits
```

## Best Practices

1. Always use repositories for database access
2. Keep business logic out of repositories
3. Use transactions for operations that modify multiple records
4. Prefer async/await for database operations
5. Use proper indexing for frequently queried fields
6. Implement proper error handling and logging
7. Use environment variables for sensitive configuration

## Indexes

Key indexes have been created for performance:
- User: email, username (unique)
- Portfolio: user_id, (user_id, is_default)
- Order: user_id, portfolio_id, status, created_at
- Trade: order_id, executed_at
- Position: portfolio_id, asset_id, side
- MarketData: (asset_id, timestamp)
- MarketDataAggregate: (asset_id, timeframe, timestamp)

## Data Validation

Data validation is handled at both the model and API levels:
- SQLAlchemy validators for type and constraint checking
- Pydantic models for API request/response validation
- Custom validators for business rules

## Performance Considerations

1. Use `selectinload()` for eager loading of related objects
2. Limit the number of records returned with pagination
3. Use `yield_per()` for large result sets
4. Consider read replicas for reporting queries
5. Implement caching for frequently accessed data

## Security

- Passwords are hashed using bcrypt
- Sensitive data is encrypted at rest
- Row-level security policies for multi-tenancy
- SQL injection prevention via parameterized queries
- Rate limiting on authentication endpoints

## Monitoring

Key metrics to monitor:
- Query execution time
- Connection pool usage
- Replication lag
- Deadlocks and long-running transactions
- Storage usage and growth

## Backup and Recovery

Regular database backups should be configured:
- Daily full backups
- Transaction log backups every 15 minutes
- Point-in-time recovery capability
- Test restoration procedures regularly

## Scaling

Considerations for scaling:
- Read replicas for read-heavy workloads
- Sharding for very large datasets
- Connection pooling
- Query optimization and indexing

## Troubleshooting

Common issues and solutions:
- Connection timeouts: Increase pool size or timeout settings
- Deadlocks: Review transaction isolation levels and query patterns
- Performance issues: Check for missing indexes or inefficient queries
- Replication lag: Monitor and adjust replication settings

## Future Enhancements

1. Implement change data capture for real-time updates
2. Add support for time-series data compression
3. Implement materialized views for common aggregations
4. Add support for graph database relationships
5. Implement full-text search for assets and users
