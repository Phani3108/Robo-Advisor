"""
Tests for the MarketDataManager class.
"""
import unittest
from unittest.mock import patch, MagicMock, call
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta
import os
import tempfile
import shutil

from src.data.market_data import MarketDataManager

class TestMarketDataManager(unittest.TestCase):
    """Test cases for MarketDataManager."""

    def setUp(self):
        """Set up test fixtures before each test method."""
        # Create a temporary directory for test data
        self.test_dir = tempfile.mkdtemp()
        
        # Mock configuration
        self.config = {
            'data': {
                'cache_dir': os.path.join(self.test_dir, 'cache'),
                'data_sources': {
                    'yfinance': {
                        'enabled': True
                    },
                    'alpha_vantage': {
                        'enabled': True,
                        'api_key': 'test_api_key'
                    },
                    'pandas_datareader': {
                        'enabled': True
                    }
                },
                'cache_expiry_days': 1
            }
        }
        
        # Create MarketDataManager instance
        self.manager = MarketDataManager(self.config)
        
        # Sample market data
        self.sample_data = pd.DataFrame({
            'open': [100, 101, 99, 102, 101],
            'high': [101, 102, 100, 103, 102],
            'low': [99, 100, 98, 101, 100],
            'close': [100.5, 101.5, 99.5, 102.5, 101.5],
            'volume': [10000, 15000, 8000, 12000, 11000]
        }, index=pd.date_range('2023-01-01', periods=5))
    
    def tearDown(self):
        """Clean up after each test method."""
        # Remove the temporary directory
        shutil.rmtree(self.test_dir)
    
    def test_initialization(self):
        """Test MarketDataManager initialization."""
        self.assertEqual(self.manager.cache_dir, self.config['data']['cache_dir'])
        self.assertTrue(os.path.exists(self.manager.cache_dir))
    
    @patch('yfinance.download')
    def test_get_historical_data_yfinance(self, mock_download):
        """Test getting historical data from Yahoo Finance."""
        # Mock yfinance response
        mock_download.return_value = self.sample_data
        
        # Get historical data
        data = self.manager.get_historical_data(
            symbol='AAPL',
            start_date='2023-01-01',
            end_date='2023-01-05',
            interval='1d',
            source='yfinance'
        )
        
        # Verify data
        self.assertIsInstance(data, pd.DataFrame)
        self.assertEqual(len(data), 5)
        self.assertIn('close', data.columns)
        
        # Verify yfinance was called with correct parameters
        mock_download.assert_called_once_with(
            'AAPL',
            start='2023-01-01',
            end='2023-01-05',
            interval='1d',
            progress=False,
            show_errors=True
        )
    
    @patch('alpha_vantage.timeseries.TimeSeries.get_daily')
    def test_get_historical_data_alpha_vantage(self, mock_get_daily):
        """Test getting historical data from Alpha Vantage."""
        # Mock Alpha Vantage response
        mock_data = {
            'Time Series (Daily)': {
                '2023-01-05': {
                    '1. open': '101.0',
                    '2. high': '102.0',
                    '3. low': '100.0',
                    '4. close': '101.5',
                    '5. volume': '11000'
                },
                '2023-01-04': {
                    '1. open': '102.0',
                    '2. high': '103.0',
                    '3. low': '101.0',
                    '4. close': '102.5',
                    '5. volume': '12000'
                }
            }
        }
        mock_get_daily.return_value = (mock_data, None)
        
        # Get historical data
        data = self.manager.get_historical_data(
            symbol='AAPL',
            start_date='2023-01-04',
            end_date='2023-01-05',
            interval='1d',
            source='alpha_vantage'
        )
        
        # Verify data
        self.assertIsInstance(data, pd.DataFrame)
        self.assertEqual(len(data), 2)
        self.assertIn('close', data.columns)
        
        # Verify Alpha Vantage was called with correct parameters
        mock_get_daily.assert_called_once_with(symbol='AAPL', outputsize='compact')
    
    @patch('pandas_datareader.data.DataReader')
    def test_get_historical_data_pandas_datareader(self, mock_datareader):
        """Test getting historical data using pandas-datareader."""
        # Mock pandas-datareader response
        mock_datareader.return_value = self.sample_data
        
        # Get historical data
        data = self.manager.get_historical_data(
            symbol='AAPL',
            start_date='2023-01-01',
            end_date='2023-01-05',
            interval='1d',
            source='pandas_datareader',
            data_source='yahoo'
        )
        
        # Verify data
        self.assertIsInstance(data, pd.DataFrame)
        self.assertEqual(len(data), 5)
        self.assertIn('close', data.columns)
        
        # Verify pandas-datareader was called with correct parameters
        mock_datareader.assert_called_once_with(
            'AAPL',
            'yahoo',
            start='2023-01-01',
            end='2023-01-05'
        )
    
    def test_cache_operations(self):
        """Test caching and retrieving data from cache."""
        # Save data to cache
        cache_key = self.manager._get_cache_key('AAPL', '2023-01-01', '2023-01-05', '1d', 'test')
        self.manager._save_to_cache(cache_key, self.sample_data)
        
        # Verify file was created
        cache_file = os.path.join(self.manager.cache_dir, f"{cache_key}.parquet")
        self.assertTrue(os.path.exists(cache_file))
        
        # Load data from cache
        loaded_data = self.manager._load_from_cache(cache_key, max_age_days=1)
        
        # Verify loaded data matches original
        pd.testing.assert_frame_equal(loaded_data, self.sample_data)
        
        # Test cache expiration
        expired_data = self.manager._load_from_cache(cache_key, max_age_days=0)
        self.assertIsNone(expired_data)
    
    @patch('yfinance.download')
    def test_get_historical_data_caching(self, mock_download):
        """Test that data is cached and retrieved from cache."""
        # Mock yfinance response
        mock_download.return_value = self.sample_data
        
        # First call - should fetch from source and cache
        data1 = self.manager.get_historical_data(
            symbol='AAPL',
            start_date='2023-01-01',
            end_date='2023-01-05',
            interval='1d',
            source='yfinance'
        )
        
        # Second call - should use cache
        data2 = self.manager.get_historical_data(
            symbol='AAPL',
            start_date='2023-01-01',
            end_date='2023-01-05',
            interval='1d',
            source='yfinance'
        )
        
        # Verify data is the same
        pd.testing.assert_frame_equal(data1, data2)
        
        # Verify yfinance was only called once (second call should use cache)
        mock_download.assert_called_once()
    
    @patch('yfinance.download')
    def test_get_historical_data_invalid_source(self, mock_download):
        """Test getting historical data with invalid source."""
        # Try to get data with invalid source
        with self.assertRaises(ValueError):
            self.manager.get_historical_data(
                symbol='AAPL',
                start_date='2023-01-01',
                end_date='2023-01-05',
                interval='1d',
                source='invalid_source'
            )
        
        # Verify yfinance was not called
        mock_download.assert_not_called()
    
    @patch('yfinance.download')
    def test_get_historical_data_empty_result(self, mock_download):
        """Test handling of empty data from source."""
        # Mock empty response
        mock_download.return_value = pd.DataFrame()
        
        # Try to get data
        data = self.manager.get_historical_data(
            symbol='INVALID',
            start_date='2023-01-01',
            end_date='2023-01-05',
            interval='1d',
            source='yfinance'
        )
        
        # Verify empty DataFrame is returned
        self.assertIsInstance(data, pd.DataFrame)
        self.assertTrue(data.empty)
    
    def test_clean_cache(self):
        """Test cleaning up expired cache files."""
        # Create some test cache files
        cache_dir = self.manager.cache_dir
        
        # Create a recent file
        recent_file = os.path.join(cache_dir, "recent_file.parquet")
        pd.DataFrame().to_parquet(recent_file)
        
        # Create an old file
        old_file = os.path.join(cache_dir, "old_file.parquet")
        pd.DataFrame().to_parquet(old_file)
        old_time = datetime.now().timestamp() - (25 * 60 * 60)  # 25 hours ago
        os.utime(old_file, (old_time, old_time))
        
        # Clean cache with 1 day expiration
        self.manager.clean_cache(expiry_days=1)
        
        # Verify recent file still exists, old file was deleted
        self.assertTrue(os.path.exists(recent_file))
        self.assertFalse(os.path.exists(old_file))

if __name__ == "__main__":
    unittest.main()
