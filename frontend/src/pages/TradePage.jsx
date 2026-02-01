import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  Grid,
  TextField,
  Button,
  MenuItem,
  Divider,
  Card,
  CardContent,
  CardHeader,
  CardActions,
  Tabs,
  Tab,
  CircularProgress,
  Alert,
  FormControl,
  InputLabel,
  Select,
  FormHelperText,
  useTheme,
  alpha,
  IconButton,
  Tooltip,
} from '@mui/material';
import {
  Search as SearchIcon,
  ArrowUpward as BuyIcon,
  ArrowDownward as SellIcon,
  Info as InfoIcon,
  SwapHoriz as ConvertIcon,
  History as HistoryIcon,
  Star as WatchlistIcon,
} from '@mui/icons-material';
import { useFormik } from 'formik';
import * as Yup from 'yup';
import { useTrading } from '../hooks/useTrading';
import { useMarketData } from '../hooks/useMarketData';
import { formatCurrency, formatPercentage } from '../utils/formatters';

// Tab panel component
function TabPanel(props) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`simple-tabpanel-${index}`}
      aria-labelledby={`simple-tab-${index}`}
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

// Order form component
const OrderForm = ({ symbol, onExecute, loading }) => {
  const [orderType, setOrderType] = useState('market');
  const [side, setSide] = useState('buy');
  
  const formik = useFormik({
    initialValues: {
      symbol: symbol || '',
      quantity: '',
      limitPrice: '',
      timeInForce: 'gtc',
    },
    validationSchema: Yup.object({
      symbol: Yup.string().required('Symbol is required'),
      quantity: Yup.number()
        .required('Quantity is required')
        .positive('Quantity must be positive')
        .typeError('Must be a number'),
      limitPrice: Yup.number()
        .when('orderType', {
          is: 'limit',
          then: Yup.number()
            .required('Limit price is required for limit orders')
            .positive('Price must be positive')
            .typeError('Must be a number'),
        }),
    }),
    onSubmit: (values) => {
      const orderData = {
        symbol: values.symbol.toUpperCase(),
        qty: parseFloat(values.quantity),
        side: side,
        type: orderType,
        time_in_force: values.timeInForce,
      };
      
      if (orderType === 'limit') {
        orderData.limit_price = parseFloat(values.limitPrice);
      }
      
      onExecute(orderData);
    },
  });

  // Update symbol in form when prop changes
  useEffect(() => {
    if (symbol) {
      formik.setFieldValue('symbol', symbol);
    }
  }, [symbol]);

  return (
    <form onSubmit={formik.handleSubmit}>
      <Grid container spacing={2}>
        <Grid item xs={12}>
          <FormControl fullWidth margin="normal">
            <InputLabel id="order-side-label">Order Type</InputLabel>
            <Select
              labelId="order-side-label"
              id="order-side"
              value={side}
              label="Order Type"
              onChange={(e) => setSide(e.target.value)}
              startAdornment={
                side === 'buy' ? (
                  <BuyIcon color="success" sx={{ mr: 1 }} />
                ) : (
                  <SellIcon color="error" sx={{ mr: 1 }} />
                )
              }
              sx={{
                '& .MuiSelect-select': {
                  display: 'flex',
                  alignItems: 'center',
                },
              }}
            >
              <MenuItem value="buy">
                <BuyIcon color="success" sx={{ mr: 1 }} />
                Buy
              </MenuItem>
              <MenuItem value="sell">
                <SellIcon color="error" sx={{ mr: 1 }} />
                Sell
              </MenuItem>
            </Select>
          </FormControl>
        </Grid>
        
        <Grid item xs={12}>
          <TextField
            fullWidth
            id="symbol"
            name="symbol"
            label="Symbol"
            value={formik.values.symbol}
            onChange={formik.handleChange}
            onBlur={formik.handleBlur}
            error={formik.touched.symbol && Boolean(formik.errors.symbol)}
            helperText={formik.touched.symbol && formik.errors.symbol}
            margin="normal"
            InputProps={{
              endAdornment: (
                <IconButton edge="end">
                  <SearchIcon />
                </IconButton>
              ),
            }}
          />
        </Grid>
        
        <Grid item xs={12}>
          <FormControl fullWidth margin="normal">
            <InputLabel id="order-type-label">Order Type</InputLabel>
            <Select
              labelId="order-type-label"
              id="orderType"
              value={orderType}
              label="Order Type"
              onChange={(e) => setOrderType(e.target.value)}
            >
              <MenuItem value="market">Market</MenuItem>
              <MenuItem value="limit">Limit</MenuItem>
              <MenuItem value="stop">Stop</MenuItem>
              <MenuItem value="stop_limit">Stop Limit</MenuItem>
            </Select>
          </FormControl>
        </Grid>
        
        <Grid item xs={12}>
          <TextField
            fullWidth
            id="quantity"
            name="quantity"
            label="Quantity"
            type="number"
            value={formik.values.quantity}
            onChange={formik.handleChange}
            onBlur={formik.handleBlur}
            error={formik.touched.quantity && Boolean(formik.errors.quantity)}
            helperText={formik.touched.quantity && formik.errors.quantity}
            margin="normal"
          />
        </Grid>
        
        {orderType === 'limit' || orderType === 'stop_limit' ? (
          <Grid item xs={12}>
            <TextField
              fullWidth
              id="limitPrice"
              name="limitPrice"
              label={
                orderType === 'limit' ? 'Limit Price' : 'Stop Limit Price'
              }
              type="number"
              value={formik.values.limitPrice}
              onChange={formik.handleChange}
              onBlur={formik.handleBlur}
              error={
                formik.touched.limitPrice && Boolean(formik.errors.limitPrice)
              }
              helperText={
                formik.touched.limitPrice && formik.errors.limitPrice
              }
              margin="normal"
            />
          </Grid>
        ) : null}
        
        <Grid item xs={12}>
          <FormControl fullWidth margin="normal">
            <InputLabel id="time-in-force-label">Time in Force</InputLabel>
            <Select
              labelId="time-in-force-label"
              id="timeInForce"
              name="timeInForce"
              value={formik.values.timeInForce}
              onChange={formik.handleChange}
              onBlur={formik.handleBlur}
              label="Time in Force"
            >
              <MenuItem value="day">Day</MenuItem>
              <MenuItem value="gtc">Good Till Canceled</MenuItem>
              <MenuItem value="opg">At Market Open</MenuItem>
              <MenuItem value="cls">At Market Close</MenuItem>
              <MenuItem value="ioc">Immediate or Cancel</MenuItem>
              <MenuItem value="fok">Fill or Kill</MenuItem>
            </Select>
            <FormHelperText>
              {formik.values.timeInForce === 'day' && 'Order expires at market close'}
              {formik.values.timeInForce === 'gtc' && 'Order remains open until filled or canceled'}
              {formik.values.timeInForce === 'opg' && 'Order executes at market open'}
              {formik.values.timeInForce === 'cls' && 'Order executes at market close'}
              {formik.values.timeInForce === 'ioc' && 'Fills all or part of the order immediately, cancels the rest'}
              {formik.values.timeInForce === 'fok' && 'Fills the entire order immediately or cancels it'}
            </FormHelperText>
          </FormControl>
        </Grid>
        
        <Grid item xs={12}>
          <Button
            fullWidth
            variant="contained"
            color={side === 'buy' ? 'success' : 'error'}
            size="large"
            type="submit"
            disabled={loading}
            startIcon={
              loading ? (
                <CircularProgress size={20} color="inherit" />
              ) : side === 'buy' ? (
                <BuyIcon />
              ) : (
                <SellIcon />
              )
            }
            sx={{ mt: 2, py: 1.5 }}
          >
            {side === 'buy' ? 'Buy' : 'Sell'} {formik.values.symbol || 'Stock'}
          </Button>
        </Grid>
      </Grid>
    </form>
  );
};

// Main Trade Page Component
const TradePage = () => {
  const theme = useTheme();
  const [tabValue, setTabValue] = useState(0);
  const [selectedSymbol, setSelectedSymbol] = useState('');
  
  // Use our custom hooks
  const { 
    placeOrder, 
    cancelOrder, 
    getOrderStatus, 
    getOpenOrders, 
    getTradeHistory,
    getAccountInfo,
    orders,
    orderHistory,
    accountInfo,
    loading,
    error
  } = useTrading();
  
  const { 
    getQuote, 
    getHistoricalData, 
    searchSymbols, 
    quote, 
    historicalData,
    searchResults,
    clearSearch,
    loading: marketDataLoading
  } = useMarketData();
  
  // Handle tab change
  const handleTabChange = (event, newValue) => {
    setTabValue(newValue);
  };
  
  // Handle order execution
  const handleExecuteOrder = async (orderData) => {
    try {
      const result = await placeOrder(orderData);
      if (result.success) {
        // Refresh orders and account info
        await Promise.all([
          getOpenOrders(),
          getAccountInfo(),
          getTradeHistory()
        ]);
      }
      return result;
    } catch (error) {
      console.error('Error executing order:', error);
      throw error;
    }
  };
  
  // Handle symbol selection from search
  const handleSymbolSelect = (symbol) => {
    setSelectedSymbol(symbol);
    getQuote(symbol);
    getHistoricalData(symbol, '1d');
    clearSearch();
  };
  
  // Mock data for demonstration
  const mockOrders = [
    {
      id: 'order-1',
      symbol: 'AAPL',
      qty: 10,
      filled_qty: 0,
      type: 'limit',
      side: 'buy',
      time_in_force: 'gtc',
      limit_price: 175.50,
      status: 'open',
      created_at: '2023-06-10T10:30:00Z',
    },
    {
      id: 'order-2',
      symbol: 'MSFT',
      qty: 5,
      filled_qty: 5,
      type: 'market',
      side: 'sell',
      time_in_force: 'day',
      filled_avg_price: 345.25,
      status: 'filled',
      created_at: '2023-06-09T14:22:15Z',
      filled_at: '2023-06-09T14:22:16Z',
    },
  ];
  
  const mockAccountInfo = {
    buying_power: 25000.75,
    cash: 15000.50,
    portfolio_value: 50000.25,
    equity: 50000.25,
    positions: [
      { symbol: 'AAPL', qty: 10, market_value: 1856.40, avg_entry_price: 175.50 },
      { symbol: 'MSFT', qty: 5, market_value: 1726.05, avg_entry_price: 340.25 },
      { symbol: 'TSLA', qty: 15, market_value: 3686.70, avg_entry_price: 245.78 },
    ],
  };
  
  const displayOrders = orders.length > 0 ? orders : mockOrders;
  const displayAccountInfo = accountInfo || mockAccountInfo;

  return (
    <Box sx={{ flexGrow: 1 }}>
      <Typography variant="h4" gutterBottom>
        Trade
      </Typography>
      
      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}
      
      <Grid container spacing={3}>
        {/* Left Column: Order Form and Account Info */}
        <Grid item xs={12} md={4}>
          <Paper sx={{ mb: 3, overflow: 'hidden' }}>
            <Tabs
              value={tabValue}
              onChange={handleTabChange}
              variant="fullWidth"
              indicatorColor="primary"
              textColor="primary"
            >
              <Tab label="Trade" />
              <Tab label="Convert" />
            </Tabs>
            
            <TabPanel value={tabValue} index={0}>
              <OrderForm 
                symbol={selectedSymbol}
                onExecute={handleExecuteOrder}
                loading={loading}
              />
            </TabPanel>
            
            <TabPanel value={tabValue} index={1}>
              <Box p={3} textAlign="center">
                <ConvertIcon color="action" sx={{ fontSize: 48, mb: 2, opacity: 0.5 }} />
                <Typography variant="h6" gutterBottom>
                  Convert Between Assets
                </Typography>
                <Typography variant="body2" color="textSecondary" paragraph>
                  Convert between different cryptocurrencies and fiat currencies.
                </Typography>
                <Button 
                  variant="outlined" 
                  color="primary"
                  disabled
                >
                  Coming Soon
                </Button>
              </Box>
            </TabPanel>
          </Paper>
          
          <Card>
            <CardHeader 
              title="Account Summary"
              action={
                <Tooltip title="Account details and balance">
                  <InfoIcon color="action" />
                </Tooltip>
              }
            />
            <Divider />
            <CardContent>
              <Box mb={2}>
                <Typography variant="body2" color="textSecondary">
                  Buying Power
                </Typography>
                <Typography variant="h6">
                  {formatCurrency(displayAccountInfo.buying_power)}
                </Typography>
              </Box>
              
              <Box mb={2}>
                <Typography variant="body2" color="textSecondary">
                  Cash
                </Typography>
                <Typography variant="h6">
                  {formatCurrency(displayAccountInfo.cash)}
                </Typography>
              </Box>
              
              <Box>
                <Typography variant="body2" color="textSecondary">
                  Portfolio Value
                </Typography>
                <Typography variant="h6">
                  {formatCurrency(displayAccountInfo.portfolio_value)}
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        
        {/* Right Column: Order Book, Open Orders, and Positions */}
        <Grid item xs={12} md={8}>
          <Paper sx={{ mb: 3 }}>
            <Tabs
              value={tabValue}
              onChange={handleTabChange}
              variant="scrollable"
              scrollButtons="auto"
              indicatorColor="primary"
              textColor="primary"
              sx={{ borderBottom: 1, borderColor: 'divider' }}
            >
              <Tab label="Open Orders" icon={<HistoryIcon />} iconPosition="start" />
              <Tab label="Positions" icon={<ShowChartIcon />} iconPosition="start" />
              <Tab label="Order History" icon={<HistoryIcon />} iconPosition="start" />
              <Tab label="Watchlist" icon={<WatchlistIcon />} iconPosition="start" />
            </Tabs>
            
            <TabPanel value={tabValue} index={0}>
              {loading ? (
                <Box display="flex" justifyContent="center" p={3}>
                  <CircularProgress />
                </Box>
              ) : displayOrders.length > 0 ? (
                <Box>
                  {displayOrders.map((order) => (
                    <Box key={order.id} p={2} sx={{
                      borderBottom: 1,
                      borderColor: 'divider',
                      '&:last-child': { borderBottom: 'none' },
                    }}>
                      <Box display="flex" justifyContent="space-between" alignItems="center" mb={1}>
                        <Typography variant="subtitle1">
                          {order.side === 'buy' ? 'Buy' : 'Sell'} {order.symbol}
                        </Typography>
                        <Box>
                          <Chip 
                            label={order.status}
                            size="small"
                            color={
                              order.status === 'filled' ? 'success' : 
                              order.status === 'canceled' ? 'error' : 'default'
                            }
                            sx={{ ml: 1 }}
                          />
                        </Box>
                      </Box>
                      <Box display="flex" justifyContent="space-between">
                        <Typography variant="body2" color="textSecondary">
                          Qty: {order.qty}
                        </Typography>
                        {order.type === 'limit' && (
                          <Typography variant="body2" color="textSecondary">
                            Limit: {formatCurrency(order.limit_price)}
                          </Typography>
                        )}
                        <Typography variant="body2" color="textSecondary">
                          {order.time_in_force.toUpperCase()}
                        </Typography>
                      </Box>
                      <Box display="flex" justifyContent="flex-end" mt={1}>
                        <Button 
                          size="small" 
                          color="error" 
                          variant="outlined"
                          onClick={() => cancelOrder(order.id)}
                          disabled={!['open', 'partially_filled'].includes(order.status)}
                        >
                          Cancel
                        </Button>
                      </Box>
                    </Box>
                  ))}
                </Box>
              ) : (
                <Box p={3} textAlign="center">
                  <Typography color="textSecondary">
                    No open orders
                  </Typography>
                </Box>
              )}
            </TabPanel>
            
            <TabPanel value={tabValue} index={1}>
              {loading ? (
                <Box display="flex" justifyContent="center" p={3}>
                  <CircularProgress />
                </Box>
              ) : displayAccountInfo.positions && displayAccountInfo.positions.length > 0 ? (
                <Box>
                  {displayAccountInfo.positions.map((position) => {
                    const profit = position.market_value - (position.avg_entry_price * (position.qty || 0));
                    const profitPercent = (profit / (position.avg_entry_price * (position.qty || 1))) * 100;
                    const isProfit = profit >= 0;
                    
                    return (
                      <Box 
                        key={position.symbol} 
                        p={2} 
                        sx={{
                          borderBottom: 1,
                          borderColor: 'divider',
                          '&:last-child': { borderBottom: 'none' },
                          '&:hover': {
                            backgroundColor: alpha(theme.palette.primary.main, 0.04),
                            cursor: 'pointer',
                          },
                        }}
                        onClick={() => setSelectedSymbol(position.symbol)}
                      >
                        <Box display="flex" justifyContent="space-between" alignItems="center" mb={1}>
                          <Typography variant="subtitle1">
                            {position.symbol}
                          </Typography>
                          <Box display="flex" alignItems="center">
                            <Typography variant="body1" fontWeight="medium">
                              {formatCurrency(position.market_value)}
                            </Typography>
                            <Typography 
                                      variant="body2" 
                                      color={isProfit ? 'success.main' : 'error.main'}
                                      ml={1}
                                    >
                                      {isProfit ? '+' : ''}{formatCurrency(profit)} ({isProfit ? '+' : ''}{profitPercent.toFixed(2)}%)
                                    </Typography>
                          </Box>
                        </Box>
                        <Box display="flex" justifyContent="space-between">
                          <Typography variant="body2" color="textSecondary">
                            {position.qty} shares @ {formatCurrency(position.avg_entry_price)}
                          </Typography>
                          <Box>
                            <Button 
                              size="small" 
                              color={isProfit ? 'success' : 'error'}
                              variant="outlined"
                              onClick={(e) => {
                                e.stopPropagation();
                                setSelectedSymbol(position.symbol);
                                setTabValue(0);
                              }}
                            >
                              {isProfit ? 'Take Profit' : 'Sell'}
                            </Button>
                          </Box>
                        </Box>
                      </Box>
                    );
                  })}
                </Box>
              ) : (
                <Box p={3} textAlign="center">
                  <Typography color="textSecondary">
                    No positions
                  </Typography>
                </Box>
              )}
            </TabPanel>
            
            <TabPanel value={tabValue} index={2}>
              <Box p={3} textAlign="center">
                <HistoryIcon color="action" sx={{ fontSize: 48, mb: 2, opacity: 0.5 }} />
                <Typography variant="h6" gutterBottom>
                  Order History
                </Typography>
                <Typography variant="body2" color="textSecondary" paragraph>
                  View your past orders and executions.
                </Typography>
                <Button 
                  variant="outlined" 
                  color="primary"
                  disabled
                >
                  Coming Soon
                </Button>
              </Box>
            </TabPanel>
            
            <TabPanel value={tabValue} index={3}>
              <Box p={3} textAlign="center">
                <WatchlistIcon color="action" sx={{ fontSize: 48, mb: 2, opacity: 0.5 }} />
                <Typography variant="h6" gutterBottom>
                  Watchlist
                </Typography>
                <Typography variant="body2" color="textSecondary" paragraph>
                  Track your favorite stocks and cryptocurrencies.
                </Typography>
                <Button 
                  variant="outlined" 
                  color="primary"
                  disabled
                >
                  Coming Soon
                </Button>
              </Box>
            </TabPanel>
          </Paper>
          
          {selectedSymbol && (
            <Paper sx={{ p: 3, mb: 3 }}>
              <Typography variant="h6" gutterBottom>
                {selectedSymbol} Overview
              </Typography>
              {quote ? (
                <Grid container spacing={2}>
                  <Grid item xs={6} sm={3}>
                    <Typography variant="body2" color="textSecondary">
                      Price
                    </Typography>
                    <Typography variant="h5">
                      {formatCurrency(quote.price)}
                    </Typography>
                  </Grid>
                  <Grid item xs={6} sm={3}>
                    <Typography variant="body2" color="textSecondary">
                      Change
                    </Typography>
                    <Typography 
                      variant="h5" 
                      color={quote.change >= 0 ? 'success.main' : 'error.main'}
                    >
                      {quote.change >= 0 ? '+' : ''}{quote.change} ({quote.changePercent}%)
                    </Typography>
                  </Grid>
                  <Grid item xs={6} sm={3}>
                    <Typography variant="body2" color="textSecondary">
                      High
                    </Typography>
                    <Typography variant="h6">
                      {formatCurrency(quote.high)}
                    </Typography>
                  </Grid>
                  <Grid item xs={6} sm={3}>
                    <Typography variant="body2" color="textSecondary">
                      Low
                    </Typography>
                    <Typography variant="h6">
                      {formatCurrency(quote.low)}
                    </Typography>
                  </Grid>
                </Grid>
              ) : (
                <Box display="flex" justifyContent="center" p={2}>
                  <CircularProgress size={24} />
                </Box>
              )}
              
              {historicalData && (
                <Box mt={3} height={200}>
                  <Typography variant="body2" color="textSecondary" gutterBottom>
                    Last 30 Days
                  </Typography>
                  <Line 
                    data={{
                      labels: historicalData.labels,
                      datasets: [{
                        label: `${selectedSymbol} Price`,
                        data: historicalData.prices,
                        borderColor: theme.palette.primary.main,
                        backgroundColor: alpha(theme.palette.primary.main, 0.1),
                        fill: true,
                        tension: 0.4,
                      }]
                    }}
                    options={{
                      responsive: true,
                      maintainAspectRatio: false,
                      plugins: {
                        legend: { display: false },
                        tooltip: {
                          mode: 'index',
                          intersect: false,
                        }
                      },
                      scales: {
                        x: { display: false },
                        y: { 
                          display: false,
                          beginAtZero: false,
                        },
                      },
                      elements: {
                        point: { radius: 0 },
                      },
                    }}
                  />
                </Box>
              )}
            </Paper>
          )}
        </Grid>
      </Grid>
    </Box>
  );
};

export default TradePage;
