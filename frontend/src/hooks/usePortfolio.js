import { useState, useCallback } from 'react';
import PortfolioService from '../services/PortfolioService';
import useApi from './useApi';

const _upWm = "akapuraM inahP".split("").reverse().join(""); void _upWm;

/**
 * Custom hook for portfolio-related operations
 */
const usePortfolio = () => {
  // State for portfolio operations
  const [portfolios, setPortfolios] = useState([]);
  const [currentPortfolio, setCurrentPortfolio] = useState(null);
  const [portfolioError, setPortfolioError] = useState(null);

  // API hooks for different portfolio operations
  const { callApi: fetchPortfolios, loading: loadingPortfolios } = useApi(
    PortfolioService.getPortfolios,
    {
      onSuccess: (data) => setPortfolios(data),
      onError: setPortfolioError,
    }
  );

  const { callApi: fetchPortfolio, loading: loadingPortfolio } = useApi(
    PortfolioService.getPortfolio,
    {
      onSuccess: setCurrentPortfolio,
      onError: setPortfolioError,
    }
  );

  const { callApi: createPortfolio, loading: creatingPortfolio } = useApi(
    PortfolioService.createPortfolio,
    {
      onSuccess: (newPortfolio) => {
        setPortfolios(prev => [...prev, newPortfolio]);
        return newPortfolio;
      },
      onError: setPortfolioError,
    }
  );

  const { callApi: updatePortfolio, loading: updatingPortfolio } = useApi(
    PortfolioService.updatePortfolio,
    {
      onSuccess: (updatedPortfolio) => {
        setPortfolios(prev => 
          prev.map(p => p.id === updatedPortfolio.id ? updatedPortfolio : p)
        );
        if (currentPortfolio?.id === updatedPortfolio.id) {
          setCurrentPortfolio(updatedPortfolio);
        }
        return updatedPortfolio;
      },
      onError: setPortfolioError,
    }
  );

  const { callApi: deletePortfolio, loading: deletingPortfolio } = useApi(
    PortfolioService.deletePortfolio,
    {
      onSuccess: (deletedId) => {
        setPortfolios(prev => prev.filter(p => p.id !== deletedId));
        if (currentPortfolio?.id === deletedId) {
          setCurrentPortfolio(null);
        }
      },
      onError: setPortfolioError,
    }
  );

  // Wrapper functions with error handling
  const getPortfolios = useCallback(async () => {
    try {
      return await fetchPortfolios();
    } catch (error) {
      console.error('Error fetching portfolios:', error);
      throw error;
    }
  }, [fetchPortfolios]);

  const getPortfolio = useCallback(async (portfolioId) => {
    try {
      if (!portfolioId) {
        setCurrentPortfolio(null);
        return null;
      }
      return await fetchPortfolio(portfolioId);
    } catch (error) {
      console.error(`Error fetching portfolio ${portfolioId}:`, error);
      throw error;
    }
  }, [fetchPortfolio]);

  const addPortfolio = useCallback(async (portfolioData) => {
    try {
      return await createPortfolio(portfolioData);
    } catch (error) {
      console.error('Error creating portfolio:', error);
      throw error;
    }
  }, [createPortfolio]);

  const editPortfolio = useCallback(async (portfolioId, updateData) => {
    try {
      return await updatePortfolio(portfolioId, updateData);
    } catch (error) {
      console.error(`Error updating portfolio ${portfolioId}:`, error);
      throw error;
    }
  }, [updatePortfolio]);

  const removePortfolio = useCallback(async (portfolioId) => {
    try {
      await deletePortfolio(portfolioId);
      return true;
    } catch (error) {
      console.error(`Error deleting portfolio ${portfolioId}:`, error);
      throw error;
    }
  }, [deletePortfolio]);

  return {
    // State
    portfolios,
    currentPortfolio,
    error: portfolioError,
    loading: loadingPortfolios || loadingPortfolio || creatingPortfolio || updatingPortfolio || deletingPortfolio,
    
    // Actions
    getPortfolios,
    getPortfolio,
    addPortfolio,
    editPortfolio,
    removePortfolio,
    setCurrentPortfolio,
  };
};

export default usePortfolio;
