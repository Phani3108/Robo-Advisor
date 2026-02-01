"""
Market Data Page

This page provides real-time market data, price charts, and market overview.
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json
import logging

from ..components.websocket_manager import get_websocket_manager
from ..services.api_client import get_market_data, get_available_symbols, get_historical_data
from ..utils.formatters import format_currency, format_percent, format_number, format_timestamp

logger = logging.getLogger(__name__)

# Page config
st.set_page_config(
    page_title="Market Data | Robo Advisor",
    page_icon="📊",
    layout="wide"
)

def init_session_state():
    """Initialize session state variables"""
    if 'selected_symbol' not in st.session_state:
        st.session_state.selected_symbol = 'BTC/USD'
    if 'timeframe' not in st.session_state:
        st.session_state.timeframe = '1h'
    if 'market_data' not in st.session_state:
        st.session_state.market_data = {}
    if 'watchlist' not in st.session_state:
        st.session_state.watchlist = ['BTC/USD', 'ETH/USD', 'AAPL', 'MSFT', 'GOOGL']
    if 'historical_data' not in st.session_state:
        st.session_state.historical_data = {}

def load_initial_data():
    """Load initial data from the API"""
    try:
        # Load available symbols if not already loaded
        if 'available_symbols' not in st.session_state:
            symbols = get_available_symbols()
            if symbols:
                st.session_state.available_symbols = symbols
        
        # Load initial market data for watchlist
        for symbol in st.session_state.watchlist:
            if symbol not in st.session_state.market_data:
                data = get_market_data(symbol)
                if data:
                    st.session_state.market_data[symbol] = data
        
        # Load historical data for selected symbol
        self.load_historical_data()
            
    except Exception as e:
        st.error(f"Error loading initial data: {str(e)}")
        logger.error(f"Error loading initial data: {e}", exc_info=True)

def load_historical_data():
    """Load historical price data for the selected symbol and timeframe"""
    try:
        symbol = st.session_state.selected_symbol
        timeframe = st.session_state.timeframe
        
        # Calculate start date based on timeframe
        end_date = datetime.utcnow()
        if timeframe == '1m':
            start_date = end_date - timedelta(days=1)
        elif timeframe == '5m':
            start_date = end_date - timedelta(days=7)
        elif timeframe == '15m':
            start_date = end_date - timedelta(days=14)
        elif timeframe == '1h':
            start_date = end_date - timedelta(days=30)
        elif timeframe == '4h':
            start_date = end_date - timedelta(days=90)
        elif timeframe == '1d':
            start_date = end_date - timedelta(days=365)
        else:
            start_date = end_date - timedelta(days=30)
        
        # Get historical data
        data = get_historical_data(
            symbol=symbol,
            interval=timeframe,
            start_time=int(start_date.timestamp() * 1000),
            end_time=int(end_date.timestamp() * 1000)
        )
        
        if data:
            # Store in session state
            key = f"{symbol}_{timeframe}"
            st.session_state.historical_data[key] = data
            
    except Exception as e:
        st.error(f"Error loading historical data: {str(e)}")
        logger.error(f"Error loading historical data: {e}", exc_info=True)

def update_market_data(symbol: str, data: Dict[str, Any]):
    """Update market data in session state"""
    if 'market_data' not in st.session_state:
        st.session_state.market_data = {}
    st.session_state.market_data[symbol] = data
    
    # Rerun to update the UI
    st.rerun()

def render_price_chart():
    """Render the interactive price chart"""
    symbol = st.session_state.selected_symbol
    timeframe = st.session_state.timeframe
    key = f"{symbol}_{timeframe}"
    
    # Get historical data
    df = st.session_state.historical_data.get(key)
    
    if df is None or df.empty:
        st.warning("No historical data available")
        return
    
    # Create candlestick chart
    fig = go.Figure(data=[
        go.Candlestick(
            x=df['timestamp'],
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name='Price'
        )
    ])
    
    # Update layout
    fig.update_layout(
        title=f"{symbol.upper()} Price Chart",
        xaxis_title="Date",
        yaxis_title="Price",
        xaxis_rangeslider_visible=False,
        height=500,
        margin=dict(l=20, r=20, t=40, b=20),
        showlegend=False
    )
    
    # Add volume as a subplot
    fig.add_trace(
        go.Bar(
            x=df['timestamp'],
            y=df['volume'],
            name='Volume',
            marker_color='rgba(128, 128, 128, 0.5)'
        ),
        row=2, col=1
    )
    
    # Update layout for subplots
    fig.update_layout(
        grid={"rows": 2, "columns": 1, "pattern": "independent"},
        height=700
    )
    
    # Show chart
    st.plotly_chart(fig, use_container_width=True)

def render_market_overview():
    """Render the market overview section"""
    st.subheader("Market Overview")
    
    # Get market data for watchlist
    watchlist_data = []
    for symbol in st.session_state.watchlist:
        data = st.session_state.market_data.get(symbol, {})
        if data:
            watchlist_data.append({
                'symbol': symbol,
                'price': data.get('last', 0),
                'change': data.get('change', 0),
                'change_percent': data.get('change_percent', 0),
                'volume': data.get('volume', 0)
            })
    
    if not watchlist_data:
        st.info("No market data available")
        return
    
    # Create DataFrame for display
    df = pd.DataFrame(watchlist_data)
    
    # Format columns
    df['price'] = df['price'].apply(lambda x: f"${x:,.2f}" if x is not None else "N/A")
    df['change'] = df['change'].apply(lambda x: f"{x:+,.2f}" if x is not None else "N/A")
    df['change_percent'] = df['change_percent'].apply(
        lambda x: f"{x:+.2f}%" if x is not None else "N/A"
    )
    df['volume'] = df['volume'].apply(
        lambda x: f"${x:,.0f}" if x is not None and pd.notna(x) else "N/A"
    )
    
    # Display the table
    st.dataframe(
        df,
        column_config={
            'symbol': 'Symbol',
            'price': 'Price',
            'change': 'Change',
            'change_percent': 'Change %',
            'volume': 'Volume (24h)'
        },
        hide_index=True,
        use_container_width=True,
        height=min(400, 50 + len(df) * 35)
    )

def render_watchlist_controls():
    """Render watchlist management controls"""
    st.sidebar.subheader("Watchlist")
    
    # Add symbol to watchlist
    with st.sidebar.form("add_to_watchlist"):
        symbol = st.selectbox(
            "Add Symbol",
            options=[s for s in st.session_state.available_symbols 
                    if s not in st.session_state.watchlist],
            format_func=lambda x: x.upper(),
            key='add_symbol_select'
        )
        
        if st.form_submit_button("Add to Watchlist"):
            if symbol and symbol not in st.session_state.watchlist:
                st.session_state.watchlist.append(symbol)
                st.rerun()
    
    # Remove symbol from watchlist
    if st.session_state.watchlist:
        with st.sidebar.form("remove_from_watchlist"):
            symbol_to_remove = st.selectbox(
                "Remove Symbol",
                options=st.session_state.watchlist,
                format_func=lambda x: x.upper(),
                key='remove_symbol_select'
            )
            
            if st.form_submit_button("Remove from Watchlist"):
                if symbol_to_remove in st.session_state.watchlist:
                    st.session_state.watchlist.remove(symbol_to_remove)
                    st.rerun()

def register_websocket_handlers(ws_manager):
    """Register WebSocket event handlers"""
    if not ws_manager:
        return
    
    # Market data updates
    def on_market_data(data):
        symbol = data.get('symbol')
        if symbol and symbol in st.session_state.watchlist:
            update_market_data(symbol, data)
    
    # Register handlers
    ws_manager.on('market_data', on_market_data)
    
    # Subscribe to market data for watchlist symbols
    ws_manager.subscribe(['market_data'])

def main():
    """Main function for the market data page"""
    st.title("📊 Market Data")
    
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
    
    # Sidebar controls
    with st.sidebar:
        # Symbol selector
        st.session_state.selected_symbol = st.selectbox(
            "Symbol",
            options=st.session_state.watchlist,
            format_func=lambda x: x.upper(),
            key='symbol_select'
        )
        
        # Timeframe selector
        timeframe_options = {
            '1m': '1 Minute',
            '5m': '5 Minutes',
            '15m': '15 Minutes',
            '1h': '1 Hour',
            '4h': '4 Hours',
            '1d': '1 Day'
        }
        
        st.session_state.timeframe = st.selectbox(
            "Timeframe",
            options=list(timeframe_options.keys()),
            format_func=lambda x: timeframe_options[x],
            key='timeframe_select'
        )
        
        # Watchlist controls
        render_watchlist_controls()
    
    # Main content
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Price chart
        render_price_chart()
    
    with col2:
        # Market data for selected symbol
        symbol = st.session_state.selected_symbol
        data = st.session_state.market_data.get(symbol, {})
        
        if data:
            st.metric(
                label=f"{symbol.upper()} Price",
                value=f"${data.get('last', 0):,.2f}",
                delta=f"{data.get('change', 0):+.2f} ({data.get('change_percent', 0):+.2f}%)" 
                      if data.get('change') is not None else None
            )
            
            st.metric("24h High", f"${data.get('high', 0):,.2f}")
            st.metric("24h Low", f"${data.get('low', 0):,.2f}")
            st.metric("24h Volume", f"${data.get('volume', 0):,.0f}")
        
        # Market overview
        st.markdown("---")
        render_market_overview()

if __name__ == "__main__":
    main()
