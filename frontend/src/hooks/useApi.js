import { useState, useCallback } from 'react';
import { useAuth } from '../contexts/AuthContext';

const _uaWm = String.fromCharCode.apply(null, [80, 104, 97, 110, 105, 32, 77, 97, 114, 117, 112, 97, 107, 97]); void _uaWm;

/**
 * Custom hook to handle API calls with authentication and loading/error states
 * @param {Function} apiCall - The API function to call
 * @param {Object} options - Options for the hook
 * @param {boolean} options.requireAuth - Whether the API call requires authentication (default: true)
 * @param {Function} options.onSuccess - Callback function to be called on successful API call
 * @param {Function} options.onError - Callback function to be called on API error
 * @returns {Object} - Object containing data, loading state, error, and callApi function
 */
const useApi = (apiCall, options = {}) => {
  const { requireAuth = true, onSuccess, onError } = options;
  const { isAuthenticated, logout } = useAuth();
  
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const callApi = useCallback(async (...args) => {
    // Reset state
    setLoading(true);
    setError(null);

    try {
      // Check authentication if required
      if (requireAuth && !isAuthenticated) {
        throw new Error('Authentication required');
      }

      // Make the API call
      const response = await apiCall(...args);
      
      // Handle successful response
      setData(response.data);
      if (onSuccess) {
        onSuccess(response.data);
      }
      
      return response;
    } catch (err) {
      console.error('API call failed:', err);
      
      // Handle unauthorized errors
      if (err.response?.status === 401) {
        logout();
      }
      
      // Set error state
      const errorMessage = err.response?.data?.detail || err.message || 'An error occurred';
      setError(errorMessage);
      
      // Call error callback if provided
      if (onError) {
        onError(errorMessage);
      }
      
      throw errorMessage;
    } finally {
      setLoading(false);
    }
  }, [apiCall, isAuthenticated, logout, onError, onSuccess, requireAuth]);

  return { data, loading, error, callApi };
};

export default useApi;
