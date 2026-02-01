from fastapi import WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.routing import APIRouter
from typing import List, Optional
import json
import logging

from ..core.database import get_db
from ..core.security import get_current_user_from_token, get_current_active_user
from ..models.user import User
from .manager import manager, WSMessage, WSMarketDataMessage, WSOrderUpdateMessage, WSTradeMessage, WSPortfolioUpdateMessage

router = APIRouter()
logger = logging.getLogger(__name__)

@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str, db = Depends(get_db)):
    """
    WebSocket endpoint for real-time updates.
    Clients must provide a valid JWT token in the URL.
    """
    # Authenticate user from token
    try:
        user = await get_current_user_from_token(token, db)
        if not user:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
            
        # Connect to WebSocket manager
        connection_id = await manager.connect(websocket, user.id)
        
        try:
            while True:
                # Wait for messages from client
                data = await websocket.receive_text()
                
                try:
                    message = json.loads(data)
                    await handle_websocket_message(connection_id, user, message)
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON received from {connection_id}")
                    await manager.send_personal_message({
                        "type": "error",
                        "message": "Invalid JSON format"
                    }, connection_id)
                
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected: {connection_id}")
        except Exception as e:
            logger.error(f"WebSocket error: {str(e)}", exc_info=True)
        finally:
            await manager.disconnect(connection_id)
            
    except HTTPException as e:
        logger.warning(f"WebSocket authentication failed: {str(e)}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
    except Exception as e:
        logger.error(f"Unexpected WebSocket error: {str(e)}", exc_info=True)
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)

async def handle_websocket_message(connection_id: str, user: User, message: dict):
    """
    Handle incoming WebSocket messages from clients.
    """
    message_type = message.get("type")
    
    if message_type == "subscribe":
        # Handle subscription requests
        channels = message.get("channels", [])
        if not isinstance(channels, list):
            channels = [channels]
            
        for channel in channels:
            if channel in manager.channels:
                await manager.subscribe(connection_id, channel)
                await manager.send_personal_message({
                    "type": "subscription_success",
                    "channel": channel,
                    "message": f"Subscribed to {channel}"
                }, connection_id)
            else:
                await manager.send_personal_message({
                    "type": "error",
                    "message": f"Unknown channel: {channel}"
                }, connection_id)
                
    elif message_type == "unsubscribe":
        # Handle unsubscription requests
        channels = message.get("channels", [])
        if not isinstance(channels, list):
            channels = [channels]
            
        for channel in channels:
            if channel in manager.channels:
                await manager.unsubscribe(connection_id, channel)
                await manager.send_personal_message({
                    "type": "unsubscription_success",
                    "channel": channel,
                    "message": f"Unsubscribed from {channel}"
                }, connection_id)
    
    elif message_type == "ping":
        # Handle ping/pong for connection keep-alive
        await manager.send_personal_message({"type": "pong"}, connection_id)
    
    else:
        # Unknown message type
        await manager.send_personal_message({
            "type": "error",
            "message": f"Unknown message type: {message_type}"
        }, connection_id)

# Helper functions to send updates to WebSocket clients
async def broadcast_market_data_update(symbol: str, data: dict):
    """Broadcast market data update to all subscribers"""
    message = WSMarketDataMessage(data={"symbol": symbol, **data})
    await manager.broadcast(message.dict(), "market_data")

async def send_order_update(user_id: int, order_data: dict):
    """Send order update to a specific user"""
    message = WSOrderUpdateMessage(data=order_data)
    await manager.broadcast_to_user(user_id, message.dict(), "orders")

async def broadcast_trade_update(trade_data: dict):
    """Broadcast trade update to all subscribers"""
    message = WSTradeMessage(data=trade_data)
    await manager.broadcast(message.dict(), "trades")

async def send_portfolio_update(user_id: int, portfolio_data: dict):
    """Send portfolio update to a specific user"""
    message = WSPortfolioUpdateMessage(data=portfolio_data)
    await manager.broadcast_to_user(user_id, message.dict(), "portfolio")
