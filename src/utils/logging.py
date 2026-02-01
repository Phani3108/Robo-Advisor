"""
Logging configuration for the Robo-Advisor application.
"""

import os
import sys
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from loguru import logger

# Define log format
LOG_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
)

# Define log levels
LOG_LEVELS = {
    'TRACE': 5,
    'DEBUG': 10,
    'INFO': 20,
    'SUCCESS': 25,
    'WARNING': 30,
    'ERROR': 40,
    'CRITICAL': 50,
}

class InterceptHandler(logging.Handler):
    """Intercept standard logging messages and redirect them to loguru."""
    
    def emit(self, record):
        # Get corresponding Loguru level if it exists
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
            
        # Find caller from where the logged message originated
        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1
            
        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )

def setup_logging(config: Optional[Dict[str, Any]] = None) -> None:
    """
    Configure logging for the application.
    
    Args:
        config: Logging configuration dictionary. If None, uses default settings.
    """
    if config is None:
        config = {
            'level': 'INFO',
            'file': None,
            'rotation': '10 MB',
            'retention': '30 days',
            'format': LOG_FORMAT,
            'intercept_std': True
        }
    
    # Remove default logger
    logger.remove()
    
    # Add console handler
    logger.add(
        sys.stderr,
        level=config.get('level', 'INFO'),
        format=config.get('format', LOG_FORMAT),
        colorize=True,
        backtrace=True,
        diagnose=True
    )
    
    # Add file handler if specified
    log_file = config.get('file')
    if log_file:
        # Create log directory if it doesn't exist
        log_path = Path(log_file).parent
        log_path.mkdir(parents=True, exist_ok=True)
        
        logger.add(
            log_file,
            level=config.get('level', 'INFO'),
            format=config.get('format', LOG_FORMAT),
            rotation=config.get('rotation', '10 MB'),
            retention=config.get('retention', '30 days'),
            compression='zip',
            backtrace=True,
            diagnose=True
        )
    
    # Intercept standard logging if enabled
    if config.get('intercept_std', True):
        logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
        
        # Disable noisy loggers
        for name in ['urllib3', 'matplotlib', 'asyncio']:
            logging.getLogger(name).setLevel(logging.WARNING)
    
    # Add custom log levels
    for name, level in LOG_LEVELS.items():
        logger.level(name, no=level, color='<white>', icon='⚡')
    
    # Set loguru as the default logger
    logger.info("Logging configured successfully")


def get_logger(name: Optional[str] = None) -> logger:
    """
    Get a logger instance with the specified name.
    
    Args:
        name: Name of the logger. If None, returns the root logger.
        
    Returns:
        A logger instance.
    """
    return logger.bind(logger_name=name) if name else logger
