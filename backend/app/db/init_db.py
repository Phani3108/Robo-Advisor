"""
Database initialization and setup.
"""
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.sql import text
import os
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get database URL from environment or use default
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost/roboadvisor"
)

# SQL to check if database exists
CHECK_DB_EXISTS = """
SELECT 1 FROM pg_database WHERE datname = :dbname
"""

# SQL to create database
CREATE_DB = """
CREATE DATABASE {dbname}
"""

async def init_database():
    """Initialize the database if it doesn't exist."""
    # Connect to postgres database to check/create our database
    postgres_url = DATABASE_URL.rsplit('/', 1)[0] + '/postgres'
    engine = create_async_engine(
        postgres_url,
        isolation_level="AUTOCOMMIT"
    )
    
    db_name = DATABASE_URL.split('/')[-1]
    
    async with engine.connect() as conn:
        # Check if database exists
        result = await conn.execute(
            text(CHECK_DB_EXISTS),
            {"dbname": db_name}
        )
        db_exists = result.scalar() is not None
        
        if not db_exists:
            logger.info(f"Creating database: {db_name}")
            await conn.execute(text(CREATE_DB.format(dbname=db_name)))
            logger.info(f"Database {db_name} created successfully")
    
    await engine.dispose()

async def create_tables():
    """Create all tables in the database."""
    from sqlalchemy.ext.asyncio import create_async_engine
    from ..models import Base
    
    engine = create_async_engine(DATABASE_URL)
    
    async with engine.begin() as conn:
        logger.info("Creating database tables...")
        await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created successfully")
    
    await engine.dispose()

async def init():
    """Initialize database and create tables."""
    try:
        await init_database()
        await create_tables()
        logger.info("Database initialization completed successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(init())
