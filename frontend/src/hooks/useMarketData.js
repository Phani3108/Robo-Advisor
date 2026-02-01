import { useState, useCallback } from 'react';
import MarketService from '../services/MarketService';
import useApi from './useApi';

/**
 * Custom hook for market data operations
 */
const useMarketData = () => {
  // State for market data
  const [quote, setQuote] = useState(null);
  const [historicalData, setHistoricalData] = useState(null);
  const [searchResults, setSearchResults] = useState([]);
  const [marketOverview, setMarketOverview] = useState(null);
  const [error, setError] = useState(null);

  // API hooks for different market data operations
  const { callApi: fetchQuote, loading: loadingQuote } = useApi(
    MarketService.getQuote,
    {
      onSuccess: setQuote,
      onError: setError,
    }
  );

  const { callApi: fetchHistoricalData, loading: loadingHistoricalData } = useApi(
    MarketService.getHistoricalData,
    {
      onSuccess: setHistoricalData,
      onError: setError,
      requireAuth: false, // Historical data might not require auth
    }
  );

  const { callApi: searchSymbols, loading: searchingSymbols } = useApi(
    MarketService.searchSymbols,
    {
      onSuccess: setSearchResults,
      onError: setError,
      requireAuth: false, // Search might not require auth
    }
  );

  const { callApi: fetchMarketOverview, loading: loadingMarketOverview } = useApi(
    MarketService.getMarketOverview,
    {
      onSuccess: setMarketOverview,
      onError: setError,
      requireAuth: false, // Market overview might not require auth
    }
  );

  // Wrapper functions with error handling
  const getQuote = useCallback(async (symbol) => {
    try {
      if (!symbol) {
        setQuote(null);
        return null;
      }
      return await fetchQuote(symbol);
    } catch (err) {
      console.error(`Error fetching quote for ${symbol}:`, err);
      throw err;
    }
  }, [fetchQuote]);

  const getHistoricalData = useCallback(async (symbol, interval = '1d', startDate, endDate) => {
    try {
      if (!symbol) {
        setHistoricalData(null);
        return null;
      }
      return await fetchHistoricalData(symbol, interval, startDate, endDate);
    } catch (err) {
      console.error(`Error fetching historical data for ${symbol}:`, err);
      throw err;
    }
  }, [fetchHistoricalData]);

  const search = useCallback(async (query) => {
    try {
      if (!query || query.trim() === '') {
        setSearchResults([]);
        return [];
      }
      return await searchSymbols(query);
    } catch (err) {
      console.error('Error searching symbols:', err);
      throw err;
    }
  }, [searchSymbols]);

  const getOverview = useCallback(async () => {
    try {
      return await fetchMarketOverview();
    } catch (err) {
      console.error('Error fetching market overview:', err);
      throw err;
    }
  }, [fetchMarketOverview]);

  // Clear search results
  const clearSearch = useCallback(() => {
    setSearchResults([]);
  }, []);

  return {
    // State
    quote,
    historicalData,
    searchResults,
    marketOverview,
    error,
    loading: loadingQuote || loadingHistoricalData || searchingSymbols || loadingMarketOverview,
    
    // Actions
    getQuote,
    getHistoricalData,
    searchSymbols: search,
    getMarketOverview: getOverview,
    clearSearch,
  };
};

export default useMarketData;
