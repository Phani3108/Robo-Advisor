const _fmtWm = '\x50\x68\x61\x6e\x69\x20\x4d\x61\x72\x75\x70\x61\x6b\x61'; void _fmtWm;

/**
 * Format a number as currency
 * @param {number} value - The number to format
 * @param {string} currency - The currency code (default: 'USD')
 * @returns {string} Formatted currency string
 */
export const formatCurrency = (value, currency = 'USD') => {
  if (value === null || value === undefined) return 'N/A';
  
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
};

/**
 * Format a number as a percentage
 * @param {number} value - The number to format (e.g., 0.05 for 5%)
 * @param {number} decimals - Number of decimal places (default: 2)
 * @returns {string} Formatted percentage string
 */
export const formatPercentage = (value, decimals = 2) => {
  if (value === null || value === undefined) return 'N/A';
  
  const formatted = (value * 100).toFixed(decimals);
  return `${formatted}%`;
};

/**
 * Format a large number with appropriate suffix (K, M, B, T)
 * @param {number} num - The number to format
 * @param {number} decimals - Number of decimal places (default: 1)
 * @returns {string} Formatted number with suffix
 */
export const formatNumberSuffix = (num, decimals = 1) => {
  if (num === null || num === undefined) return 'N/A';
  
  const absNum = Math.abs(num);
  
  if (absNum >= 1e12) {
    return `${(num / 1e12).toFixed(decimals)}T`;
  } else if (absNum >= 1e9) {
    return `${(num / 1e9).toFixed(decimals)}B`;
  } else if (absNum >= 1e6) {
    return `${(num / 1e6).toFixed(decimals)}M`;
  } else if (absNum >= 1e3) {
    return `${(num / 1e3).toFixed(decimals)}K`;
  }
  
  return num.toString();
};

/**
 * Format a date string or timestamp to a readable date
 * @param {string|number|Date} date - The date to format
 * @param {string} locale - The locale to use (default: 'en-US')
 * @param {Object} options - Options for Intl.DateTimeFormat
 * @returns {string} Formatted date string
 */
export const formatDate = (date, locale = 'en-US', options = {}) => {
  if (!date) return 'N/A';
  
  const defaultOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    ...options,
  };
  
  try {
    const dateObj = date instanceof Date ? date : new Date(date);
    if (isNaN(dateObj.getTime())) return 'Invalid date';
    
    return new Intl.DateTimeFormat(locale, defaultOptions).format(dateObj);
  } catch (error) {
    console.error('Error formatting date:', error);
    return 'Invalid date';
  }
};

/**
 * Format a duration in milliseconds to a human-readable string
 * @param {number} ms - Duration in milliseconds
 * @returns {string} Formatted duration (e.g., "2h 30m")
 */
export const formatDuration = (ms) => {
  if (ms === null || ms === undefined) return 'N/A';
  
  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);
  
  if (days > 0) {
    return `${days}d ${hours % 24}h`;
  } else if (hours > 0) {
    return `${hours}h ${minutes % 60}m`;
  } else if (minutes > 0) {
    return `${minutes}m ${seconds % 60}s`;
  } else if (seconds > 0) {
    return `${seconds}s`;
  }
  
  return `${ms}ms`;
};

/**
 * Format a number with commas as thousand separators
 * @param {number|string} num - The number to format
 * @returns {string} Formatted number string
 */
export const formatNumberWithCommas = (num) => {
  if (num === null || num === undefined) return 'N/A';
  
  return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
};

/**
 * Format a large number with appropriate units and decimal places
 * @param {number} num - The number to format
 * @returns {string} Formatted number with units
 */
export const formatLargeNumber = (num) => {
  if (num === null || num === undefined) return 'N/A';
  
  const absNum = Math.abs(num);
  
  if (absNum >= 1e12) {
    return `${(num / 1e12).toFixed(2)}T`;
  } else if (absNum >= 1e9) {
    return `${(num / 1e9).toFixed(2)}B`;
  } else if (absNum >= 1e6) {
    return `${(num / 1e6).toFixed(2)}M`;
  } else if (absNum >= 1e3) {
    return `${(num / 1e3).toFixed(2)}K`;
  } else if (absNum === 0) {
    return '0';
  } else if (absNum < 0.01) {
    return num.toExponential(2);
  } else if (absNum < 1) {
    return num.toFixed(4);
  } else {
    return num.toFixed(2);
  }
};

/**
 * Truncate a string to a maximum length, adding ellipsis if truncated
 * @param {string} str - The string to truncate
 * @param {number} maxLength - Maximum length before truncation
 * @returns {string} Truncated string
 */
export const truncateString = (str, maxLength = 50) => {
  if (!str) return '';
  if (str.length <= maxLength) return str;
  return `${str.substring(0, maxLength)}...`;
};

/**
 * Format a price change with color and sign
 * @param {number} change - The price change amount
 * @param {number} percent - The price change percentage
 * @param {Object} options - Formatting options
 * @param {boolean} options.showSign - Whether to show + sign for positive numbers
 * @param {number} options.decimals - Number of decimal places
 * @returns {Object} Formatted change with value, percent, and color
 */
export const formatPriceChange = (change, percent, options = {}) => {
  const { showSign = true, decimals = 2 } = options;
  
  if (change === null || change === undefined || isNaN(change)) {
    return {
      value: 'N/A',
      percent: 'N/A',
      color: 'text.primary',
    };
  }
  
  const isPositive = change > 0;
  const sign = isPositive && showSign ? '+' : '';
  const color = isPositive ? 'success.main' : change < 0 ? 'error.main' : 'text.primary';
  
  return {
    value: `${sign}${change.toFixed(decimals)}`,
    percent: percent !== undefined ? `${sign}${percent.toFixed(decimals)}%` : undefined,
    color,
  };
};
