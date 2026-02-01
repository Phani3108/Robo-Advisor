"""
Base repository class with common database operations.
"""
from typing import Any, Dict, Generic, List, Optional, Type, TypeVar, Union
from uuid import UUID
from sqlalchemy import select, update, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from ..models.base import Base

# Generic type variable for SQLAlchemy models
ModelType = TypeVar("ModelType", bound=Base)

class BaseRepository(Generic[ModelType]):
    """
    Base repository class with common CRUD operations.
    """
    
    def __init__(self, model: Type[ModelType], db_session: AsyncSession):
        """
        Initialize the repository with a model and database session.
        
        Args:
            model: SQLAlchemy model class
            db_session: Async database session
        """
        self.model = model
        self.db_session = db_session
    
    async def get_by_id(self, id: Union[int, UUID, str], **kwargs) -> Optional[ModelType]:
        """
        Get a record by its ID.
        
        Args:
            id: Record ID
            **kwargs: Additional filter criteria
            
        Returns:
            Optional[ModelType]: The record if found, None otherwise
        """
        query = select(self.model).where(self.model.id == id)
        
        # Add any additional filters
        for key, value in kwargs.items():
            query = query.where(getattr(self.model, key) == value)
            
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()
    
    async def get_multi(
        self, 
        *, 
        skip: int = 0, 
        limit: int = 100,
        **filters
    ) -> List[ModelType]:
        """
        Get multiple records with optional filtering and pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            **filters: Filter criteria
            
        Returns:
            List[ModelType]: List of records
        """
        query = select(self.model).offset(skip).limit(limit)
        
        # Add filters
        for key, value in filters.items():
            if isinstance(value, (list, tuple)):
                query = query.where(getattr(self.model, key).in_(value))
            else:
                query = query.where(getattr(self.model, key) == value)
                
        result = await self.db_session.execute(query)
        return result.scalars().all()
    
    async def create(self, obj_in: Union[Dict[str, Any], ModelType]) -> ModelType:
        """
        Create a new record.
        
        Args:
            obj_in: Dictionary or model instance with data to create
            
        Returns:
            ModelType: The created record
        """
        if isinstance(obj_in, dict):
            db_obj = self.model(**obj_in)
        else:
            db_obj = obj_in
            
        self.db_session.add(db_obj)
        await self.db_session.flush()
        await self.db_session.refresh(db_obj)
        return db_obj
    
    async def update(
        self, 
        db_obj: ModelType, 
        obj_in: Union[Dict[str, Any], ModelType]
    ) -> ModelType:
        """
        Update a record.
        
        Args:
            db_obj: The record to update
            obj_in: Dictionary or model instance with data to update
            
        Returns:
            ModelType: The updated record
        """
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.dict(exclude_unset=True)
            
        for field, value in update_data.items():
            setattr(db_obj, field, value)
            
        self.db_session.add(db_obj)
        await self.db_session.flush()
        await self.db_session.refresh(db_obj)
        return db_obj
    
    async def delete(self, db_obj: ModelType) -> bool:
        """
        Delete a record.
        
        Args:
            db_obj: The record to delete
            
        Returns:
            bool: True if the record was deleted
        """
        await self.db_session.delete(db_obj)
        await self.db_session.flush()
        return True
    
    async def exists(self, **filters) -> bool:
        """
        Check if a record exists with the given filters.
        
        Args:
            **filters: Filter criteria
            
        Returns:
            bool: True if a record exists, False otherwise
        """
        query = select([1]).select_from(self.model)
        
        for key, value in filters.items():
            query = query.where(getattr(self.model, key) == value)
            
        result = await self.db_session.execute(query)
        return result.scalar() is not None
    
    async def count(self, **filters) -> int:
        """
        Count records matching the given filters.
        
        Args:
            **filters: Filter criteria
            
        Returns:
            int: Number of matching records
        """
        query = select([func.count()]).select_from(self.model)
        
        for key, value in filters.items():
            query = query.where(getattr(self.model, key) == value)
            
        result = await self.db_session.execute(query)
        return result.scalar() or 0
