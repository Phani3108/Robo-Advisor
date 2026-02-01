"""
Trading Page

This page provides a real-time trading interface with order entry, open orders,
and trade history. It connects to the WebSocket server for live updates.
"""
import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import json
import logging

from ..components.websocket_manager import get_websocket_manager
from ..services.api_client import get_available_symbols, get_market_data, place_order, get_orders, cancel_order
from ..utils.formatters import format_currency, format_percent, format_timestamp

logger = logging.getLogger(__name__)

# Page config
st.set_page_config(
    page_title="Trading | Robo Advisor",
    page_icon="📈",
    layout="wide"
)

def init_session_state():
    """Initialize session state variables"""
    if 'trading_symbol' not in st.session_state:
        st.session_state.trading_symbol = 'BTC/USD'
    if 'order_type' not in st.session_state:
        st.session_state.order_type = 'market'
    if 'order_side' not in st.session_state:
        st.session_state.order_side = 'buy'
    if 'order_quantity' not in st.session_state:
        st.session_state.order_quantity = 0.0
    if 'order_price' not in st.session_state:
        st.session_state.order_price = 0.0
    if 'order_stop_price' not in st.session_state:
        st.session_state.order_stop_price = 0.0
    if 'open_orders' not in st.session_state:
        st.session_state.open_orders = []
    if 'trade_history' not in st.session_state:
        st.session_state.trade_history = []
    if 'last_price' not in st.session_state:
        st.session_state.last_price = {}

def load_initial_data():
    """Load initial data from the API"""
    try:
        # Load available symbols
        symbols = get_available_symbols()
        if symbols:
            st.session_state.available_symbols = symbols
        
        # Load open orders
        orders = get_orders(status='open')
        if orders:
            st.session_state.open_orders = orders
        
        # Load trade history
        trades = get_orders(status='closed', limit=50)  # Get recent 50 trades
        if trades:
            st.session_state.trade_history = trades
            
    except Exception as e:
        st.error(f"Error loading initial data: {str(e)}")
        logger.error(f"Error loading initial data: {e}", exc_info=True)

def update_market_data(symbol: str, data: Dict[str, Any]):
    """Update market data in session state"""
    if 'market_data' not in st.session_state:
        st.session_state.market_data = {}
    st.session_state.market_data[symbol] = data
    
    # Update last price
    if 'last' in data:
        st.session_state.last_price[symbol] = data['last']

def handle_order_update(order_data: Dict[str, Any]):
    """Handle order update from WebSocket"""
    order_id = order_data.get('id')
    status = order_data.get('status')
    
    # Update open orders
    if status in ['open', 'partially_filled']:
        # Update existing order or add new one
        updated = False
        for i, order in enumerate(st.session_state.open_orders):
            if order.get('id') == order_id:
                st.session_state.open_orders[i] = order_data
                updated = True
                break
        if not updated:
            st.session_state.open_orders.append(order_data)
    else:
        # Remove filled/canceled orders
        st.session_state.open_orders = [
            o for o in st.session_state.open_orders 
            if o.get('id') != order_id
        ]
    
    # Add to trade history if filled
    if status == 'filled':
        st.session_state.trade_history.insert(0, order_data)
        # Keep only the most recent trades
        if len(st.session_state.trade_history) > 100:
            st.session_state.trade_history = st.session_state.trade_history[:100]

def handle_trade_update(trade_data: Dict[str, Any]):
    """Handle trade update from WebSocket"""
    # Add to trade history
    st.session_state.trade_history.insert(0, trade_data)
    # Keep only the most recent trades
    if len(st.session_state.trade_history) > 100:
        st.session_state.trade_history = st.session_state.trade_history[:100]

def render_order_form():
    """Render the order entry form"""
    with st.form("order_form"):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            symbol = st.selectbox(
                "Symbol",
                options=st.session_state.get('available_symbols', []),
                format_func=lambda x: x.upper(),
                key='trading_symbol'
            )
            
            order_type = st.selectbox(
                "Order Type",
                options=['market', 'limit', 'stop', 'stop_limit'],
                key='order_type'
            )
            
        with col2:
            side = st.radio(
                "Side",
                options=['buy', 'sell'],
                horizontal=True,
                key='order_side'
            )
            
            quantity = st.number_input(
                "Quantity",
                min_value=0.00000001,
                step=0.00000001,
                format="%.8f",
                key='order_quantity'
            )
            
        with col3:
            if order_type in ['limit', 'stop_limit']:
                price = st.number_input(
                    "Price",
                    min_value=0.00000001,
                    step=0.00000001,
                    format="%.8f",
                    key='order_price'
                )
            else:
                price = None
                
            if order_type in ['stop', 'stop_limit']:
                stop_price = st.number_input(
                    "Stop Price",
                    min_value=0.00000001,
                    step=0.00000001,
                    format="%.8f",
                    key='order_stop_price'
                )
            else:
                stop_price = None
        
        # Submit button
        submit_button = st.form_submit_button("Place Order")
        
        if submit_button:
            try:
                # Validate order
                if quantity <= 0:
                    st.error("Quantity must be greater than 0")
                    return
                    
                if order_type in ['limit', 'stop_limit'] and price <= 0:
                    st.error("Price must be greater than 0")
                    return
                    
                if order_type in ['stop', 'stop_limit'] and stop_price <= 0:
                    st.error("Stop price must be greater than 0")
                    return
                
                # Prepare order data
                order_data = {
                    'symbol': symbol,
                    'type': order_type,
                    'side': side,
                    'quantity': quantity,
                    'price': price,
                    'stop_price': stop_price
                }
                
                # Place order
                response = place_order(order_data)
                
                if response and 'id' in response:
                    st.success(f"Order placed successfully! Order ID: {response['id']}")
                    # Add to open orders
                    st.session_state.open_orders.append(response)
                else:
                    st.error("Failed to place order. Please try again.")
                    
            except Exception as e:
                st.error(f"Error placing order: {str(e)}")
                logger.error(f"Error placing order: {e}", exc_info=True)

def render_open_orders():
    """Render the open orders table"""
    if not st.session_state.open_orders:
        st.info("No open orders")
        return
    
    # Create DataFrame for display
    orders_df = pd.DataFrame(st.session_state.open_orders)
    
    # Format columns
    if not orders_df.empty:
        orders_df['created_at'] = pd.to_datetime(orders_df['created_at']).dt.strftime('%Y-%m-%d %H:%M:%S')
        orders_df['updated_at'] = pd.to_datetime(orders_df['updated_at']).dt.strftime('%Y-%m-%d %H:%M:%S')
        
        # Format status
        orders_df['status'] = orders_df['status'].str.replace('_', ' ').str.title()
        
        # Format price and value
        for col in ['price', 'stop_price', 'filled_avg_price', 'filled_quantity', 'quantity']:
            if col in orders_df.columns:
                orders_df[col] = orders_df[col].apply(lambda x: f"{x:.8f}".rstrip('0').rstrip('.'))
        
        # Display the table
        st.dataframe(
            orders_df[['id', 'symbol', 'side', 'type', 'status', 'quantity', 
                     'filled_quantity', 'price', 'stop_price', 'created_at']],
            column_config={
                'id': 'Order ID',
                'symbol': 'Symbol',
                'side': 'Side',
                'type': 'Type',
                'status': 'Status',
                'quantity': 'Qty',
                'filled_quantity': 'Filled',
                'price': 'Price',
                'stop_price': 'Stop Price',
                'created_at': 'Created At'
            },
            hide_index=True,
            use_container_width=True
        )
        
        # Add cancel button for each order
        for order in st.session_state.open_orders:
            if st.button(f"Cancel {order['id']}", key=f"cancel_{order['id']}"):
                try:
                    if cancel_order(order['id']):
                        st.success(f"Order {order['id']} cancelled successfully")
                        # Remove from open orders
                        st.session_state.open_orders = [
                            o for o in st.session_state.open_orders 
                            if o['id'] != order['id']
                        ]
                        st.rerun()
                    else:
                        st.error(f"Failed to cancel order {order['id']}")
                except Exception as e:
                    st.error(f"Error cancelling order: {str(e)}")
                    logger.error(f"Error cancelling order: {e}", exc_info=True)

def render_trade_history():
    """Render the trade history table"""
    if not st.session_state.trade_history:
        st.info("No trade history")
        return
    
    # Create DataFrame for display
    trades_df = pd.DataFrame(st.session_state.trade_history)
    
    # Format columns
    if not trades_df.empty:
        # Filter only filled orders
        trades_df = trades_df[trades_df['status'] == 'filled']
        
        if trades_df.empty:
            st.info("No completed trades")
            return
            
        trades_df['created_at'] = pd.to_datetime(trades_df['created_at']).dt.strftime('%Y-%m-%d %H:%M:%S')
        trades_df['updated_at'] = pd.to_datetime(trades_df['updated_at']).dt.strftime('%Y-%m-%d %H:%M:%S')
        
        # Format price and value
        for col in ['price', 'filled_avg_price', 'filled_quantity', 'quantity']:
            if col in trades_df.columns:
                trades_df[col] = trades_df[col].apply(lambda x: f"{x:.8f}".rstrip('0').rstrip('.'))
        
        # Calculate value
        if 'filled_avg_price' in trades_df.columns and 'filled_quantity' in trades_df.columns:
            trades_df['value'] = (trades_df['filled_avg_price'].astype(float) * 
                                trades_df['filled_quantity'].astype(float)).apply(
                lambda x: f"${x:,.2f}" if not pd.isna(x) else "N/A"
            )
        
        # Display the table
        st.dataframe(
            trades_df[['id', 'symbol', 'side', 'type', 'filled_quantity', 
                     'filled_avg_price', 'value', 'created_at']],
            column_config={
                'id': 'Trade ID',
                'symbol': 'Symbol',
                'side': 'Side',
                'type': 'Type',
                'filled_quantity': 'Quantity',
                'filled_avg_price': 'Avg. Price',
                'value': 'Value',
                'created_at': 'Time'
            },
            hide_index=True,
            use_container_width=True
        )

def register_websocket_handlers(ws_manager):
    """Register WebSocket event handlers"""
    if not ws_manager:
        return
    
    # Market data updates
    def on_market_data(data):
        symbol = data.get('symbol')
        if symbol:
            update_market_data(symbol, data)
    
    # Order updates
    def on_order_update(data):
        handle_order_update(data)
        st.rerun()  # Rerun to update the UI
    
    # Trade updates
    def on_trade_update(data):
        handle_trade_update(data)
        st.rerun()  # Rerun to update the UI
    
    # Register handlers
    ws_manager.on('market_data', on_market_data)
    ws_manager.on('order_update', on_order_update)
    ws_manager.on('trade', on_trade_update)
    
    # Subscribe to channels
    ws_manager.subscribe(['market_data', 'orders', 'trades'])

def main():
    """Main function for the trading page"""
    st.title("📈 Trading")
    
    # Check if user is authenticated
    if 'token' not in st.session_state:
        st.warning("Please log in to access the trading interface.")
        return
    
    # Initialize session state
    init_session_state()
    
    # Load initial data
    load_initial_data()
    
    # Initialize WebSocket manager
    ws_manager = None
    try:
        ws_manager = get_websocket_manager()
        if ws_manager:
            register_websocket_handlers(ws_manager)
    except Exception as e:
        st.error(f"Error connecting to real-time updates: {str(e)}")
        logger.error(f"WebSocket error: {e}", exc_info=True)
    
    # Main layout
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Order form
        st.subheader("New Order")
        render_order_form()
        
        # Open orders
        st.subheader("Open Orders")
        render_open_orders()
    
    with col2:
        # Market data
        st.subheader("Market Data")
        
        # Display last price if available
        if st.session_state.trading_symbol in st.session_state.last_price:
            last_price = st.session_state.last_price[st.session_state.trading_symbol]
            st.metric(
                label=f"{st.session_state.trading_symbol.upper()} Price",
                value=f"${last_price:,.2f}",
                delta="+1.2%"  # TODO: Add price change calculation
            )
        else:
            st.info("Select a symbol to view market data")
        
        # Trade history
        st.subheader("Recent Trades")
        render_trade_history()

if __name__ == "__main__":
    main()
