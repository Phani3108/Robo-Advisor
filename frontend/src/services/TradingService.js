import { tradingAPI } from './api';

class TradingService {
  // Place a new order
  static async placeOrder(orderData) {
    try {
      const response = await tradingAPI.placeOrder(orderData);
      return { success: true, data: response.data };
    } catch (error) {
      console.error('Failed to place order:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to place order' 
      };
    }
  }

  // Cancel an existing order
  static async cancelOrder(orderId) {
    try {
      await tradingAPI.cancelOrder(orderId);
      return { success: true };
    } catch (error) {
      console.error(`Failed to cancel order ${orderId}:`, error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to cancel order' 
      };
    }
  }

  // Get order status
  static async getOrderStatus(orderId) {
    try {
      const response = await tradingAPI.getOrderStatus(orderId);
      return { success: true, data: response.data };
    } catch (error) {
      console.error(`Failed to get status for order ${orderId}:`, error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to get order status' 
      };
    }
  }

  // Get all open orders
  static async getOpenOrders() {
    try {
      const response = await tradingAPI.getOpenOrders();
      return { success: true, data: response.data };
    } catch (error) {
      console.error('Failed to fetch open orders:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to fetch open orders' 
      };
    }
  }

  // Get trade history
  static async getTradeHistory(symbol, limit = 50) {
    try {
      const response = await tradingAPI.getTradeHistory(symbol, limit);
      return { success: true, data: response.data };
    } catch (error) {
      console.error('Failed to fetch trade history:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to fetch trade history' 
      };
    }
  }

  // Get account balance and positions
  static async getAccountInfo() {
    try {
      // This would be implemented based on your actual API
      // For now, returning mock data
      return {
        success: true,
        data: {
          balance: 25000.75,
          buyingPower: 50000.00,
          positions: [
            { symbol: 'AAPL', quantity: 10, avgPrice: 150.25, currentPrice: 185.64 },
            { symbol: 'MSFT', quantity: 5, avgPrice: 320.50, currentPrice: 345.21 },
            { symbol: 'TSLA', quantity: 15, avgPrice: 220.75, currentPrice: 245.78 },
          ],
        },
      };
    } catch (error) {
      console.error('Failed to fetch account info:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to fetch account information' 
      };
    }
  }
}

export default TradingService;
