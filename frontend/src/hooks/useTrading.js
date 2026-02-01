import { useState, useCallback } from 'react';
import TradingService from '../services/TradingService';
import useApi from './useApi';

/**
 * Custom hook for trading operations
 */
const useTrading = () => {
  // State for trading operations
  const [orders, setOrders] = useState([]);
  const [orderHistory, setOrderHistory] = useState([]);
  const [accountInfo, setAccountInfo] = useState(null);
  const [error, setError] = useState(null);

  // API hooks for different trading operations
  const { callApi: placeNewOrder, loading: placingOrder } = useApi(
    TradingService.placeOrder,
    {
      onSuccess: (newOrder) => {
        // Add the new order to the orders list
        setOrders(prev => [newOrder, ...prev]);
        return newOrder;
      },
      onError: setError,
    }
  );

  const { callApi: cancelExistingOrder, loading: cancellingOrder } = useApi(
    TradingService.cancelOrder,
    {
      onSuccess: (orderId) => {
        // Remove the cancelled order from the orders list
        setOrders(prev => prev.filter(order => order.id !== orderId));
        return orderId;
      },
      onError: setError,
    }
  );

  const { callApi: fetchOrderStatus, loading: loadingOrderStatus } = useApi(
    TradingService.getOrderStatus,
    {
      onError: setError,
    }
  );

  const { callApi: fetchOpenOrders, loading: loadingOpenOrders } = useApi(
    TradingService.getOpenOrders,
    {
      onSuccess: setOrders,
      onError: setError,
    }
  );

  const { callApi: fetchTradeHistory, loading: loadingTradeHistory } = useApi(
    TradingService.getTradeHistory,
    {
      onSuccess: setOrderHistory,
      onError: setError,
    }
  );

  const { callApi: fetchAccountInfo, loading: loadingAccountInfo } = useApi(
    TradingService.getAccountInfo,
    {
      onSuccess: setAccountInfo,
      onError: setError,
    }
  );

  // Wrapper functions with error handling
  const placeOrder = useCallback(async (orderData) => {
    try {
      return await placeNewOrder(orderData);
    } catch (err) {
      console.error('Error placing order:', err);
      throw err;
    }
  }, [placeNewOrder]);

  const cancelOrder = useCallback(async (orderId) => {
    try {
      return await cancelExistingOrder(orderId);
    } catch (err) {
      console.error(`Error cancelling order ${orderId}:`, err);
      throw err;
    }
  }, [cancelExistingOrder]);

  const getOrderStatus = useCallback(async (orderId) => {
    try {
      return await fetchOrderStatus(orderId);
    } catch (err) {
      console.error(`Error fetching status for order ${orderId}:`, err);
      throw err;
    }
  }, [fetchOrderStatus]);

  const getOpenOrders = useCallback(async () => {
    try {
      return await fetchOpenOrders();
    } catch (err) {
      console.error('Error fetching open orders:', err);
      throw err;
    }
  }, [fetchOpenOrders]);

  const getTradeHistory = useCallback(async (symbol, limit = 50) => {
    try {
      return await fetchTradeHistory(symbol, limit);
    } catch (err) {
      console.error('Error fetching trade history:', err);
      throw err;
    }
  }, [fetchTradeHistory]);

  const getAccountInformation = useCallback(async () => {
    try {
      return await fetchAccountInfo();
    } catch (err) {
      console.error('Error fetching account information:', err);
      throw err;
    }
  }, [fetchAccountInfo]);

  return {
    // State
    orders,
    orderHistory,
    accountInfo,
    error,
    loading: placingOrder || cancellingOrder || loadingOrderStatus || 
             loadingOpenOrders || loadingTradeHistory || loadingAccountInfo,
    
    // Actions
    placeOrder,
    cancelOrder,
    getOrderStatus,
    getOpenOrders,
    getTradeHistory,
    getAccountInfo: getAccountInformation,
  };
};

export default useTrading;
