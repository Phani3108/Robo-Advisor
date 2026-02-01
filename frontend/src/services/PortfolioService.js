import { portfolioAPI } from './api';

class PortfolioService {
  // Get all portfolios for the current user
  static async getPortfolios() {
    try {
      const response = await portfolioAPI.getPortfolios();
      return { success: true, data: response.data };
    } catch (error) {
      console.error('Failed to fetch portfolios:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to fetch portfolios' 
      };
    }
  }

  // Get details for a specific portfolio
  static async getPortfolio(portfolioId) {
    try {
      const response = await portfolioAPI.getPortfolioDetails(portfolioId);
      return { success: true, data: response.data };
    } catch (error) {
      console.error(`Failed to fetch portfolio ${portfolioId}:`, error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to fetch portfolio details' 
      };
    }
  }

  // Create a new portfolio
  static async createPortfolio(portfolioData) {
    try {
      const response = await portfolioAPI.createPortfolio(portfolioData);
      return { success: true, data: response.data };
    } catch (error) {
      console.error('Failed to create portfolio:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to create portfolio' 
      };
    }
  }

  // Update an existing portfolio
  static async updatePortfolio(portfolioId, updateData) {
    try {
      const response = await portfolioAPI.updatePortfolio(portfolioId, updateData);
      return { success: true, data: response.data };
    } catch (error) {
      console.error(`Failed to update portfolio ${portfolioId}:`, error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to update portfolio' 
      };
    }
  }

  // Delete a portfolio
  static async deletePortfolio(portfolioId) {
    try {
      await portfolioAPI.deletePortfolio(portfolioId);
      return { success: true };
    } catch (error) {
      console.error(`Failed to delete portfolio ${portfolioId}:`, error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to delete portfolio' 
      };
    }
  }

  // Get portfolio performance data
  static async getPortfolioPerformance(portfolioId, timeframe = '1y') {
    try {
      // This would be implemented based on your actual API
      const response = await portfolioAPI.getPortfolioPerformance(portfolioId, { timeframe });
      return { success: true, data: response.data };
    } catch (error) {
      console.error(`Failed to fetch performance for portfolio ${portfolioId}:`, error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to fetch portfolio performance' 
      };
    }
  }
}

export default PortfolioService;
