#!/usr/bin/env python3
"""
Initialize the database and apply migrations.
"""
import asyncio
import os
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = str(Path(__file__).parent.parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app.db.init_db import init_database, create_tables
from app.db.database import engine
from app.db.base import Base

async def init():
    """Initialize the database and apply migrations."""
    print("Initializing database...")
    await init_database()
    print("Database initialized.")
    
    print("Creating tables...")
    await create_tables()
    print("Tables created.")
    
    # Apply migrations
    print("Applying migrations...")
    from alembic.config import Config
    from alembic import command
    
    # Set up Alembic config
    alembic_cfg = Config("alembic.ini")
    
    # Generate a new migration
    print("Generating migrations...")
    command.revision(alembic_cfg, autogenerate=True, message="Initial migration")
    
    # Apply migrations
    print("Applying migrations...")
    command.upgrade(alembic_cfg, "head")
    
    print("Database initialization complete!")

if __name__ == "__main__":
    asyncio.run(init())
