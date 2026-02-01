"""
WebSocket module for real-time updates in the Robo Advisor application.

This module provides WebSocket endpoints and utilities for broadcasting
real-time updates to connected clients, including market data, order updates,
and portfolio changes.
"""

from .manager import manager, WSMessage, WSMarketDataMessage, WSOrderUpdateMessage, WSTradeMessage, WSPortfolioUpdateMessage
from .endpoints import router as websocket_router

__all__ = [
    'manager',
    'WSMessage',
    'WSMarketDataMessage',
    'WSOrderUpdateMessage',
    'WSTradeMessage',
    'WSPortfolioUpdateMessage',
    'websocket_router',
]
