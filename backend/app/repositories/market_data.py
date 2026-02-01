"""
Market data repository for handling market data operations.
"""
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from uuid import UUID
from decimal import Decimal
from sqlalchemy import select, func, and_, or_, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
import pandas as pd
import numpy as np

from ..models.asset import Asset, AssetType
from ..models.trading import MarketData, MarketDataAggregate
from .base import BaseRepository

class MarketDataRepository:
    """
    Repository for market data operations.
    """
    
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
    
    # Market Data Operations
    
    async def get_latest_price(self, asset_id: UUID) -> Optional[Decimal]:
        """
        Get the latest price for an asset.
        
        Args:
            asset_id: ID of the asset
            
        Returns:
            Optional[Decimal]: The latest price if found, None otherwise
        """
        query = (
            select(MarketData.close)
            .where(MarketData.asset_id == asset_id)
            .order_by(MarketData.timestamp.desc())
            .limit(1)
        )
        
        result = await self.db_session.execute(query)
        return result.scalar_one_or_none()
    
    async def get_historical_data(
        self,
        asset_id: UUID,
        start_date: datetime,
        end_date: datetime,
        interval: str = '1d',
        as_dataframe: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Get historical market data for an asset.
        
        Args:
            asset_id: ID of the asset
            start_date: Start date for the data
            end_date: End date for the data
            interval: Data interval (1m, 5m, 15m, 1h, 1d, etc.)
            as_dataframe: Whether to return data as a pandas DataFrame
            
        Returns:
            Union[List[Dict[str, Any]], pd.DataFrame]: Historical market data
        """
        # For standard intervals, use the aggregates table
        if interval in ['1m', '5m', '15m', '1h', '1d']:
            query = (
                select(MarketDataAggregate)
                .where(
                    and_(
                        MarketDataAggregate.asset_id == asset_id,
                        MarketDataAggregate.timeframe == interval,
                        MarketDataAggregate.timestamp >= start_date,
                        MarketDataAggregate.timestamp <= end_date
                    )
                )
                .order_by(MarketDataAggregate.timestamp)
            )
            
            result = await self.db_session.execute(query)
            data = [
                {
                    'timestamp': row.MarketDataAggregate.timestamp,
                    'open': row.MarketDataAggregate.open,
                    'high': row.MarketDataAggregate.high,
                    'low': row.MarketDataAggregate.low,
                    'close': row.MarketDataAggregate.close,
                    'volume': row.MarketDataAggregate.volume,
                    'vwap': row.MarketDataAggregate.vwap,
                    'trade_count': row.MarketDataAggregate.trade_count
                }
                for row in result.all()
            ]
        else:
            # For custom intervals, use raw tick data and resample
            query = (
                select(MarketData)
                .where(
                    and_(
                        MarketData.asset_id == asset_id,
                        MarketData.timestamp >= start_date,
                        MarketData.timestamp <= end_date
                    )
                )
                .order_by(MarketData.timestamp)
            )
            
            result = await self.db_session.execute(query)
            data = [
                {
                    'timestamp': row.MarketData.timestamp,
                    'open': row.MarketData.open,
                    'high': row.MarketData.high,
                    'low': row.MarketData.low,
                    'close': row.MarketData.close,
                    'volume': row.MarketData.volume
                }
                for row in result.all()
            ]
            
            # Convert to DataFrame for resampling if needed
            if data and interval != '1m':
                df = pd.DataFrame(data).set_index('timestamp')
                
                # Resample based on interval
                if interval.endswith('m'):
                    freq = f"{interval[:-1]}T"  # Convert '5m' to '5T' for pandas
                elif interval.endswith('h'):
                    freq = f"{interval[:-1]}H"
                elif interval.endswith('d'):
                    freq = f"{interval[:-1]}D"
                else:
                    freq = interval
                
                # Resample OHLCV data
                ohlc_dict = {
                    'open': 'first',
                    'high': 'max',
                    'low': 'min',
                    'close': 'last',
                    'volume': 'sum'
                }
                
                resampled = df.resample(freq).agg(ohlc_dict)
                resampled = resampled.dropna()
                
                # Convert back to list of dicts
                data = resampled.reset_index().to_dict('records')
        
        if as_dataframe and data:
            return pd.DataFrame(data).set_index('timestamp')
        
        return data
    
    async def get_assets_with_market_data(
        self,
        asset_type: Optional[AssetType] = None,
        exchange: Optional[str] = None,
        has_data: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Get assets with optional filters and market data availability.
        
        Args:
            asset_type: Filter by asset type
            exchange: Filter by exchange
            has_data: Whether to only include assets with market data
            
        Returns:
            List[Dict[str, Any]]: List of assets with market data info
        """
        query = (
            select(
                Asset,
                func.max(MarketData.timestamp).label('last_updated')
            )
            .join(MarketData, Asset.id == MarketData.asset_id, isouter=True)
            .group_by(Asset.id)
        )
        
        if asset_type:
            query = query.where(Asset.type == asset_type)
            
        if exchange:
            query = query.where(Asset.exchange == exchange)
            
        if has_data:
            query = query.having(func.count(MarketData.id) > 0)
        
        result = await self.db_session.execute(query)
        
        return [
            {
                'id': asset.id,
                'symbol': asset.symbol,
                'name': asset.name,
                'type': asset.type,
                'exchange': asset.exchange,
                'currency': asset.currency,
                'last_updated': last_updated,
                'is_active': asset.is_active
            }
            for asset, last_updated in result.all()
        ]
    
    async def get_asset_price_history(
        self,
        asset_id: UUID,
        start_date: datetime,
        end_date: datetime,
        interval: str = '1d',
        price_type: str = 'close'
    ) -> Dict[str, Any]:
        """
        Get price history for an asset.
        
        Args:
            asset_id: ID of the asset
            start_date: Start date for the data
            end_date: End date for the data
            interval: Data interval (1m, 5m, 15m, 1h, 1d, etc.)
            price_type: Type of price to return (open, high, low, close, vwap)
            
        Returns:
            Dict[str, Any]: Price history with timestamps and values
        """
        data = await self.get_historical_data(asset_id, start_date, end_date, interval)
        
        if not data:
            return {
                'asset_id': str(asset_id),
                'prices': [],
                'timestamps': [],
                'interval': interval,
                'price_type': price_type,
                'start_date': start_date,
                'end_date': end_date
            }
        
        # Convert to DataFrame for easier manipulation
        df = pd.DataFrame(data)
        
        # Ensure timestamps are timezone-naive for JSON serialization
        if hasattr(df['timestamp'].iloc[0], 'tzinfo') and df['timestamp'].iloc[0].tzinfo is not None:
            df['timestamp'] = df['timestamp'].dt.tz_localize(None)
        
        # Get the requested price type
        if price_type not in ['open', 'high', 'low', 'close', 'vwap']:
            price_type = 'close'
        
        # If vwap is requested but not available, fall back to close
        if price_type == 'vwap' and 'vwap' not in df.columns:
            price_type = 'close'
        
        # Get price data
        prices = df[price_type].tolist()
        timestamps = df['timestamp'].tolist()
        
        # Calculate returns
        returns = df[price_type].pct_change().dropna().tolist()
        
        # Calculate statistics
        stats = {}
        if len(prices) > 0:
            stats = {
                'start_price': float(prices[0]),
                'end_price': float(prices[-1]),
                'min_price': float(df[price_type].min()),
                'max_price': float(df[price_type].max()),
                'avg_price': float(df[price_type].mean()),
                'price_change': float(prices[-1] - prices[0]),
                'price_change_pct': float((prices[-1] - prices[0]) / prices[0] * 100) if prices[0] != 0 else 0.0,
                'volatility': float(df[price_type].pct_change().std() * np.sqrt(252)) if len(prices) > 1 else 0.0,
                'num_data_points': len(prices)
            }
        
        return {
            'asset_id': str(asset_id),
            'prices': [float(p) for p in prices],
            'timestamps': timestamps,
            'returns': [float(r) for r in returns],
            'interval': interval,
            'price_type': price_type,
            'start_date': start_date,
            'end_date': end_date,
            'stats': stats
        }
    
    async def get_assets_price_history(
        self,
        asset_ids: List[UUID],
        start_date: datetime,
        end_date: datetime,
        interval: str = '1d',
        price_type: str = 'close'
    ) -> Dict[str, Any]:
        """
        Get price history for multiple assets.
        
        Args:
            asset_ids: List of asset IDs
            start_date: Start date for the data
            end_date: End date for the data
            interval: Data interval (1m, 5m, 15m, 1h, 1d, etc.)
            price_type: Type of price to return (open, high, low, close, vwap)
            
        Returns:
            Dict[str, Any]: Price history for all requested assets
        """
        result = {}
        
        for asset_id in asset_ids:
            history = await self.get_asset_price_history(
                asset_id=asset_id,
                start_date=start_date,
                end_date=end_date,
                interval=interval,
                price_type=price_type
            )
            result[str(asset_id)] = history
        
        return {
            'assets': result,
            'interval': interval,
            'price_type': price_type,
            'start_date': start_date,
            'end_date': end_date
        }
    
    async def get_correlation_matrix(
        self,
        asset_ids: List[UUID],
        start_date: datetime,
        end_date: datetime,
        interval: str = '1d',
        price_type: str = 'close'
    ) -> Dict[str, Any]:
        """
        Calculate correlation matrix for a list of assets.
        
        Args:
            asset_ids: List of asset IDs
            start_date: Start date for the data
            end_date: End date for the data
            interval: Data interval (1m, 5m, 15m, 1h, 1d, etc.)
            price_type: Type of price to use for correlation (open, high, low, close, vwap)
            
        Returns:
            Dict[str, Any]: Correlation matrix and related data
        """
        # Get price data for all assets
        price_data = {}
        symbols = {}
        
        for asset_id in asset_ids:
            # Get asset info
            asset = await self.db_session.get(Asset, asset_id)
            if not asset:
                continue
                
            # Get price history
            history = await self.get_asset_price_history(
                asset_id=asset_id,
                start_date=start_date,
                end_date=end_date,
                interval=interval,
                price_type=price_type
            )
            
            if history['prices']:
                price_data[asset.symbol] = history['prices']
                symbols[asset.symbol] = {
                    'id': str(asset_id),
                    'name': asset.name,
                    'type': asset.type,
                    'exchange': asset.exchange
                }
        
        if not price_data:
            return {
                'correlation_matrix': {},
                'symbols': {},
                'start_date': start_date,
                'end_date': end_date,
                'interval': interval,
                'price_type': price_type
            }
        
        # Create DataFrame with all price series
        df = pd.DataFrame(price_data)
        
        # Calculate daily returns
        returns = df.pct_change().dropna()
        
        # Calculate correlation matrix
        corr_matrix = returns.corr()
        
        # Convert to dictionary for JSON serialization
        corr_dict = corr_matrix.to_dict()
        
        # Round correlation values to 4 decimal places
        for k1 in corr_dict:
            for k2 in corr_dict[k1]:
                corr_dict[k1][k2] = round(corr_dict[k1][k2], 4)
        
        return {
            'correlation_matrix': corr_dict,
            'symbols': symbols,
            'start_date': start_date,
            'end_date': end_date,
            'interval': interval,
            'price_type': price_type,
            'num_assets': len(symbols),
            'num_data_points': len(returns)
        }
