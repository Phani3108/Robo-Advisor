"""
User repository with user-specific database operations.
"""
from typing import Optional, List
from uuid import UUID
from sqlalchemy import select, update, delete, or_
from sqlalchemy.ext.asyncio import AsyncSession
from ..models.user import User, UserRole
from .base import BaseRepository

class UserRepository(BaseRepository[User]):
    """
    Repository for User model with user-specific operations.
    """
    
    def __init__(self, db_session: AsyncSession):
        super().__init__(User, db_session)
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get a user by email.
        
        Args:
            email: User's email address
            
        Returns:
            Optional[User]: The user if found, None otherwise
        """
        query = select(User).where(User.email == email)
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()
    
    async def get_by_username(self, username: str) -> Optional[User]:
        """
        Get a user by username.
        
        Args:
            username: User's username
            
        Returns:
            Optional[User]: The user if found, None otherwise
        """
        query = select(User).where(User.username == username)
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()
    
    async def get_by_credentials(self, username_or_email: str) -> Optional[User]:
        """
        Get a user by username or email.
        
        Args:
            username_or_email: Username or email address
            
        Returns:
            Optional[User]: The user if found, None otherwise
        """
        query = select(User).where(
            or_(
                User.username == username_or_email,
                User.email == username_or_email
            )
        )
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()
    
    async def update_last_login(self, user_id: UUID) -> None:
        """
        Update the last login timestamp for a user.
        
        Args:
            user_id: ID of the user to update
        """
        from sqlalchemy.sql import func
        
        query = (
            update(User)
            .where(User.id == user_id)
            .values(last_login=func.now())
        )
        await self.db_session.execute(query)
    
    async def get_users_by_role(self, role: UserRole) -> List[User]:
        """
        Get all users with a specific role.
        
        Args:
            role: User role to filter by
            
        Returns:
            List[User]: List of users with the specified role
        """
        query = select(User).where(User.role == role)
        result = await self.db_session.execute(query)
        return result.scalars().all()
    
    async def search_users(
        self,
        search_term: str,
        skip: int = 0,
        limit: int = 10
    ) -> List[User]:
        """
        Search users by username, email, or full name.
        
        Args:
            search_term: Term to search for
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[User]: List of matching users
        """
        search = f"%{search_term}%"
        query = (
            select(User)
            .where(
                or_(
                    User.username.ilike(search),
                    User.email.ilike(search),
                    User.full_name.ilike(search)
                )
            )
            .offset(skip)
            .limit(limit)
        )
        result = await self.db_session.execute(query)
        return result.scalars().all()
    
    async def deactivate_user(self, user_id: UUID) -> bool:
        """
        Deactivate a user account.
        
        Args:
            user_id: ID of the user to deactivate
            
        Returns:
            bool: True if the user was deactivated, False otherwise
        """
        query = (
            update(User)
            .where(User.id == user_id)
            .values(is_active=False)
            .returning(User.id)
        )
        result = await self.db_session.execute(query)
        return result.scalar() is not None
    
    async def update_user_role(self, user_id: UUID, role: UserRole) -> bool:
        """
        Update a user's role.
        
        Args:
            user_id: ID of the user to update
            role: New role for the user
            
        Returns:
            bool: True if the role was updated, False otherwise
        """
        query = (
            update(User)
            .where(User.id == user_id)
            .values(role=role)
            .returning(User.id)
        )
        result = await self.db_session.execute(query)
        return result.scalar() is not None
