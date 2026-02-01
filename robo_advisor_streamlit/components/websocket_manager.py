"""
WebSocket manager component for Streamlit that handles real-time updates.
"""
import streamlit as st
from typing import Callable, Dict, Any, List, Optional
import logging
import json

from ..websocket_client import WebSocketClient, init_websocket, get_websocket, close_websocket

logger = logging.getLogger(__name__)

class WebSocketManager:
    """
    A Streamlit component that manages WebSocket connections and real-time updates.
    """
    
    def __init__(self, websocket_url: str, token: str):
        """
        Initialize the WebSocket manager.
        
        Args:
            websocket_url: Base URL of the WebSocket server (e.g., 'ws://localhost:8000')
            token: JWT token for authentication
        """
        self.websocket_url = websocket_url
        self.token = token
        self.initialized = False
        
        # Initialize WebSocket client
        self._init_websocket()
    
    def _init_websocket(self):
        """Initialize the WebSocket client if not already done"""
        if not self.initialized:
            try:
                # Initialize WebSocket client
                self.ws_client = init_websocket(f"{self.websocket_url}/ws", self.token)
                
                # Register default error handler
                self.ws_client.on('error', self._on_error)
                
                # Connect to WebSocket server
                self.ws_client.connect()
                self.initialized = True
                
                logger.info("WebSocket client initialized and connected")
                
            except Exception as e:
                logger.error(f"Failed to initialize WebSocket client: {e}")
                st.error(f"Failed to connect to real-time updates: {e}")
    
    def on(self, event_type: str, callback: Callable[[Dict[str, Any]], None]):
        """
        Register a callback for a specific event type.
        
        Args:
            event_type: Type of event to listen for ('market_data', 'order_update', 'trade', 'portfolio_update')
            callback: Function to call when the event occurs
        """
        if self.initialized:
            self.ws_client.on(event_type, callback)
    
    def off(self, event_type: str, callback: Callable[[Dict[str, Any]], None]):
        """
        Unregister a callback for a specific event type.
        
        Args:
            event_type: Type of event
            callback: Callback function to remove
        """
        if self.initialized:
            self.ws_client.off(event_type, callback)
    
    def subscribe(self, channels: List[str]):
        """
        Subscribe to one or more channels.
        
        Args:
            channels: List of channel names to subscribe to
        """
        if self.initialized:
            self.ws_client.subscribe_sync(channels)
    
    def unsubscribe(self, channels: List[str]):
        """
        Unsubscribe from one or more channels.
        
        Args:
            channels: List of channel names to unsubscribe from
        """
        if self.initialized:
            self.ws_client.unsubscribe_sync(channels)
    
    def _on_error(self, error_data: Dict[str, Any]):
        """Default error handler"""
        error_msg = error_data.get('error', 'Unknown error')
        logger.error(f"WebSocket error: {error_msg}")
        st.error(f"Real-time update error: {error_msg}")
    
    def close(self):
        """Close the WebSocket connection"""
        if self.initialized:
            self.ws_client.disconnect()
            self.initialized = False

def init_websocket_manager(websocket_url: str, token: str) -> WebSocketManager:
    """
    Initialize and return the global WebSocket manager.
    
    Args:
        websocket_url: Base URL of the WebSocket server
        token: JWT token for authentication
        
    Returns:
        WebSocketManager: The initialized WebSocket manager
    """
    if 'websocket_manager' not in st.session_state:
        st.session_state.websocket_manager = WebSocketManager(websocket_url, token)
    return st.session_state.websocket_manager

def get_websocket_manager() -> Optional[WebSocketManager]:
    """
    Get the global WebSocket manager instance.
    
    Returns:
        Optional[WebSocketManager]: The WebSocket manager, or None if not initialized
    """
    return st.session_state.get('websocket_manager')

def close_websocket_manager():
    """Close the WebSocket connection and clean up."""
    if 'websocket_manager' in st.session_state:
        st.session_state.websocket_manager.close()
        del st.session_state['websocket_manager']
    close_websocket()
