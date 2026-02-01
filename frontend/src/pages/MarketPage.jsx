import React, { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Typography,
  Paper,
  Grid,
  TextField,
  InputAdornment,
  Card,
  CardContent,
  CardHeader,
  Divider,
  Tabs,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TableSortLabel,
  Chip,
  CircularProgress,
  IconButton,
  Tooltip,
  useTheme,
  alpha,
} from '@mui/material';
import {
  Search as SearchIcon,
  StarBorder as StarIcon,
  Star as StarFilledIcon,
  ShowChart as ChartIcon,
  TrendingUp as TrendingUpIcon,
  TrendingDown as TrendingDownIcon,
  Refresh as RefreshIcon,
  FilterList as FilterIcon,
} from '@mui/icons-material';
import { Line, Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip as ChartTooltip,
  Legend,
  Filler,
} from 'chart.js';
import { useMarketData } from '../hooks/useMarketData';
import { formatCurrency, formatPercentage, formatNumberWithCommas } from '../utils/formatters';

// Register ChartJS components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  ChartTooltip,
  Legend,
  Filler
);

// Tab panel component
function TabPanel(props) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`market-tabpanel-${index}`}
      aria-labelledby={`market-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ p: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
}

// Market data table component
const MarketDataTable = ({ data, loading, onRowClick }) => {
  const [orderBy, setOrderBy] = useState('symbol');
  const [order, setOrder] = useState('asc');
  const [favorites, setFavorites] = useState(new Set());
  const theme = useTheme();

  const handleRequestSort = (property) => {
    const isAsc = orderBy === property && order === 'asc';
    setOrder(isAsc ? 'desc' : 'asc');
    setOrderBy(property);
  };

  const toggleFavorite = (symbol, e) => {
    e.stopPropagation();
    setFavorites(prev => {
      const newFavorites = new Set(prev);
      if (newFavorites.has(symbol)) {
        newFavorites.delete(symbol);
      } else {
        newFavorites.add(symbol);
      }
      return newFavorites;
    });
  };

  const sortedData = React.useMemo(() => {
    if (!data || data.length === 0) return [];
    
    return [...data].sort((a, b) => {
      let comparison = 0;
      
      // Special handling for different data types
      if (orderBy === 'symbol' || orderBy === 'name') {
        comparison = a[orderBy].localeCompare(b[orderBy]);
      } else if (orderBy === 'change' || orderBy === 'changePercent') {
        comparison = (a[orderBy] || 0) - (b[orderBy] || 0);
      } else {
        // For numeric values
        comparison = (parseFloat(a[orderBy]) || 0) - (parseFloat(b[orderBy]) || 0);
      }
      
      return order === 'asc' ? comparison : -comparison;
    });
  }, [data, orderBy, order]);

  const headers = [
    { id: 'favorite', label: '', sortable: false },
    { id: 'symbol', label: 'Symbol', sortable: true },
    { id: 'name', label: 'Name', sortable: true },
    { id: 'price', label: 'Price', sortable: true, align: 'right' },
    { id: 'change', label: 'Change', sortable: true, align: 'right' },
    { id: 'changePercent', label: 'Change %', sortable: true, align: 'right' },
    { id: 'volume', label: 'Volume', sortable: true, align: 'right' },
    { id: 'marketCap', label: 'Market Cap', sortable: true, align: 'right' },
  ];

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" p={4}>
        <CircularProgress />
      </Box>
    );
  }

  if (!data || data.length === 0) {
    return (
      <Box p={4} textAlign="center">
        <Typography color="textSecondary">
          No market data available
        </Typography>
      </Box>
    );
  }

  return (
    <Paper sx={{ width: '100%', overflow: 'hidden' }}>
      <TableContainer sx={{ maxHeight: 600 }}>
        <Table stickyHeader size="small">
          <TableHead>
            <TableRow>
              {headers.map((header) => (
                <TableCell
                  key={header.id}
                  align={header.align || 'left'}
                  sortDirection={orderBy === header.id ? order : false}
                  sx={{ fontWeight: 'bold' }}
                >
                  {header.sortable ? (
                    <TableSortLabel
                      active={orderBy === header.id}
                      direction={orderBy === header.id ? order : 'asc'}
                      onClick={() => handleRequestSort(header.id)}
                    >
                      {header.label}
                    </TableSortLabel>
                  ) : (
                    header.label
                  )}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {sortedData.map((row) => {
              const isPositive = row.change >= 0;
              const isFavorite = favorites.has(row.symbol);
              
              return (
                <TableRow
                  hover
                  key={row.symbol}
                  onClick={() => onRowClick && onRowClick(row.symbol)}
                  sx={{
                    cursor: 'pointer',
                    '&:last-child td, &:last-child th': { border: 0 },
                    '&:hover': {
                      backgroundColor: alpha(theme.palette.primary.main, 0.04),
                    },
                  }}
                >
                  <TableCell>
                    <IconButton 
                      size="small" 
                      onClick={(e) => toggleFavorite(row.symbol, e)}
                      color={isFavorite ? 'warning' : 'default'}
                    >
                      {isFavorite ? <StarFilledIcon /> : <StarIcon />}
                    </IconButton>
                  </TableCell>
                  <TableCell component="th" scope="row">
                    <Typography fontWeight="medium">
                      {row.symbol}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2" color="textSecondary" noWrap>
                      {row.name}
                    </Typography>
                  </TableCell>
                  <TableCell align="right">
                    <Typography fontWeight="medium">
                      {formatCurrency(row.price)}
                    </Typography>
                  </TableCell>
                  <TableCell align="right">
                    <Box display="flex" alignItems="center" justifyContent="flex-end">
                      {isPositive ? (
                        <TrendingUpIcon color="success" fontSize="small" sx={{ mr: 0.5 }} />
                      ) : (
                        <TrendingDownIcon color="error" fontSize="small" sx={{ mr: 0.5 }} />
                      )}
                      <Typography color={isPositive ? 'success.main' : 'error.main'}>
                        {isPositive ? '+' : ''}{formatCurrency(row.change)}
                      </Typography>
                    </Box>
                  </TableCell>
                  <TableCell align="right">
                    <Chip 
                      label={`${isPositive ? '+' : ''}${row.changePercent?.toFixed(2)}%`}
                      size="small"
                      sx={{
                        backgroundColor: isPositive 
                          ? alpha(theme.palette.success.main, 0.1) 
                          : alpha(theme.palette.error.main, 0.1),
                        color: isPositive ? 'success.main' : 'error.main',
                        fontWeight: 'medium',
                      }}
                    />
                  </TableCell>
                  <TableCell align="right">
                    <Typography variant="body2">
                      {formatNumberWithCommas(row.volume)}
                    </Typography>
                  </TableCell>
                  <TableCell align="right">
                    <Typography variant="body2">
                      {formatCurrency(row.marketCap, 0)}
                    </Typography>
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </TableContainer>
    </Paper>
  );
};

// Market overview component
const MarketOverview = ({ marketData, loading }) => {
  const theme = useTheme();
  
  if (loading || !marketData) {
    return (
      <Box display="flex" justifyContent="center" p={4}>
        <CircularProgress />
      </Box>
    );
  }
  
  return (
    <Grid container spacing={3}>
      {/* Market Indices */}
      <Grid item xs={12} md={4}>
        <Card>
          <CardHeader 
            title="Market Indices" 
            action={
              <Tooltip title="Major market indices">
                <ChartIcon color="action" />
              </Tooltip>
            }
          />
          <Divider />
          <CardContent>
            {marketData.indices.map((index) => {
              const isPositive = index.changePercent >= 0;
              
              return (
                <Box key={index.symbol} mb={2}>
                  <Box display="flex" justifyContent="space-between" alignItems="center" mb={0.5}>
                    <Typography variant="subtitle2">{index.name}</Typography>
                    <Typography variant="subtitle2">{formatCurrency(index.price)}</Typography>
                  </Box>
                  <Box display="flex" justifyContent="space-between" alignItems="center">
                    <Typography variant="caption" color="textSecondary">
                      {index.symbol}
                    </Typography>
                    <Typography 
                      variant="caption" 
                      color={isPositive ? 'success.main' : 'error.main'}
                      sx={{ display: 'flex', alignItems: 'center' }}
                    >
                      {isPositive ? (
                        <TrendingUpIcon fontSize="inherit" sx={{ mr: 0.5 }} />
                      ) : (
                        <TrendingDownIcon fontSize="inherit" sx={{ mr: 0.5 }} />
                      )}
                      {isPositive ? '+' : ''}{index.change.toFixed(2)} ({isPositive ? '+' : ''}{index.changePercent.toFixed(2)}%)
                    </Typography>
                  </Box>
                  {index !== marketData.indices[marketData.indices.length - 1] && <Divider sx={{ my: 1.5 }} />}
                </Box>
              );
            })}
          </CardContent>
        </Card>
      </Grid>
      
      {/* Top Gainers */}
      <Grid item xs={12} md={4}>
        <Card>
          <CardHeader 
            title="Top Gainers" 
            action={
              <Tooltip title="Stocks with the highest price gains">
                <TrendingUpIcon color="success" />
              </Tooltip>
            }
          />
          <Divider />
          <CardContent>
            {marketData.topGainers.map((stock, index) => (
              <Box key={stock.symbol} mb={index < marketData.topGainers.length - 1 ? 2 : 0}>
                <Box display="flex" justifyContent="space-between" alignItems="center" mb={0.5}>
                  <Box>
                    <Typography variant="subtitle2">{stock.symbol}</Typography>
                    <Typography variant="caption" color="textSecondary">
                      {stock.name}
                    </Typography>
                  </Box>
                  <Typography variant="subtitle2" color="success.main">
                    +{stock.changePercent.toFixed(2)}%
                  </Typography>
                </Box>
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Typography variant="body2">
                    {formatCurrency(stock.price)}
                  </Typography>
                  <Typography variant="caption" color="success.main">
                    +{stock.change.toFixed(2)}
                  </Typography>
                </Box>
                {index < marketData.topGainers.length - 1 && <Divider sx={{ my: 1.5 }} />}
              </Box>
            ))}
          </CardContent>
        </Card>
      </Grid>
      
      {/* Top Losers */}
      <Grid item xs={12} md={4}>
        <Card>
          <CardHeader 
            title="Top Losers" 
            action={
              <Tooltip title="Stocks with the highest price declines">
                <TrendingDownIcon color="error" />
              </Tooltip>
            }
          />
          <Divider />
          <CardContent>
            {marketData.topLosers.map((stock, index) => (
              <Box key={stock.symbol} mb={index < marketData.topLosers.length - 1 ? 2 : 0}>
                <Box display="flex" justifyContent="space-between" alignItems="center" mb={0.5}>
                  <Box>
                    <Typography variant="subtitle2">{stock.symbol}</Typography>
                    <Typography variant="caption" color="textSecondary">
                      {stock.name}
                    </Typography>
                  </Box>
                  <Typography variant="subtitle2" color="error.main">
                    {stock.changePercent.toFixed(2)}%
                  </Typography>
                </Box>
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Typography variant="body2">
                    {formatCurrency(stock.price)}
                  </Typography>
                  <Typography variant="caption" color="error.main">
                    {stock.change.toFixed(2)}
                  </Typography>
                </Box>
                {index < marketData.topLosers.length - 1 && <Divider sx={{ my: 1.5 }} />}
              </Box>
            ))}
          </CardContent>
        </Card>
      </Grid>
    </Grid>
  );
};

// Market trends chart component
const MarketTrendsChart = ({ data, loading }) => {
  const theme = useTheme();
  const [timeRange, setTimeRange] = useState('1y');
  
  if (loading || !data) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" height={400}>
        <CircularProgress />
      </Box>
    );
  }
  
  // Mock data for the chart
  const chartData = {
    labels: Array.from({ length: 12 }, (_, i) => {
      const date = new Date();
      date.setMonth(date.getMonth() - 11 + i);
      return date.toLocaleString('default', { month: 'short' });
    }),
    datasets: [
      {
        label: 'S&P 500',
        data: [4200, 4300, 4400, 4500, 4400, 4600, 4700, 4800, 4700, 4900, 5000, 5100],
        borderColor: theme.palette.primary.main,
        backgroundColor: alpha(theme.palette.primary.main, 0.1),
        fill: true,
        tension: 0.4,
      },
      {
        label: 'NASDAQ',
        data: [13000, 13500, 14000, 14500, 14000, 15000, 15500, 16000, 15500, 16500, 17000, 17500],
        borderColor: theme.palette.success.main,
        backgroundColor: alpha(theme.palette.success.main, 0.1),
        fill: true,
        tension: 0.4,
      },
      {
        label: 'DOW',
        data: [33000, 33500, 34000, 34500, 34000, 35000, 35500, 36000, 35500, 36500, 37000, 37500],
        borderColor: theme.palette.warning.main,
        backgroundColor: alpha(theme.palette.warning.main, 0.1),
        fill: true,
        tension: 0.4,
      },
    ],
  };
  
  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
      },
      tooltip: {
        mode: 'index',
        intersect: false,
      },
    },
    scales: {
      x: {
        grid: {
          display: false,
        },
      },
      y: {
        grid: {
          color: theme.palette.divider,
        },
      },
    },
    elements: {
      point: {
        radius: 0,
      },
    },
  };
  
  return (
    <Card>
      <CardHeader 
        title="Market Trends" 
        action={
          <Box display="flex" alignItems="center">
            <Tabs
              value={timeRange}
              onChange={(e, newValue) => setTimeRange(newValue)}
              textColor="primary"
              indicatorColor="primary"
              variant="scrollable"
              scrollButtons="auto"
              sx={{
                '& .MuiTab-root': {
                  minWidth: 60,
                  px: 1,
                  py: 1,
                  minHeight: 'auto',
                },
              }}
            >
              <Tab label="1D" value="1d" />
              <Tab label="1W" value="1w" />
              <Tab label="1M" value="1m" />
              <Tab label="3M" value="3m" />
              <Tab label="1Y" value="1y" />
              <Tab label="5Y" value="5y" />
            </Tabs>
            <Tooltip title="Refresh data">
              <IconButton size="small" sx={{ ml: 1 }}>
                <RefreshIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>
        }
      />
      <Divider />
      <Box sx={{ p: 3, height: 400 }}>
        <Line data={chartData} options={options} />
      </Box>
    </Card>
  );
};

// Main Market Page Component
const MarketPage = () => {
  const [tabValue, setTabValue] = useState(0);
  const [searchQuery, setSearchQuery] = useState('');
  
  // Use our custom hooks
  const { 
    searchSymbols, 
    searchResults, 
    marketOverview, 
    getMarketOverview,
    loading: marketLoading,
    error: marketError
  } = useMarketData();
  
  // Mock market data
  const mockMarketData = {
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
  
  // Mock search results
  const mockStocks = [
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
  
  // Handle tab change
  const handleTabChange = (event, newValue) => {
    setTabValue(newValue);
  };
  
  // Handle search
  const handleSearch = (e) => {
    const query = e.target.value;
    setSearchQuery(query);
    
    if (query.length > 1) {
      searchSymbols(query);
    }
  };
  
  // Handle row click
  const handleRowClick = (symbol) => {
    // Navigate to stock detail page or show details in a modal
    console.log(`Selected stock: ${symbol}`);
  };
  
  // Load market data on component mount
  useEffect(() => {
    getMarketOverview();
  }, [getMarketOverview]);
  
  // Filter stocks based on search query
  const filteredStocks = React.useMemo(() => {
    if (!searchQuery) return [];
    
    const query = searchQuery.toLowerCase();
    return mockStocks.filter(
      stock =>
        stock.symbol.toLowerCase().includes(query) ||
        stock.name.toLowerCase().includes(query)
    );
  }, [searchQuery]);
  
  // Display search results or all stocks based on tab
  const displayData = searchQuery ? filteredStocks : mockStocks;
  const displayMarketData = marketOverview || mockMarketData;

  return (
    <Box sx={{ flexGrow: 1 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3} flexWrap="wrap">
        <Typography variant="h4" gutterBottom>
          Markets
        </Typography>
        <TextField
          placeholder="Search stocks, ETFs, crypto..."
          variant="outlined"
          size="small"
          value={searchQuery}
          onChange={handleSearch}
          InputProps={{
            startAdornment: (
              <InputAdornment position="start">
                <SearchIcon color="action" />
              </InputAdornment>
            ),
            sx: { minWidth: 300 },
          }}
        />
      </Box>
      
      {marketError && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {marketError}
        </Alert>
      )}
      
      {/* Market Overview */}
      {!searchQuery && (
        <>
          <MarketOverview marketData={displayMarketData} loading={marketLoading} />
          
          <Box mt={3}>
            <MarketTrendsChart data={displayMarketData} loading={marketLoading} />
          </Box>
          
          <Box mt={3}>
            <Paper sx={{ mb: 2 }}>
              <Tabs
                value={tabValue}
                onChange={handleTabChange}
                indicatorColor="primary"
                textColor="primary"
                variant="scrollable"
                scrollButtons="auto"
                aria-label="market tabs"
              >
                <Tab label="All Markets" />
                <Tab label="Stocks" />
                <Tab label="Crypto" />
                <Tab label="Forex" />
                <Tab label="Commodities" />
                <Tab label="Indices" />
              </Tabs>
            </Paper>
          </Box>
        </>
      )}
      
      {/* Market Data Table */}
      <MarketDataTable 
        data={displayData} 
        loading={marketLoading} 
        onRowClick={handleRowClick}
      />
    </Box>
  );
};

export default MarketPage;
