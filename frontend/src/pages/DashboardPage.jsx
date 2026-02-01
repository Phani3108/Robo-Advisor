import React, { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Box,
  Grid,
  Paper,
  Typography,
  CircularProgress,
  Alert,
  Card,
  CardContent,
  Divider,
} from '@mui/material';
import {
  AccountBalance as BalanceIcon,
  ShowChart as ChartIcon,
  TrendingUp as TrendIcon,
  Assessment as AnalysisIcon,
} from '@mui/icons-material';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';

// Register ChartJS components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

// Mock data for the dashboard
const dashboardData = {
  portfolioValue: 12543.67,
  dailyChange: 245.32,
  dailyChangePercent: 1.99,
  totalGain: 2543.67,
  totalGainPercent: 25.43,
  cashBalance: 3250.00,
  positions: [
    { symbol: 'BTC', name: 'Bitcoin', value: 4500.00, change: 2.5 },
    { symbol: 'ETH', name: 'Ethereum', value: 2800.00, change: -1.2 },
    { symbol: 'AAPL', name: 'Apple Inc.', value: 3200.00, change: 0.8 },
  ],
  performanceData: {
    labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
    datasets: [
      {
        label: 'Portfolio Value',
        data: [10000, 10500, 11000, 11500, 12000, 12543.67],
        borderColor: 'rgb(75, 192, 192)',
        tension: 0.4,
      },
    ],
  },
};

const StatCard = ({ title, value, change, icon: Icon, color = 'primary' }) => (
  <Card sx={{ height: '100%' }}>
    <CardContent>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
        <Typography color="textSecondary" variant="body2" component="p">
          {title}
        </Typography>
        <Icon color={color} />
      </Box>
      <Typography variant="h5" component="div" gutterBottom>
        {value}
      </Typography>
      {change !== undefined && (
        <Box display="flex" alignItems="center">
          <Typography
            variant="body2"
            color={change >= 0 ? 'success.main' : 'error.main'}
            sx={{ display: 'flex', alignItems: 'center' }}
          >
            {change >= 0 ? '▲' : '▼'} {Math.abs(change)}%
          </Typography>
          <Typography variant="caption" color="textSecondary" sx={{ ml: 1 }}>
            vs last period
          </Typography>
        </Box>
      )}
    </CardContent>
  </Card>
);

const DashboardPage = () => {
  // In a real app, you would fetch this data from your API
  const { data, isLoading, error } = useQuery(['dashboardData'], async () => {
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 1000));
    return dashboardData;
  }); 

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="60vh">
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Alert severity="error" sx={{ mt: 2 }}>
        Error loading dashboard data. Please try again later.
      </Alert>
    );
  }

  const chartOptions = {
    responsive: true,
    plugins: {
      legend: {
        position: 'top',
      },
    },
    scales: {
      y: {
        beginAtZero: false,
      },
    },
  };

  return (
    <Box sx={{ flexGrow: 1 }}>
      <Typography variant="h4" gutterBottom>
        Dashboard
      </Typography>
      
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} md={3}>
          <StatCard
            title="Portfolio Value"
            value={`$${data.portfolioValue.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
            change={data.dailyChangePercent}
            icon={BalanceIcon}
          />
        </Grid>
        <Grid item xs={12} md={3}>
          <StatCard
            title="Today's Change"
            value={`${data.dailyChange >= 0 ? '+' : ''}${data.dailyChange.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
            change={data.dailyChangePercent}
            icon={TrendIcon}
            color={data.dailyChange >= 0 ? 'success' : 'error'}
          />
        </Grid>
        <Grid item xs={12} md={3}>
          <StatCard
            title="Total Gain/Loss"
            value={`$${data.totalGain.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
            change={data.totalGainPercent}
            icon={AnalysisIcon}
            color={data.totalGain >= 0 ? 'success' : 'error'}
          />
        </Grid>
        <Grid item xs={12} md={3}>
          <StatCard
            title="Available Cash"
            value={`$${data.cashBalance.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
            icon={ChartIcon}
          />
        </Grid>
      </Grid>

      <Grid container spacing={3}>
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 3, mb: 3 }}>
            <Typography variant="h6" gutterBottom>
              Portfolio Performance
            </Typography>
            <Box sx={{ height: 350, mt: 2 }}>
              <Line data={data.performanceData} options={chartOptions} />
            </Box>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3, mb: 3 }}>
            <Typography variant="h6" gutterBottom>
              Top Holdings
            </Typography>
            <Box sx={{ mt: 2 }}>
              {data.positions.map((position, index) => (
                <Box key={position.symbol} sx={{ mb: 2 }}>
                  <Box display="flex" justifyContent="space-between" alignItems="center">
                    <Box>
                      <Typography variant="subtitle1">{position.name}</Typography>
                      <Typography variant="body2" color="textSecondary">
                        {position.symbol}
                      </Typography>
                    </Box>
                    <Box textAlign="right">
                      <Typography variant="subtitle1">
                        ${position.value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                      </Typography>
                      <Typography
                        variant="body2"
                        color={position.change >= 0 ? 'success.main' : 'error.main'}
                      >
                        {position.change >= 0 ? '+' : ''}{position.change}%
                      </Typography>
                    </Box>
                  </Box>
                  {index < data.positions.length - 1 && <Divider sx={{ my: 1.5 }} />}
                </Box>
              ))}
            </Box>
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
};

export default DashboardPage;
