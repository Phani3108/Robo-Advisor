from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session
from .config import settings

# Create database engine
engine = create_engine(
    settings.DATABASE_URL, connect_args={"check_same_thread": False}  # SQLite specific
)

# Create a scoped session
SessionLocal = scoped_session(
    sessionmaker(autocommit=False, autoflush=False, bind=engine)
)

# Base class for models
Base = declarative_base()

def get_db():
    """Dependency to get DB session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    ""
    Initialize the database with all models.
    This should be called at application startup.
    ""
    from ..models import user, portfolio, order, market  # noqa
    
    Base.metadata.create_all(bind=engine)
    
    # Create a test user if none exists
    db = SessionLocal()
    try:
        from ..models.user import User
        from ..core.security import get_password_hash
        
        test_user = db.query(User).filter(User.username == "testuser").first()
        if not test_user:
            test_user = User(
                username="testuser",
                email="test@example.com",
                full_name="Test User",
                hashed_password=get_password_hash("testpassword"),
                is_active=True
            )
            db.add(test_user)
            db.commit()
    except Exception as e:
        print(f"Error initializing database: {e}")
        db.rollback()
    finally:
        db.close()

# Import all models to ensure they are registered with Base
from ..models import user, portfolio, order, market  # noqa
