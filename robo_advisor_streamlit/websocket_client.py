"""
WebSocket client for real-time updates in the Streamlit frontend.
"""
import json
import asyncio
import threading
from typing import Callable, Dict, Any, Optional, List
import websockets
import logging

logger = logging.getLogger(__name__)

class WebSocketClient:
    """
    A WebSocket client that handles real-time updates from the backend.
    """
    
    def __init__(self, url: str, token: str):
        """
        Initialize the WebSocket client.
        
        Args:
            url: WebSocket server URL (e.g., 'ws://localhost:8000/ws')
            token: JWT token for authentication
        """
        self.url = f"{url}?token={token}"
        self.token = token
        self.ws = None
        self.connected = False
        self.callbacks: Dict[str, List[Callable[[Dict[str, Any]], None]]] {
            'market_data': [],
            'order_update': [],
            'trade': [],
            'portfolio_update': [],
            'error': [],
            'connect': [],
            'disconnect': []
        }
        self._event_loop = None
        self._thread = None
        self._stop_event = threading.Event()
    
    def on(self, event_type: str, callback: Callable[[Dict[str, Any]], None]):
        """
        Register a callback for a specific event type.
        
        Args:
            event_type: Type of event to listen for
            callback: Function to call when the event occurs
        """
        if event_type in self.callbacks:
            self.callbacks[event_type].append(callback)
    
    def off(self, event_type: str, callback: Callable[[Dict[str, Any]], None]):
        """
        Unregister a callback for a specific event type.
        
        Args:
            event_type: Type of event
            callback: Callback function to remove
        """
        if event_type in self.callbacks:
            if callback in self.callbacks[event_type]:
                self.callbacks[event_type].remove(callback)
    
    def _trigger_event(self, event_type: str, data: Dict[str, Any]):
        """Trigger all callbacks for an event type"""
        for callback in self.callbacks.get(event_type, []):
            try:
                callback(data)
            except Exception as e:
                logger.error(f"Error in {event_type} callback: {e}")
    
    async def _connect_async(self):
        """Connect to the WebSocket server (async)"""
        try:
            self.ws = await websockets.connect(self.url, ping_interval=30, ping_timeout=10)
            self.connected = True
            self._trigger_event('connect', {'message': 'Connected to WebSocket server'})
            
            # Start listening for messages
            await self._listen()
            
        except Exception as e:
            logger.error(f"WebSocket connection error: {e}")
            self.connected = False
            self._trigger_event('error', {'error': str(e)})
            # Try to reconnect after a delay
            await asyncio.sleep(5)
            if not self._stop_event.is_set():
                await self._connect_async()
    
    async def _listen(self):
        """Listen for incoming messages (async)"""
        try:
            while self.connected and not self._stop_event.is_set():
                try:
                    message = await asyncio.wait_for(self.ws.recv(), timeout=30)
                    self._handle_message(message)
                except asyncio.TimeoutError:
                    # Send ping to keep connection alive
                    await self.ping()
                except websockets.exceptions.ConnectionClosed:
                    logger.warning("WebSocket connection closed")
                    self.connected = False
                    self._trigger_event('disconnect', {'message': 'Connection closed'})
                    break
                    
        except Exception as e:
            logger.error(f"Error in WebSocket listener: {e}")
            self.connected = False
            self._trigger_event('error', {'error': str(e)})
    
    def _handle_message(self, message: str):
        """Handle incoming WebSocket message"""
        try:
            data = json.loads(message)
            message_type = data.get('type')
            
            if message_type == 'pong':
                return  # Ignore pong messages
                
            # Trigger appropriate callbacks
            if message_type in self.callbacks:
                self._trigger_event(message_type, data.get('data', {}))
            
            # Special handling for error messages
            if message_type == 'error':
                logger.error(f"WebSocket error: {data.get('message', 'Unknown error')}")
            
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON message: {message}")
        except Exception as e:
            logger.error(f"Error handling WebSocket message: {e}")
    
    async def subscribe(self, channels: List[str]):
        """Subscribe to one or more channels (async)"""
        if not self.connected:
            raise RuntimeError("Not connected to WebSocket server")
            
        message = {
            'type': 'subscribe',
            'channels': channels
        }
        await self.ws.send(json.dumps(message))
    
    async def unsubscribe(self, channels: List[str]):
        """Unsubscribe from one or more channels (async)"""
        if not self.connected:
            raise RuntimeError("Not connected to WebSocket server")
            
        message = {
            'type': 'unsubscribe',
            'channels': channels
        }
        await self.ws.send(json.dumps(message))
    
    async def ping(self):
        """Send a ping message to keep the connection alive (async)"""
        if self.connected:
            try:
                await self.ws.send(json.dumps({'type': 'ping'}))
            except Exception as e:
                logger.error(f"Error sending ping: {e}")
                self.connected = False
    
    async def close(self):
        """Close the WebSocket connection (async)"""
        self._stop_event.set()
        if self.ws and self.connected:
            await self.ws.close()
            self.connected = False
    
    def connect(self):
        """Connect to the WebSocket server (synchronous wrapper)"""
        if self._thread and self._thread.is_alive():
            return
            
        self._stop_event.clear()
        self._event_loop = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._run_event_loop,
            daemon=True
        )
        self._thread.start()
    
    def _run_event_loop(self):
        """Run the asyncio event loop in a separate thread"""
        asyncio.set_event_loop(self._event_loop)
        self._event_loop.run_until_complete(self._connect_async())
    
    def disconnect(self):
        """Disconnect from the WebSocket server (synchronous wrapper)"""
        if self._event_loop and self._event_loop.is_running():
            self._event_loop.call_soon_threadsafe(
                asyncio.create_task,
                self.close()
            )
    
    def subscribe_sync(self, channels: List[str]):
        """Subscribe to channels (synchronous wrapper)"""
        if self._event_loop and self._event_loop.is_running():
            self._event_loop.call_soon_threadsafe(
                asyncio.create_task,
                self.subscribe(channels)
            )
    
    def unsubscribe_sync(self, channels: List[str]):
        """Unsubscribe from channels (synchronous wrapper)"""
        if self._event_loop and self._event_loop.is_running():
            self._event_loop.call_soon_threadsafe(
                asyncio.create_task,
                self.unsubscribe(channels)
            )

# Global WebSocket client instance
_ws_client = None

def init_websocket(url: str, token: str) -> WebSocketClient:
    """
    Initialize and return the global WebSocket client.
    
    Args:
        url: WebSocket server URL
        token: JWT token for authentication
        
    Returns:
        WebSocketClient: The initialized WebSocket client
    """
    global _ws_client
    if _ws_client is not None:
        _ws_client.disconnect()
    
    _ws_client = WebSocketClient(url, token)
    return _ws_client

def get_websocket() -> Optional[WebSocketClient]:
    """
    Get the global WebSocket client instance.
    
    Returns:
        Optional[WebSocketClient]: The WebSocket client, or None if not initialized
    """
    return _ws_client

def close_websocket():
    """Close the WebSocket connection and clean up."""
    global _ws_client
    if _ws_client is not None:
        _ws_client.disconnect()
        _ws_client = None
