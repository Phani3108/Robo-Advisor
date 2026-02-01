import { marketAPI } from './api';

// Mock data for development
const MOCK_MARKET_DATA = {
  indices: [
    { symbol: '^GSPC', name: 'S&P 500', price: 5123.45, change: 23.67, changePercent: 0.46 },
    { symbol: '^DJI', name: 'Dow 30', price: 38459.23, change: 145.32, changePercent: 0.38 },
    { symbol: '^IXIC', name: 'NASDAQ', price: 16345.67, change: 89.45, changePercent: 0.55 },
    { symbol: '^RUT', name: 'Russell 2000', price: 2034.56, change: 12.34, changePercent: 0.61 },
  ],
  topGainers: [
    { symbol: 'AAPL', name: 'Apple Inc.', price: 185.64, change: 5.32, changePercent: 2.95 },
    { symbol: 'TSLA', name: 'Tesla, Inc.', price: 245.78, change: 12.34, changePercent: 5.29 },
    { symbol: 'NVDA', name: 'NVIDIA Corporation', price: 945.23, change: 35.67, changePercent: 3.92 },
  ],
  topLosers: [
    { symbol: 'AMZN', name: 'Amazon.com, Inc.', price: 178.45, change: -3.21, changePercent: -1.76 },
    { symbol: 'META', name: 'Meta Platforms, Inc.', price: 498.32, change: -5.67, changePercent: -1.12 },
    { symbol: 'GOOGL', name: 'Alphabet Inc.', price: 168.76, change: -2.54, changePercent: -1.48 },
  ],
};

const MOCK_STOCKS = [
  { symbol: 'AAPL', name: 'Apple Inc.', price: 185.64, change: 5.32, changePercent: 2.95, volume: 65432100, marketCap: 2.9e12 },
  { symbol: 'MSFT', name: 'Microsoft Corporation', price: 423.56, change: 3.45, changePercent: 0.82, volume: 23456700, marketCap: 3.2e12 },
  { symbol: 'GOOGL', name: 'Alphabet Inc.', price: 168.76, change: -2.54, changePercent: -1.48, volume: 12345600, marketCap: 2.1e12 },
  { symbol: 'AMZN', name: 'Amazon.com, Inc.', price: 178.45, change: -3.21, changePercent: -1.76, volume: 34567800, marketCap: 1.8e12 },
  { symbol: 'META', name: 'Meta Platforms, Inc.', price: 498.32, change: -5.67, changePercent: -1.12, volume: 12345600, marketCap: 1.3e12 },
  { symbol: 'TSLA', name: 'Tesla, Inc.', price: 245.78, change: 12.34, changePercent: 5.29, volume: 98765400, marketCap: 780e9 },
  { symbol: 'NVDA', name: 'NVIDIA Corporation', price: 945.23, change: 35.67, changePercent: 3.92, volume: 56789000, marketCap: 2.3e12 },
  { symbol: 'JPM', name: 'JPMorgan Chase & Co.', price: 198.76, change: 1.23, changePercent: 0.62, volume: 12345000, marketCap: 570e9 },
  { symbol: 'V', name: 'Visa Inc.', price: 278.34, change: -1.23, changePercent: -0.44, volume: 5678000, marketCap: 560e9 },
  { symbol: 'WMT', name: 'Walmart Inc.', price: 59.87, change: 0.45, changePercent: 0.76, volume: 9876000, marketCap: 480e9 },
];

class MarketService {
  // Get current quote for a symbol
  static async getQuote(symbol) {
    try {
      const response = await marketAPI.getQuote(symbol);
      return { success: true, data: response.data };
    } catch (error) {
      console.error(`Failed to fetch quote for ${symbol}:`, error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to fetch quote' 
      };
    }
  }

  // Get historical market data
  static async getHistoricalData(symbol, interval = '1d', startDate, endDate) {
    try {
      const response = await marketAPI.getHistoricalData(symbol, interval, startDate, endDate);
      return { success: true, data: response.data };
    } catch (error) {
      console.error(`Failed to fetch historical data for ${symbol}:`, error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to fetch historical data' 
      };
    }
  }

  // Search for symbols
  static async searchSymbols(query) {
    try {
      // In a real app, this would be an API call
      // const response = await marketAPI.searchSymbols(query);
      // return { success: true, data: response.data };
      
      // Mock implementation
      if (!query) {
        return { success: true, data: MOCK_STOCKS };
      }
      
      const lowerQuery = query.toLowerCase();
      const results = MOCK_STOCKS.filter(
        stock =>
          stock.symbol.toLowerCase().includes(lowerQuery) ||
          stock.name.toLowerCase().includes(lowerQuery)
      );
      
      return { 
        success: true, 
        data: results 
      };
    } catch (error) {
      console.error('Failed to search symbols:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to search symbols',
        data: []
      };
    }
  }

  // Get market overview (e.g., indices, top gainers/losers)
  static async getMarketOverview() {
    try {
      // In a real app, this would be an API call
      // const response = await marketAPI.getMarketOverview();
      // return { success: true, data: response.data };
      
      // Mock implementation
      return {
        success: true,
        data: MOCK_MARKET_DATA
      };
    } catch (error) {
      console.error('Failed to fetch market overview:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to fetch market overview',
        data: MOCK_MARKET_DATA // Fallback to mock data
      };
    }
  }
}

export default MarketService;
