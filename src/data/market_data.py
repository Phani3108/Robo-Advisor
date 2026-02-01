"""
Market data management for the Robo-Advisor.

This module provides functionality to fetch, process, and manage market data
from various sources including stock exchanges and cryptocurrency markets.
"""

import os
import time
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any, Tuple
from pathlib import Path
import yfinance as yf
import ccxt
from loguru import logger

from utils.config import load_config

class MarketDataManager:
    """
    Manages market data collection, processing, and storage.
    
    This class provides methods to fetch historical and real-time market data
    from various sources, including stock exchanges and cryptocurrency markets.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the MarketDataManager.
        
        Args:
            config: Configuration dictionary. If None, loads default config.
        """
        self.config = config or load_config()
        self.data_dir = Path(self.config['data']['market_data_dir'])
        self.cache_dir = Path(self.config['data']['cache_dir'])
        
        # Create data directories if they don't exist
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize data sources
        self._init_data_sources()
        
        # Cache for storing frequently accessed data
        self._cache = {}
        self._last_fetch_time = {}
        
        logger.info("MarketDataManager initialized")
    
    def _init_data_sources(self) -> None:
        """Initialize data sources based on configuration."""
        self.data_sources = {
            'yfinance': {
                'name': 'Yahoo Finance',
                'handler': self._fetch_yfinance,
                'rate_limit': 2000,  # requests per hour
                'last_request': 0
            },
            'alpha_vantage': {
                'name': 'Alpha Vantage',
                'handler': self._fetch_alpha_vantage,
                'rate_limit': 5,  # requests per minute (free tier)
                'last_request': 0,
                'api_key': os.getenv('ALPHA_VANTAGE_API_KEY')
            },
            'ccxt': {
                'name': 'CCXT',
                'handler': self._fetch_ccxt,
                'rate_limit': 10,  # requests per second (varies by exchange)
                'last_request': 0,
                'exchanges': {}
            }
        }
    
    def get_historical_data(
        self,
        symbol: str,
        start_date: Union[str, datetime],
        end_date: Union[str, datetime],
        interval: str = '1d',
        source: str = 'auto',
        **kwargs
    ) -> pd.DataFrame:
        """
        Fetch historical market data for a given symbol and date range.
        
        Args:
            symbol: The trading pair/symbol (e.g., 'AAPL', 'BTC-USD', 'RELIANCE.NS')
            start_date: Start date in 'YYYY-MM-DD' or datetime object
            end_date: End date in 'YYYY-MM-DD' or datetime object
            interval: Data interval ('1m', '5m', '15m', '1h', '1d', '1wk', '1mo')
            source: Data source ('auto', 'yfinance', 'alpha_vantage', 'ccxt')
            **kwargs: Additional parameters for the data source
            
        Returns:
            DataFrame containing OHLCV data
        """
        # Convert string dates to datetime objects
        if isinstance(start_date, str):
            start_date = pd.to_datetime(start_date)
        if isinstance(end_date, str):
            end_date = pd.to_datetime(end_date)
        
        # Generate cache key
        cache_key = f"{symbol}_{start_date.date()}_{end_date.date()}_{interval}"
        
        # Check cache first
        if cache_key in self._cache:
            logger.debug(f"Returning cached data for {cache_key}")
            return self._cache[cache_key].copy()
            
        # Check disk cache
        cache_file = self.cache_dir / f"{cache_key}.parquet"
        if cache_file.exists():
            try:
                df = pd.read_parquet(cache_file)
                self._cache[cache_key] = df
                logger.debug(f"Loaded data from cache: {cache_file}")
                return df.copy()
            except Exception as e:
                logger.warning(f"Error loading cache file {cache_file}: {e}")
        
        # Determine the best data source if auto
        if source == 'auto':
            source = self._select_data_source(symbol, interval)
        
        # Fetch data from the selected source
        logger.info(f"Fetching {symbol} data from {start_date} to {end_date} ({interval}) using {source}")
        
        try:
            df = self.data_sources[source]['handler'](
                symbol=symbol,
                start_date=start_date,
                end_date=end_date,
                interval=interval,
                **kwargs
            )
            
            if df is None or df.empty:
                raise ValueError(f"No data returned from {source} for {symbol}")
                
            # Cache the data
            self._cache[cache_key] = df
            
            # Save to disk cache
            try:
                df.to_parquet(cache_file)
                logger.debug(f"Cached data to {cache_file}")
            except Exception as e:
                logger.warning(f"Error saving cache file {cache_file}: {e}")
            
            return df.copy()
            
        except Exception as e:
            logger.error(f"Error fetching data for {symbol} from {source}: {e}")
            raise
    
    def _select_data_source(self, symbol: str, interval: str) -> str:
        """
        Select the most appropriate data source based on the symbol and interval.
        
        Args:
            symbol: The trading pair/symbol
            interval: Data interval
            
        Returns:
            str: Selected data source key
        """
        # Check if it's a cryptocurrency pair (e.g., 'BTC-USD', 'ETH/USDT')
        if any(sep in symbol.upper() for sep in ['-', '/', ':']):
            return 'ccxt'
            
        # Check if it's an Indian stock (ends with .NS or .BO)
        if symbol.upper().endswith(('.NS', '.BO')):
            return 'yfinance'  # or 'alpha_vantage' if preferred
            
        # Default to yfinance for other cases
        return 'yfinance'
    
    def _fetch_yfinance(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = '1d',
        **kwargs
    ) -> pd.DataFrame:
        """Fetch data from Yahoo Finance."""
        source = 'yfinance'
        self._check_rate_limit(source)
        
        try:
            # Download data using yfinance
            ticker = yf.Ticker(symbol)
            df = ticker.history(
                start=start_date,
                end=end_date + timedelta(days=1),  # Include end date
                interval=interval,
                **kwargs
            )
            
            # Process the data
            if not df.empty:
                # Rename columns to standard format
                df = df.rename(columns={
                    'Open': 'open',
                    'High': 'high',
                    'Low': 'low',
                    'Close': 'close',
                    'Volume': 'volume',
                    'Dividends': 'dividends',
                    'Stock Splits': 'splits'
                })
                
                # Add symbol and data source
                df['symbol'] = symbol
                df['data_source'] = source
                
                # Ensure index is timezone-naive
                df.index = df.index.tz_localize(None)
                
                # Sort by index
                df = df.sort_index()
                
            return df
            
        except Exception as e:
            logger.error(f"Error fetching data from Yahoo Finance: {e}")
            raise
    
    def _fetch_alpha_vantage(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = '1d',
        **kwargs
    ) -> pd.DataFrame:
        """Fetch data from Alpha Vantage."""
        source = 'alpha_vantage'
        self._check_rate_limit(source)
        
        try:
            # Implementation for Alpha Vantage API
            # Note: This is a placeholder. You'll need to implement the actual API calls
            logger.warning("Alpha Vantage data source not fully implemented yet")
            return pd.DataFrame()
            
        except Exception as e:
            logger.error(f"Error fetching data from Alpha Vantage: {e}")
            raise
    
    def _fetch_ccxt(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = '1d',
        exchange_id: str = 'binance',
        **kwargs
    ) -> pd.DataFrame:
        """
        Fetch data using CCXT library for cryptocurrency markets.
        
        Args:
            exchange_id: Exchange ID (e.g., 'binance', 'wazirx')
        """
        source = 'ccxt'
        self._check_rate_limit(source)
        
        try:
            # Initialize exchange if not already done
            if exchange_id not in self.data_sources[source]['exchanges']:
                self.data_sources[source]['exchanges'][exchange_id] = getattr(ccxt, exchange_id)({
                    'enableRateLimit': True,
                    'options': {
                        'defaultType': 'spot',  # or 'future' for futures trading
                    }
                })
            
            exchange = self.data_sources[source]['exchanges'][exchange_id]
            
            # Convert interval to exchange-specific format
            timeframe = self._convert_interval(interval, exchange_id)
            
            # Convert dates to timestamps in milliseconds
            since = int(start_date.timestamp() * 1000)
            end_timestamp = int(end_date.timestamp() * 1000)
            
            all_ohlcv = []
            
            # Fetch data in chunks to respect rate limits
            while since < end_timestamp:
                try:
                    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=since, limit=1000)
                    
                    if not ohlcv:
                        break
                        
                    all_ohlcv.extend(ohlcv)
                    
                    # Update since to the next period after the last fetched data point
                    since = ohlcv[-1][0] + 1
                    
                    # Respect rate limits
                    time.sleep(exchange.rateLimit / 1000)
                    
                    # Stop if we've reached the end date
                    if ohlcv[-1][0] >= end_timestamp:
                        break
                        
                except Exception as e:
                    logger.error(f"Error fetching CCXT data: {e}")
                    break
            
            if not all_ohlcv:
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(
                all_ohlcv,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )
            
            # Convert timestamp to datetime
            df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('datetime', inplace=True)
            
            # Filter by date range
            df = df[(df.index >= start_date) & (df.index <= end_date)]
            
            # Add symbol and data source
            df['symbol'] = symbol
            df['data_source'] = f"{source}:{exchange_id}"
            
            return df
            
        except Exception as e:
            logger.error(f"Error fetching data from {exchange_id} via CCXT: {e}")
            raise
    
    def _convert_interval(self, interval: str, exchange_id: str) -> str:
        """
        Convert standard interval to exchange-specific format.
        
        Args:
            interval: Standard interval (e.g., '1m', '5m', '15m', '1h', '4h', '1d', '1w')
            exchange_id: Exchange ID (e.g., 'binance', 'wazirx')
            
        Returns:
            str: Exchange-specific interval format
        """
        # Default mapping (works for most exchanges)
        interval_map = {
            '1m': '1m',
            '5m': '5m',
            '15m': '15m',
            '30m': '30m',
            '1h': '1h',
            '4h': '4h',
            '1d': '1d',
            '1w': '1w',
            '1M': '1M'
        }
        
        # Exchange-specific mappings can be added here
        if exchange_id == 'binance':
            # Binance uses the same format as our standard
            pass
        elif exchange_id == 'wazirx':
            # WazirX specific mappings if needed
            pass
        
        return interval_map.get(interval, '1d')  # Default to 1d if not found
    
    def _check_rate_limit(self, source: str) -> None:
        """
        Check and enforce rate limits for the given data source.
        
        Args:
            source: Data source key ('yfinance', 'alpha_vantage', 'ccxt')
            
        Raises:
            Exception: If rate limit is exceeded
        """
        if source not in self.data_sources:
            raise ValueError(f"Unknown data source: {source}")
            
        now = time.time()
        source_info = self.data_sources[source]
        
        # Check if we need to wait to respect rate limits
        time_since_last = now - source_info['last_request']
        min_interval = 3600 / source_info['rate_limit']  # Convert to requests per second
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            logger.debug(f"Rate limit: Sleeping for {sleep_time:.2f} seconds")
            time.sleep(sleep_time)
        
        # Update last request time
        self.data_sources[source]['last_request'] = time.time()
    
    def get_fundamentals(self, symbol: str) -> Dict[str, Any]:
        """
        Fetch fundamental data for a given symbol.
        
        Args:
            symbol: The trading pair/symbol
            
        Returns:
            dict: Fundamental data including financials, key metrics, etc.
        """
        try:
            # For stocks, use yfinance
            if not any(sep in symbol.upper() for sep in ['-', '/', ':']):
                ticker = yf.Ticker(symbol)
                
                return {
                    'info': ticker.info,
                    'financials': ticker.financials.to_dict(),
                    'quarterly_financials': ticker.quarterly_financials.to_dict(),
                    'balance_sheet': ticker.balance_sheet.to_dict(),
                    'quarterly_balance_sheet': ticker.quarterly_balance_sheet.to_dict(),
                    'cashflow': ticker.cashflow.to_dict(),
                    'quarterly_cashflow': ticker.quarterly_cashflow.to_dict(),
                    'recommendations': ticker.recommendations.to_dict() if not ticker.recommendations.empty else {},
                    'calendar': ticker.calendar.to_dict() if hasattr(ticker, 'calendar') and ticker.calendar is not None else {}
                }
            else:
                # For crypto, we might use a different API or return minimal data
                return {
                    'info': {
                        'symbol': symbol,
                        'type': 'cryptocurrency',
                        'message': 'Fundamental data not available for cryptocurrencies'
                    }
                }
                
        except Exception as e:
            logger.error(f"Error fetching fundamentals for {symbol}: {e}")
            return {'error': str(e)}
    
    def get_news(self, symbol: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Fetch news articles related to a symbol.
        
        Args:
            symbol: The trading pair/symbol
            limit: Maximum number of news items to return
            
        Returns:
            list: List of news articles
        """
        # This is a placeholder. In a real implementation, you would use a news API
        # like NewsAPI, Alpha Vantage News, or a web scraping solution.
        logger.warning("News functionality not implemented yet")
        return []

    def clear_cache(self, older_than_days: int = 30) -> None:
        """
        Clear cached data older than the specified number of days.
        
        Args:
            older_than_days: Clear data older than this many days
        """
        cutoff_time = time.time() - (older_than_days * 24 * 3600)
        
        for cache_file in self.cache_dir.glob('*.parquet'):
            if cache_file.stat().st_mtime < cutoff_time:
                try:
                    cache_file.unlink()
                    logger.debug(f"Removed old cache file: {cache_file}")
                except Exception as e:
                    logger.error(f"Error removing cache file {cache_file}: {e}")
