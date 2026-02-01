import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import MarketPage from '../MarketPage';
import { AuthProvider } from '../../contexts/AuthContext';

// Mock the useMarketData hook
jest.mock('../../hooks/useMarketData', () => ({
  __esModule: true,
  default: () => ({
    searchResults: [
      { 
        symbol: 'AAPL', 
        name: 'Apple Inc.', 
        price: 185.64, 
        change: 5.32, 
        changePercent: 2.95, 
        volume: 65432100, 
        marketCap: 2.9e12 
      },
    ],
    marketOverview: {
      indices: [
        { symbol: '^GSPC', name: 'S&P 500', price: 5123.45, change: 23.67, changePercent: 0.46 },
      ],
      topGainers: [
        { symbol: 'AAPL', name: 'Apple Inc.', price: 185.64, change: 5.32, changePercent: 2.95 },
      ],
      topLosers: [
        { symbol: 'AMZN', name: 'Amazon.com, Inc.', price: 178.45, change: -3.21, changePercent: -1.76 },
      ],
    },
    loading: false,
    error: null,
    searchSymbols: jest.fn(),
    getMarketOverview: jest.fn(),
  }),
}));

// Mock the chart components
jest.mock('react-chartjs-2', () => ({
  Line: () => <div data-testid="line-chart">Line Chart</div>,
  Bar: () => <div data-testid="bar-chart">Bar Chart</div>,
}));

// Create a test-utils file to wrap components with providers
const renderWithProviders = (ui, { route = '/' } = {}) => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });

  return {
    ...render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <MemoryRouter initialEntries={[route]}>
            {ui}
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    ),
    queryClient,
  };
};

describe('MarketPage', () => {
  beforeEach(() => {
    // Clear all mocks before each test
    jest.clearAllMocks();
  });

  it('renders the market page with all sections', () => {
    renderWithProviders(<MarketPage />);
    
    // Check for main sections
    expect(screen.getByText('Markets')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('Search stocks, ETFs, crypto...')).toBeInTheDocument();
    
    // Check for market overview sections
    expect(screen.getByText('Market Indices')).toBeInTheDocument();
    expect(screen.getByText('Top Gainers')).toBeInTheDocument();
    expect(screen.getByText('Top Losers')).toBeInTheDocument();
    
    // Check for market trends chart
    expect(screen.getByText('Market Trends')).toBeInTheDocument();
    
    // Check for market data table
    expect(screen.getByRole('table')).toBeInTheDocument();
  });

  it('displays market data in the table', () => {
    renderWithProviders(<MarketPage />);
    
    // Check if the mock data is displayed in the table
    expect(screen.getByText('AAPL')).toBeInTheDocument();
    expect(screen.getByText('Apple Inc.')).toBeInTheDocument();
    expect(screen.getByText('$185.64')).toBeInTheDocument();
    expect(screen.getByText('+$5.32')).toBeInTheDocument();
    expect(screen.getByText('+2.95%')).toBeInTheDocument();
  });

  it('allows searching for stocks', async () => {
    const { getByPlaceholderText } = renderWithProviders(<MarketPage />);
    
    const searchInput = getByPlaceholderText('Search stocks, ETFs, crypto...');
    fireEvent.change(searchInput, { target: { value: 'AAPL' } });
    
    // Wait for any potential debouncing
    await waitFor(() => {
      expect(screen.getByText('Apple Inc.')).toBeInTheDocument();
    });
  });

  it('displays market indices in the overview', () => {
    renderWithProviders(<MarketPage />);
    
    // Check if the mock index data is displayed
    expect(screen.getByText('S&P 500')).toBeInTheDocument();
    expect(screen.getByText('$5,123.45')).toBeInTheDocument();
    expect(screen.getByText('+23.67')).toBeInTheDocument();
  });

  it('displays top gainers and losers', () => {
    renderWithProviders(<MarketPage />);
    
    // Check top gainers
    expect(screen.getByText('AAPL')).toBeInTheDocument();
    expect(screen.getByText('+5.32 (2.95%)')).toBeInTheDocument();
    
    // Check top losers
    expect(screen.getByText('AMZN')).toBeInTheDocument();
    expect(screen.getByText('-3.21 (-1.76%)')).toBeInTheDocument();
  });

  it('allows switching between time ranges on the chart', () => {
    renderWithProviders(<MarketPage />);
    
    // Find and click on a different time range
    const oneWeekTab = screen.getByText('1W');
    fireEvent.click(oneWeekTab);
    
    // The chart should still be visible
    expect(screen.getByTestId('line-chart')).toBeInTheDocument();
  });

  it('displays loading state when data is being fetched', () => {
    // Mock the hook to return loading state
    jest.mock('../../hooks/useMarketData', () => ({
      __esModule: true,
      default: () => ({
        searchResults: [],
        marketOverview: null,
        loading: true,
        error: null,
        searchSymbols: jest.fn(),
        getMarketOverview: jest.fn(),
      }),
    }));
    
    renderWithProviders(<MarketPage />);
    
    // Check if loading indicators are shown
    const loadingIndicators = screen.getAllByRole('progressbar');
    expect(loadingIndicators.length).toBeGreaterThan(0);
  });

  it('displays error message when there is an error', () => {
    // Mock the hook to return an error
    const errorMessage = 'Failed to load market data';
    
    jest.mock('../../hooks/useMarketData', () => ({
      __esModule: true,
      default: () => ({
        searchResults: [],
        marketOverview: null,
        loading: false,
        error: { message: errorMessage },
        searchSymbols: jest.fn(),
        getMarketOverview: jest.fn(),
      }),
    }));
    
    renderWithProviders(<MarketPage />);
    
    // Check if error message is displayed
    expect(screen.getByText(errorMessage)).toBeInTheDocument();
  });
});
