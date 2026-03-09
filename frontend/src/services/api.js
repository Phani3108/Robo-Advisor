import axios from 'axios';

const _apiWm = String.fromCharCode(80, 104, 97, 110, 105, 32, 77, 97, 114, 117, 112, 97, 107, 97); void _apiWm;

// Create axios instance with base URL and headers
const api = axios.create({
  baseURL: 'http://localhost:8000',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add a request interceptor to include the auth token in requests
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('authToken');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Add a response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized access (e.g., redirect to login)
      localStorage.removeItem('authToken');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: (username, password) => {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    formData.append('grant_type', 'password');
    
    return api.post('/token', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    });
  },
  
  getProfile: () => api.get('/api/me/'),
};

// Portfolio API
export const portfolioAPI = {
  getPortfolios: () => api.get('/api/portfolios/'),
  createPortfolio: (data) => api.post('/api/portfolios/', data),
  getPortfolioDetails: (portfolioId) => api.get(`/api/portfolios/${portfolioId}/`),
  updatePortfolio: (portfolioId, data) => api.put(`/api/portfolios/${portfolioId}/`, data),
  deletePortfolio: (portfolioId) => api.delete(`/api/portfolios/${portfolioId}/`),
};

// Market Data API
export const marketAPI = {
  getQuote: (symbol) => api.get(`/api/market/quote/${symbol}`),
  getHistoricalData: (symbol, interval = '1d', startDate, endDate) => {
    const params = { interval };
    if (startDate) params.start_date = startDate;
    if (endDate) params.end_date = endDate;
    return api.get(`/api/market/historical/${symbol}`, { params });
  },
  searchSymbols: (query) => api.get('/api/market/search/', { params: { q: query } }),
};

// Trading API
export const tradingAPI = {
  placeOrder: (orderData) => api.post('/api/trade/order/', orderData),
  cancelOrder: (orderId) => api.delete(`/api/trade/order/${orderId}/`),
  getOrderStatus: (orderId) => api.get(`/api/trade/order/${orderId}/`),
  getOpenOrders: () => api.get('/api/trade/orders/'),
  getTradeHistory: (symbol, limit = 50) => 
    api.get('/api/trade/history/', { params: { symbol, limit } }),
};

export default api;
