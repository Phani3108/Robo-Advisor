"""
Data formatting utilities for the Robo Advisor frontend.
"""
from datetime import datetime
from typing import Union, Optional

# Format currency with symbol and decimal places
def format_currency(amount: Union[float, None], symbol: str = "$", decimals: int = 2) -> str:
    if amount is None:
        return f"{symbol}--"
    return f"{symbol}{amount:,.{decimals}f}"

# Format percentage with sign and decimal places
def format_percent(value: Union[float, None], decimals: int = 2, show_plus: bool = True) -> str:
    if value is None:
        return "--%"
    sign = "+" if value > 0 and show_plus else ""
    return f"{sign}{value:,.{decimals}f}%"

# Format timestamp to readable date/time
def format_timestamp(ts: Union[int, float, str, None], fmt: str = "%Y-%m-%d %H:%M") -> str:
    if ts is None:
        return "--"
    try:
        if isinstance(ts, (int, float)):
            if ts > 1e12:  # Handle milliseconds
                ts = ts / 1000
            dt = datetime.fromtimestamp(ts)
        elif isinstance(ts, str):
            dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
        return dt.strftime(fmt)
    except (ValueError, TypeError):
        return "--"

# Format order status with emoji
def format_status(status: str) -> str:
    status_map = {
        'open': '🟡 Open',
        'filled': '🟢 Filled',
        'canceled': '🔴 Canceled',
        'rejected': '❌ Rejected',
        'partially_filled': '🟠 Partial'
    }
    return status_map.get(status.lower(), status.title())

# Format order side with color
def format_side(side: str) -> str:
    side = side.lower()
    if side == 'buy':
        return '🟢 Buy'
    elif side == 'sell':
        return '🔴 Sell'
    return side.title()

# Format large numbers with K, M, B suffixes
def format_compact(num: Union[int, float, None], decimals: int = 1) -> str:
    if num is None:
        return "--"
    num = float(num)
    for unit in ['', 'K', 'M', 'B']:
        if abs(num) < 1000.0:
            return f"{num:,.{decimals}f}{unit}"
        num /= 1000.0
    return f"{num:,.{decimals}f}T"
