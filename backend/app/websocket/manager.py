from typing import Dict, List, Set, Optional, Any
import json
import asyncio
from fastapi import WebSocket
from pydantic import BaseModel
import uuid
import logging

logger = logging.getLogger(__name__)

class ConnectionManager:
    """Manages WebSocket connections and broadcasts messages to clients"""
    
    def __init__(self):
        # Maps connection IDs to WebSocket connections
        self.active_connections: Dict[str, WebSocket] = {}
        # Maps channels to sets of connection IDs
        self.channels: Dict[str, Set[str]] = {
            'market_data': set(),
            'orders': set(),
            'trades': set(),
            'portfolio': set(),
        }
        # Maps connection IDs to sets of channels
        self.connection_channels: Dict[str, Set[str]] = {}
        # Maps connection IDs to user IDs
        self.connection_users: Dict[str, int] = {}
    
    async def connect(self, websocket: WebSocket, user_id: int, channels: List[str] = None):
        """Register a new WebSocket connection"""
        connection_id = str(uuid.uuid4())
        
        # Accept the connection
        await websocket.accept()
        
        # Store the connection
        self.active_connections[connection_id] = websocket
        self.connection_users[connection_id] = user_id
        self.connection_channels[connection_id] = set()
        
        # Subscribe to channels
        if channels:
            for channel in channels:
                await self.subscribe(connection_id, channel)
        
        logger.info(f"New WebSocket connection: {connection_id} (user: {user_id})")
        return connection_id
    
    async def disconnect(self, connection_id: str):
        """Remove a WebSocket connection"""
        if connection_id in self.active_connections:
            # Unsubscribe from all channels
            if connection_id in self.connection_channels:
                for channel in list(self.connection_channels[connection_id]):
                    await self.unsubscribe(connection_id, channel)
            
            # Remove connection
            del self.active_connections[connection_id]
            if connection_id in self.connection_users:
                del self.connection_users[connection_id]
            if connection_id in self.connection_channels:
                del self.connection_channels[connection_id]
            
            logger.info(f"WebSocket disconnected: {connection_id}")
    
    async def subscribe(self, connection_id: str, channel: str):
        """Subscribe a connection to a channel"""
        if connection_id not in self.active_connections:
            return
            
        if channel not in self.channels:
            logger.warning(f"Attempted to subscribe to unknown channel: {channel}")
            return
            
        self.channels[channel].add(connection_id)
        self.connection_channels[connection_id].add(channel)
        logger.debug(f"Connection {connection_id} subscribed to {channel}")
    
    async def unsubscribe(self, connection_id: str, channel: str):
        """Unsubscribe a connection from a channel"""
        if channel in self.channels and connection_id in self.channels[channel]:
            self.channels[channel].remove(connection_id)
        
        if connection_id in self.connection_channels:
            self.connection_channels[connection_id].discard(channel)
        
        logger.debug(f"Connection {connection_id} unsubscribed from {channel}")
    
    async def send_personal_message(self, message: Any, connection_id: str):
        """Send a message to a specific connection"""
        if connection_id not in self.active_connections:
            return
        
        websocket = self.active_connections[connection_id]
        try:
            if isinstance(message, (dict, list)):
                message = json.dumps(message)
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"Error sending message to {connection_id}: {e}")
            await self.disconnect(connection_id)
    
    async def broadcast(self, message: Any, channel: str, skip_connections: List[str] = None):
        """Broadcast a message to all connections in a channel"""
        if channel not in self.channels:
            logger.warning(f"Attempted to broadcast to unknown channel: {channel}")
            return
        
        skip_connections = skip_connections or []
        
        # Prepare message
        if isinstance(message, (dict, list)):
            message = json.dumps(message)
        
        # Send to all connections in the channel
        for connection_id in list(self.channels[channel]):
            if connection_id in skip_connections:
                continue
                
            if connection_id in self.active_connections:
                websocket = self.active_connections[connection_id]
                try:
                    await websocket.send_text(message)
                except Exception as e:
                    logger.error(f"Error broadcasting to {connection_id}: {e}")
                    await self.disconnect(connection_id)
    
    async def broadcast_to_user(self, user_id: int, message: Any, channel: str):
        """Broadcast a message to all connections of a specific user in a channel"""
        if channel not in self.channels:
            return
            
        # Find all connections for this user
        user_connections = [
            conn_id for conn_id, uid in self.connection_users.items() 
            if uid == user_id and conn_id in self.channels[channel]
        ]
        
        # Prepare message
        if isinstance(message, (dict, list)):
            message = json.dumps(message)
        
        # Send to user's connections
        for connection_id in user_connections:
            if connection_id in self.active_connections:
                websocket = self.active_connections[connection_id]
                try:
                    await websocket.send_text(message)
                except Exception as e:
                    logger.error(f"Error sending to user {user_id}: {e}")
                    await self.disconnect(connection_id)

# Global instance
manager = ConnectionManager()

# WebSocket message models
class WSMessage(BaseModel):
    """Base WebSocket message model"""
    type: str
    channel: str
    data: dict
    
    def dict(self, **kwargs):
        return {"type": self.type, "channel": self.channel, "data": self.data}

class WSMarketDataMessage(WSMessage):
    """Market data WebSocket message"""
    type: str = "market_data"
    channel: str = "market_data"
    data: dict  # Should match MarketData schema

class WSOrderUpdateMessage(WSMessage):
    """Order update WebSocket message"""
    type: str = "order_update"
    channel: str = "orders"
    data: dict  # Should match Order schema

class WSTradeMessage(WSMessage):
    """Trade WebSocket message"""
    type: str = "trade"
    channel: str = "trades"
    data: dict  # Should match Trade schema

class WSPortfolioUpdateMessage(WSMessage):
    """Portfolio update WebSocket message"""
    type: str = "portfolio_update"
    channel: str = "portfolio"
    data: dict  # Portfolio summary or holding update
