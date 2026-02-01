"""
Configuration settings for the Robo Advisor Streamlit frontend.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)

# API Configuration
API_BASE_URL = os.getenv('API_BASE_URL', 'http://localhost:8000')
WS_BASE_URL = os.getenv('WS_BASE_URL', 'ws://localhost:8000')

# Authentication
AUTH_ENABLED = os.getenv('AUTH_ENABLED', 'true').lower() == 'true'
TOKEN_KEY = 'auth_token'
USER_KEY = 'user_data'

# Session State Keys
SESSION_KEYS = {
    'AUTH_TOKEN': 'auth_token',
    'USER_DATA': 'user_data',
    'SELECTED_SYMBOL': 'selected_symbol',
    'WATCHLIST': 'watchlist',
    'THEME': 'theme',
}

# UI Settings
DEFAULT_THEME = 'dark'  # or 'light'
PAGE_TITLE = "Robo Advisor"
PAGE_ICON = "🤖"
LAYOUT = "wide"  # or "centered"
INITIAL_SIDEBAR_STATE = "expanded"  # or "collapsed"

# Market Data
DEFAULT_SYMBOL = 'BTC/USD'
DEFAULT_INTERVAL = '1h'
DEFAULT_LIMIT = 100

# Trading
DEFAULT_ORDER_TYPE = 'market'
DEFAULT_ORDER_SIDE = 'buy'
DEFAULT_QUANTITY = 1.0
DEFAULT_TIME_IN_FORCE = 'GTC'  # Good Till Cancelled

# WebSocket
WS_RECONNECT_DELAY = 5  # seconds
WS_MAX_RETRIES = 5
WS_HEARTBEAT_INTERVAL = 30  # seconds

# Paths
ROOT_DIR = Path(__file__).parent
ASSETS_DIR = ROOT_DIR / 'assets'
CACHE_DIR = ROOT_DIR / '.cache'

# Create necessary directories
for directory in [ASSETS_DIR, CACHE_DIR]:
    directory.mkdir(exist_ok=True, parents=True)

def get_asset_path(filename: str) -> Path:
    """Get the full path to an asset file."""
    return ASSETS_DIR / filename

def get_cache_path(filename: str) -> Path:
    """Get the full path to a cache file."""
    return CACHE_DIR / filename

# Logging Configuration
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
            'level': 'INFO',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': get_cache_path('app.log'),
            'formatter': 'standard',
            'level': 'DEBUG',
        },
    },
    'loggers': {
        '': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': True
        },
        'websockets': {
            'level': 'WARNING',
            'propagate': False
        },
    }
}

# Feature Flags
FEATURE_FLAGS = {
    'REALTIME_UPDATES': True,
    'ADVANCED_CHARTING': True,
    'PAPER_TRADING': True,
    'SOCIAL_FEATURES': False,
    'DARK_MODE_TOGGLE': True,
}

# API Endpoints
ENDPOINTS = {
    'AUTH': {
        'LOGIN': '/api/auth/token',
        'PROFILE': '/api/users/me',
    },
    'MARKET': {
        'QUOTE': '/api/market/quote/{symbol}',
        'HISTORICAL': '/api/market/historical/{symbol}',
        'SEARCH': '/api/market/search',
    },
    'TRADING': {
        'ORDERS': '/api/trading/orders',
        'ORDER_DETAIL': '/api/trading/orders/{order_id}',
        'POSITIONS': '/api/trading/positions',
        'TRADES': '/api/trading/trades',
    },
    'PORTFOLIO': {
        'SUMMARY': '/api/portfolio/summary',
        'HOLDINGS': '/api/portfolio/holdings',
        'TRANSACTIONS': '/api/portfolio/transactions',
    },
    'WS': {
        'BASE': '/ws',
    },
}

def get_endpoint(key_path: str, **kwargs) -> str:
    """
    Get an API endpoint URL by key path with optional formatting.
    
    Args:
        key_path: Dot-separated path to the endpoint (e.g., 'AUTH.LOGIN')
        **kwargs: Format string arguments
        
    Returns:
        Formatted endpoint URL
    """
    keys = key_path.split('.')
    value = ENDPOINTS
    for key in keys:
        value = value[key]
    return value.format(**kwargs) if isinstance(value, str) else value
