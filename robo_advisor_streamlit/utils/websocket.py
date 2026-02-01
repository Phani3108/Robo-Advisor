"""
WebSocket utilities for the Robo Advisor frontend.
"""
import json
import asyncio
import logging
from typing import Dict, List, Callable, Any, Optional, Set
from dataclasses import dataclass, field
import uuid
import time

import websockets
from websockets.exceptions import ConnectionClosed

from ..config import WS_BASE_URL, WS_RECONNECT_DELAY, WS_MAX_RETRIES, WS_HEARTBEAT_INTERVAL
from ..utils.auth import get_auth_token

logger = logging.getLogger(__name__)

# Type aliases
MessageCallback = Callable[[Dict[str, Any]], None]

@dataclass
class Subscription:
    """Represents a WebSocket channel subscription."""
    channel: str
    symbol: Optional[str] = None
    callback: Optional[MessageCallback] = None
    
    @property
    def key(self) -> str:
        """Get a unique key for this subscription."""
        if self.symbol:
            return f"{self.channel}:{self.symbol}"
        return self.channel

class WebSocketManager:
    """
    Manages WebSocket connections and subscriptions.
    
    This class handles the WebSocket connection, automatic reconnection,
    message routing, and subscription management.
    """
    
    def __init__(self):
        self.ws = None
        self.connected = False
        self.connection_id = str(uuid.uuid4())
        self.subscriptions: Dict[str, Subscription] = {}
        self.callbacks: Dict[str, List[MessageCallback]] = {}
        self.message_queue = asyncio.Queue()
        self.pending_subscriptions: Set[str] = set()
        self.reconnect_attempts = 0
        self.last_heartbeat = 0
        self.loop = None
        self.connection_task = None
        self.consumer_task = None
        self.heartbeat_task = None
        self._lock = asyncio.Lock()
    
    async def connect(self) -> None:
        """Establish a WebSocket connection."""
        if self.connected:
            return
            
        self.connected = False
        self.reconnect_attempts = 0
        
        # Get authentication token
        token = get_auth_token()
        if not token:
            logger.warning("No authentication token available for WebSocket connection")
            return
        
        # WebSocket URL with authentication
        ws_url = f"{WS_BASE_URL}/ws?token={token}&client_id={self.connection_id}"
        
        try:
            logger.info(f"Connecting to WebSocket at {ws_url}")
            async with self._lock:
                self.ws = await websockets.connect(ws_url, ping_interval=30, ping_timeout=10)
                self.connected = True
                self.last_heartbeat = time.time()
                
                # Start background tasks
                self.loop = asyncio.get_running_loop()
                self.consumer_task = asyncio.create_task(self._consumer())
                self.heartbeat_task = asyncio.create_task(self._heartbeat())
                
                # Resubscribe to channels
                await self._resubscribe()
                
                logger.info("WebSocket connected successfully")
                
        except Exception as e:
            logger.error(f"WebSocket connection failed: {e}")
            await self._handle_disconnect()
            raise
    
    async def disconnect(self) -> None:
        """Close the WebSocket connection."""
        await self._handle_disconnect()
    
    async def _handle_disconnect(self) -> None:
        """Handle disconnection and cleanup."""
        async with self._lock:
            self.connected = False
            
            # Cancel background tasks
            if self.heartbeat_task:
                self.heartbeat_task.cancel()
                self.heartbeat_task = None
                
            if self.consumer_task:
                self.consumer_task.cancel()
                self.consumer_task = None
            
            # Close the WebSocket connection
            if self.ws:
                try:
                    await self.ws.close()
                except Exception as e:
                    logger.error(f"Error closing WebSocket: {e}")
                self.ws = None
            
            logger.info("WebSocket disconnected")
            
            # Schedule reconnection if there are active subscriptions
            if self.subscriptions:
                asyncio.create_task(self._reconnect())
    
    async def _reconnect(self) -> None:
        """Attempt to reconnect with exponential backoff."""
        if self.reconnect_attempts >= WS_MAX_RETRIES:
            logger.error("Max reconnection attempts reached")
            return
            
        delay = WS_RECONNECT_DELAY * (2 ** self.reconnect_attempts)
        self.reconnect_attempts += 1
        
        logger.info(f"Attempting to reconnect in {delay} seconds (attempt {self.reconnect_attempts}/{WS_MAX_RETRIES})")
        
        await asyncio.sleep(delay)
        
        try:
            await self.connect()
        except Exception as e:
            logger.error(f"Reconnection attempt {self.reconnect_attempts} failed: {e}")
    
    async def _consumer(self) -> None:
        """Consume messages from the WebSocket."""
        try:
            while self.connected and self.ws:
                try:
                    message = await self.ws.recv()
                    await self._process_message(message)
                except ConnectionClosed as e:
                    logger.warning(f"WebSocket connection closed: {e}")
                    await self._handle_disconnect()
                    break
                except Exception as e:
                    logger.error(f"Error receiving message: {e}")
                    await asyncio.sleep(1)  # Prevent tight loop on errors
        except asyncio.CancelledError:
            logger.debug("WebSocket consumer task cancelled")
            raise
        except Exception as e:
            logger.error(f"WebSocket consumer error: {e}")
            await self._handle_disconnect()
    
    async def _heartbeat(self) -> None:
        """Send periodic heartbeats to keep the connection alive."""
        try:
            while self.connected and self.ws:
                try:
                    await asyncio.sleep(WS_HEARTBEAT_INTERVAL)
                    if self.connected and self.ws:
                        await self.send_message({"type": "ping"})
                except Exception as e:
                    logger.error(f"Error sending heartbeat: {e}")
                    await self._handle_disconnect()
                    break
        except asyncio.CancelledError:
            logger.debug("Heartbeat task cancelled")
            raise
    
    async def _process_message(self, message: str) -> None:
        """Process an incoming WebSocket message."""
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            # Update last heartbeat on pong
            if message_type == "pong":
                self.last_heartbeat = time.time()
                return
                
            # Handle subscription confirmations
            if message_type == "subscribed":
                channel = data.get("channel")
                symbol = data.get("symbol")
                if channel and symbol:
                    self.pending_subscriptions.discard(f"{channel}:{symbol}")
                elif channel:
                    self.pending_subscriptions.discard(channel)
                return
            
            # Route the message to the appropriate callbacks
            channel = data.get("channel")
            symbol = data.get("symbol")
            
            # Call global callbacks first
            for callback in self.callbacks.get("*", []):
                try:
                    callback(data)
                except Exception as e:
                    logger.error(f"Error in global callback: {e}")
            
            # Call channel-specific callbacks
            if channel:
                channel_key = f"{channel}:{symbol}" if symbol else channel
                for callback in self.callbacks.get(channel_key, []):
                    try:
                        callback(data)
                    except Exception as e:
                        logger.error(f"Error in callback for {channel_key}: {e}")
                
                # Also call callbacks registered without symbol
                if symbol:
                    for callback in self.callbacks.get(channel, []):
                        try:
                            callback(data)
                        except Exception as e:
                            logger.error(f"Error in callback for {channel}: {e}")
            
            # Put the message in the queue for streamlit components
            await self.message_queue.put(data)
            
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON message: {message}")
        except Exception as e:
            logger.error(f"Error processing message: {e}")
    
    async def send_message(self, message: Dict[str, Any]) -> None:
        """Send a message through the WebSocket."""
        if not self.connected or not self.ws:
            logger.warning("Cannot send message: WebSocket not connected")
            return
            
        try:
            await self.ws.send(json.dumps(message))
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            await self._handle_disconnect()
    
    async def subscribe(self, channel: str, symbol: Optional[str] = None, callback: Optional[MessageCallback] = None) -> None:
        """
        Subscribe to a WebSocket channel.
        
        Args:
            channel: The channel to subscribe to (e.g., 'ticker', 'trades', 'orderbook')
            symbol: Optional symbol to filter the subscription
            callback: Optional callback function to handle messages
        """
        subscription = Subscription(channel=channel, symbol=symbol, callback=callback)
        sub_key = subscription.key
        
        # Add to subscriptions
        if sub_key not in self.subscriptions:
            self.subscriptions[sub_key] = subscription
            
            # Register callback if provided
            if callback:
                if sub_key not in self.callbacks:
                    self.callbacks[sub_key] = []
                self.callbacks[sub_key].append(callback)
            
            # Send subscription message if connected
            if self.connected and self.ws:
                await self._send_subscription(channel, symbol)
    
    async def unsubscribe(self, channel: str, symbol: Optional[str] = None) -> None:
        """
        Unsubscribe from a WebSocket channel.
        
        Args:
            channel: The channel to unsubscribe from
            symbol: Optional symbol to filter the unsubscription
        """
        sub_key = f"{channel}:{symbol}" if symbol else channel
        
        if sub_key in self.subscriptions:
            # Send unsubscribe message if connected
            if self.connected and self.ws and not self.pending_subscriptions:
                await self._send_unsubscription(channel, symbol)
            
            # Remove from subscriptions and callbacks
            del self.subscriptions[sub_key]
            if sub_key in self.callbacks:
                del self.callbacks[sub_key]
    
    async def _send_subscription(self, channel: str, symbol: Optional[str] = None) -> None:
        """Send a subscription message to the WebSocket server."""
        message = {"type": "subscribe", "channel": channel}
        if symbol:
            message["symbol"] = symbol
        
        sub_key = f"{channel}:{symbol}" if symbol else channel
        self.pending_subscriptions.add(sub_key)
        
        await self.send_message(message)
    
    async def _send_unsubscription(self, channel: str, symbol: Optional[str] = None) -> None:
        """Send an unsubscription message to the WebSocket server."""
        message = {"type": "unsubscribe", "channel": channel}
        if symbol:
            message["symbol"] = symbol
        
        sub_key = f"{channel}:{symbol}" if symbol else channel
        self.pending_subscriptions.discard(sub_key)
        
        await self.send_message(message)
    
    async def _resubscribe(self) -> None:
        """Resubscribe to all active subscriptions."""
        if not self.subscriptions:
            return
            
        logger.info(f"Resubscribing to {len(self.subscriptions)} channels")
        
        # Group subscriptions by channel to minimize messages
        channels = {}
        for sub in self.subscriptions.values():
            if sub.channel not in channels:
                channels[sub.channel] = set()
            if sub.symbol:
                channels[sub.channel].add(sub.symbol)
        
        # Send subscription messages
        for channel, symbols in channels.items():
            if symbols:
                for symbol in symbols:
                    await self._send_subscription(channel, symbol)
            else:
                await self._send_subscription(channel)
    
    def register_callback(self, channel: str, symbol: Optional[str], callback: MessageCallback) -> None:
        """
        Register a callback for messages on a specific channel and symbol.
        
        Args:
            channel: The channel to listen on
            symbol: Optional symbol to filter messages
            callback: The callback function to call when a message is received
        """
        sub_key = f"{channel}:{symbol}" if symbol else channel
        
        if sub_key not in self.callbacks:
            self.callbacks[sub_key] = []
        
        if callback not in self.callbacks[sub_key]:
            self.callbacks[sub_key].append(callback)
    
    def unregister_callback(self, channel: str, symbol: Optional[str], callback: MessageCallback) -> None:
        """
        Unregister a callback.
        
        Args:
            channel: The channel the callback is registered on
            symbol: Optional symbol the callback is registered for
            callback: The callback function to unregister
        """
        sub_key = f"{channel}:{symbol}" if symbol else channel
        
        if sub_key in self.callbacks and callback in self.callbacks[sub_key]:
            self.callbacks[sub_key].remove(callback)
            
            # Clean up empty callback lists
            if not self.callbacks[sub_key]:
                del self.callbacks[sub_key]
    
    async def get_next_message(self, timeout: float = 10.0) -> Optional[Dict[str, Any]]:
        """
        Get the next message from the message queue.
        
        Args:
            timeout: Maximum time to wait for a message, in seconds
            
        Returns:
            The next message, or None if the timeout is reached
        """
        try:
            return await asyncio.wait_for(self.message_queue.get(), timeout=timeout)
        except asyncio.TimeoutError:
            return None
    
    def is_connected(self) -> bool:
        """Check if the WebSocket is currently connected."""
        return self.connected and self.ws is not None and not self.ws.closed
    
    def has_pending_subscriptions(self) -> bool:
        """Check if there are any pending subscription confirmations."""
        return len(self.pending_subscriptions) > 0

# Global WebSocket manager instance
_ws_manager = None

def get_websocket_manager() -> WebSocketManager:
    """
    Get the global WebSocket manager instance.
    
    Returns:
        The WebSocketManager instance
    """
    global _ws_manager
    if _ws_manager is None:
        _ws_manager = WebSocketManager()
    return _ws_manager

async def ensure_connected() -> bool:
    """
    Ensure the WebSocket connection is established.
    
    Returns:
        bool: True if connected, False otherwise
    """
    ws = get_websocket_manager()
    if not ws.is_connected():
        try:
            await ws.connect()
            return ws.is_connected()
        except Exception as e:
            logger.error(f"Failed to connect to WebSocket: {e}")
            return False
    return True

async def close_connection() -> None:
    """Close the WebSocket connection."""
    ws = get_websocket_manager()
    if ws.is_connected():
        await ws.disconnect()

# Register cleanup on application exit
import atexit
import asyncio

def cleanup():
    """Cleanup function to be called on application exit."""
    try:
        asyncio.get_event_loop().run_until_complete(close_connection())
    except Exception as e:
        logger.error(f"Error during WebSocket cleanup: {e}")

atexit.register(cleanup)
