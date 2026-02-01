import streamlit as st
import requests
import os
from dotenv import load_dotenv
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta

# Load environment variables
load_dotenv()

# API Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

# Set page config
st.set_page_config(
    page_title="Robo Advisor",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main {
        padding: 2rem 2rem 2rem 2rem;
    }
    .stButton>button {
        width: 100%;
    }
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 0.5rem;
        padding: 1rem;
        box-shadow: 0 0.15rem 0.5rem rgba(0, 0, 0, 0.1);
    }
    </style>
""", unsafe_allow_html=True)

# Session state for authentication
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'token' not in st.session_state:
    st.session_state.token = None
if 'user' not in st.session_state:
    st.session_state.user = None

# Authentication functions
def login(username: str, password: str) -> bool:
    """Authenticate user with the backend API"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/token",
            data={
                "username": username,
                "password": password,
                "grant_type": "password"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        response.raise_for_status()
        
        token_data = response.json()
        st.session_state.token = token_data["access_token"]
        
        # Get user profile
        user_response = requests.get(
            f"{API_BASE_URL}/api/me/",
            headers={"Authorization": f"Bearer {st.session_state.token}"}
        )
        user_response.raise_for_status()
        
        st.session_state.user = user_response.json()
        st.session_state.authenticated = True
        return True
        
    except requests.exceptions.RequestException as e:
        st.error(f"Login failed: {str(e)}")
        return False

def logout():
    """Log out the current user"""
    st.session_state.authenticated = False
    st.session_state.token = None
    st.session_state.user = None
    st.rerun()

# API Client with authentication
def get_authenticated_client():
    """Return a requests session with auth headers"""
    session = requests.Session()
    if st.session_state.token:
        session.headers.update({"Authorization": f"Bearer {st.session_state.token}"})
    return session

# Pages
def login_page():
    """Login page"""
    st.title("Welcome to Robo Advisor")
    st.write("Please log in to continue")
    
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")
        
        if submit:
            if login(username, password):
                st.rerun()

def dashboard_page():
    """Main dashboard page"""
    # Sidebar
    with st.sidebar:
        st.title(f"👤 {st.session_state.user.get('username', 'User')}")
        st.button("Logout", on_click=logout)
        
        st.markdown("---")
        st.markdown("### Navigation")
        page = st.radio(
            "Go to",
            ["Dashboard", "Portfolio", "Market", "Trading", "Settings"],
            label_visibility="collapsed"
        )
    
    # Main content
    st.title("📊 Dashboard")
    
    # Metrics row
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Portfolio Value", "$125,432.10", "+2.34%")
    with col2:
        st.metric("Today's Change", "+$1,234.56", "+1.02%")
    with col3:
        st.metric("YTD Return", "+12.5%", "+2.1% vs. S&P 500")
    
    # Portfolio performance chart
    st.markdown("### Portfolio Performance")
    
    # Sample data - replace with actual API call
    dates = pd.date_range(end=datetime.today(), periods=30, freq='D')
    portfolio_values = [100000 + i*1000 + (i**2)*50 for i in range(30)]
    benchmark_values = [100000 + i*800 + (i**2)*30 for i in range(30)]
    
    chart_data = pd.DataFrame({
        'Date': dates,
        'Your Portfolio': portfolio_values,
        'S&P 500': benchmark_values
    })
    
    fig = px.line(
        chart_data,
        x='Date',
        y=['Your Portfolio', 'S&P 500'],
        title='Portfolio vs. Benchmark',
        labels={'value': 'Value ($)', 'variable': 'Legend'},
        template='plotly_white'
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Holdings table
    st.markdown("### Your Holdings")
    
    holdings_data = {
        'Symbol': ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA'],
        'Name': ['Apple Inc.', 'Microsoft', 'Alphabet', 'Amazon', 'Tesla'],
        'Shares': [10, 5, 15, 8, 20],
        'Avg Cost': [150.25, 300.50, 120.75, 180.00, 250.00],
        'Current Price': [175.30, 325.75, 135.20, 195.50, 265.25],
        'Market Value': [1753.00, 1628.75, 2028.00, 1564.00, 5305.00],
        'P/L ($)': [250.50, 126.25, 216.75, 124.00, 305.00],
        'P/L (%):': [16.67, 8.40, 11.96, 8.61, 6.10]
    }
    
    st.dataframe(
        pd.DataFrame(holdings_data).style.format({
            'Current Price': '${:,.2f}',
            'Market Value': '${:,.2f}',
            'P/L ($)': '${:,.2f}',
            'P/L (%):': '{:.2f}%'
        }),
        use_container_width=True,
        hide_index=True
    )

def portfolio_page():
    """Portfolio management page"""
    st.title("📊 Portfolio Management")
    st.write("Portfolio management features will be implemented here.")

def market_page():
    """Market data page"""
    st.title("📈 Market Data")
    
    # Market overview
    st.markdown("### Market Overview")
    
    # Market indices
    st.markdown("#### Major Indices")
    indices = [
        {"name": "S&P 500", "symbol": "^GSPC", "price": 5123.45, "change": 23.67, "change_pct": 0.46},
        {"name": "Dow 30", "symbol": "^DJI", "price": 38459.23, "change": 145.32, "change_pct": 0.38},
        {"name": "NASDAQ", "symbol": "^IXIC", "price": 16345.67, "change": 89.45, "change_pct": 0.55},
        {"name": "Russell 2000", "symbol": "^RUT", "price": 2034.56, "change": 12.34, "change_pct": 0.61}
    ]
    
    for index in indices:
        with st.container():
            col1, col2, col3 = st.columns([2, 2, 1])
            with col1:
                st.markdown(f"**{index['name']}** ({index['symbol']})")
            with col2:
                st.markdown(f"${index['price']:,.2f}")
            with col3:
                change_color = "green" if index['change'] >= 0 else "red"
                st.markdown(f"<span style='color:{change_color}'>"
                            f"{'+' if index['change'] >= 0 else ''}{index['change']:,.2f} "
                            f"({'+' if index['change_pct'] >= 0 else ''}{index['change_pct']}%)"
                            f"</span>",
                            unsafe_allow_html=True)
            st.markdown("---")
    
    # Stock search
    st.markdown("### Stock Search")
    search_query = st.text_input("Search for stocks, ETFs, or cryptocurrencies")
    
    if search_query:
        # In a real app, this would call the backend API
        st.info(f"Searching for: {search_query}")
        
        # Mock search results
        mock_results = [
            {"symbol": "AAPL", "name": "Apple Inc.", "price": 185.64, "change": 5.32, "change_pct": 2.95},
            {"symbol": "MSFT", "name": "Microsoft Corporation", "price": 423.56, "change": 3.45, "change_pct": 0.82},
            {"symbol": "GOOGL", "name": "Alphabet Inc.", "price": 168.76, "change": -2.54, "change_pct": -1.48}
        ]
        
        for result in mock_results:
            with st.container():
                col1, col2, col3 = st.columns([1, 2, 1])
                with col1:
                    st.markdown(f"**{result['symbol']}**")
                with col2:
                    st.markdown(f"{result['name']}")
                with col3:
                    change_color = "green" if result['change'] >= 0 else "red"
                    st.markdown(f"<span style='color:{change_color}'>"
                                f"${result['price']:,.2f} ({'+' if result['change'] >= 0 else ''}{result['change']:,.2f})"
                                f"</span>",
                                unsafe_allow_html=True)
                st.markdown("---")

def trading_page():
    """Trading interface page"""
    st.title("💹 Trading")
    
    # Order form
    with st.form("order_form"):
        st.markdown("### Place an Order")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            symbol = st.text_input("Symbol", "AAPL")
        with col2:
            order_type = st.selectbox("Order Type", ["Market", "Limit", "Stop", "Stop Limit"])
        with col3:
            side = st.radio("Side", ["Buy", "Sell"])
        
        col4, col5 = st.columns(2)
        
        with col4:
            quantity = st.number_input("Quantity", min_value=1, value=1, step=1)
        with col5:
            if order_type in ["Limit", "Stop Limit"]:
                price = st.number_input("Price", min_value=0.01, value=100.00, step=0.01)
            else:
                price = None
        
        submitted = st.form_submit_button("Preview Order")
        
        if submitted:
            st.success(f"Order preview: {side} {quantity} {symbol} @ {f'${price}' if price else 'Market'}")
            st.warning("Note: This is a demo. No actual orders will be placed.")
    
    # Order history
    st.markdown("### Order History")
    st.write("Your recent orders will appear here.")

def settings_page():
    """User settings page"""
    st.title("⚙️ Settings")
    
    with st.form("settings_form"):
        st.markdown("### Account Settings")
        
        # Display current user info
        if st.session_state.user:
            st.markdown(f"**Username:** {st.session_state.user.get('username', 'N/A')}")
            st.markdown(f"**Email:** {st.session_state.user.get('email', 'N/A')}")
        
        # Notification preferences
        st.markdown("### Notification Preferences")
        email_notifications = st.checkbox("Email Notifications", value=True)
        price_alerts = st.checkbox("Price Alerts", value=True)
        
        # Risk tolerance
        st.markdown("### Risk Tolerance")
        risk_level = st.select_slider(
            "Select your risk tolerance level",
            options=["Very Conservative", "Conservative", "Moderate", "Aggressive", "Very Aggressive"],
            value="Moderate"
        )
        
        # Save button
        if st.form_submit_button("Save Settings"):
            st.success("Settings saved successfully!")

# Main app routing
if not st.session_state.authenticated:
    login_page()
else:
    # Sidebar navigation
    with st.sidebar:
        st.title(f"👤 {st.session_state.user.get('username', 'User')}")
        st.button("Logout", on_click=logout)
        
        st.markdown("---")
        st.markdown("### Navigation")
        page = st.radio(
            "Go to",
            ["Dashboard", "Portfolio", "Market", "Trading", "Settings"],
            label_visibility="collapsed"
        )
    
    # Page routing
    if page == "Dashboard":
        dashboard_page()
    elif page == "Portfolio":
        portfolio_page()
    elif page == "Market":
        market_page()
    elif page == "Trading":
        trading_page()
    elif page == "Settings":
        settings_page()
