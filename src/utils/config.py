"""
Configuration management for the Robo-Advisor application.
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Load and validate the application configuration.
    
    Args:
        config_path: Optional path to the config file. If not provided, 
                   looks for 'config/config.yaml' in the project root.
                   
    Returns:
        dict: The loaded and validated configuration.
        
    Raises:
        FileNotFoundError: If the config file is not found.
        yaml.YAMLError: If there's an error parsing the YAML file.
        ValueError: If the configuration is invalid.
    """
    # Default config path
    if config_path is None:
        project_root = Path(__file__).parent.parent.parent
        config_path = project_root / 'config' / 'config.yaml'
    
    # Load YAML config
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    # Apply environment variable overrides
    config = _apply_env_overrides(config)
    
    # Validate the configuration
    validate_config(config)
    
    return config

def _apply_env_overrides(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Apply environment variable overrides to the configuration.
    
    Environment variables should be prefixed with 'ROBO_ADVISOR_'.
    Nested keys can be specified using double underscores (__).
    
    Example:
        ROBO_ADVISOR_API__ENABLED=false
        ROBO_ADVISOR_LOGGING__LEVEL=DEBUG
    
    Args:
        config: The configuration dictionary to update.
        
    Returns:
        The updated configuration dictionary.
    """
    prefix = 'ROBO_ADVISOR_'
    
    for key, value in os.environ.items():
        if key.startswith(prefix):
            # Convert ROBO_ADVISOR_API__ENABLED to ['api', 'enabled']
            config_key = key[len(prefix):].lower()
            keys = config_key.split('__')
            
            # Navigate to the nested dictionary
            current = config
            for k in keys[:-1]:
                if k not in current:
                    current[k] = {}
                current = current[k]
            
            # Convert string values to appropriate types
            if isinstance(value, str):
                value = value.strip()
                if value.lower() == 'true':
                    value = True
                elif value.lower() == 'false':
                    value = False
                elif value.isdigit():
                    value = int(value)
                else:
                    try:
                        value = float(value)
                    except ValueError:
                        pass  # Keep as string
            
            # Set the value
            current[keys[-1]] = value
    
    return config

def validate_config(config: Dict[str, Any]) -> None:
    """
    Validate the configuration.
    
    Args:
        config: The configuration to validate.
        
    Raises:
        ValueError: If the configuration is invalid.
    """
    required_sections = [
        'app_name', 'version', 'environment', 'data', 'markets', 
        'api', 'scheduler', 'notifications', 'backtesting', 'paper_trading',
        'live_trading', 'risk', 'strategies', 'logging'
    ]
    
    for section in required_sections:
        if section not in config:
            raise ValueError(f"Missing required configuration section: {section}")
    
    # Validate data directories
    data_dirs = [
        config['data'].get('base_dir', 'data'),
        config['data'].get('cache_dir', 'data/cache'),
        config['data'].get('portfolio_dir', 'data/portfolio'),
        config['data'].get('market_data_dir', 'data/market_data')
    ]
    
    for dir_path in data_dirs:
        os.makedirs(dir_path, exist_ok=True)
    
    # Validate trading hours
    if 'stock' in config['markets']:
        trading_hours = config['markets']['stock'].get('trading_hours', {})
        if not all(k in trading_hours for k in ['start', 'end', 'timezone']):
            raise ValueError("Invalid trading hours configuration")
    
    # Validate strategies
    if 'strategies' in config:
        if 'default' not in config['strategies']:
            raise ValueError("No default strategy specified")
        
        default_strategy = config['strategies']['default']
        available_strategies = config['strategies'].get('available', [])
        
        if default_strategy not in available_strategies:
            raise ValueError(f"Default strategy '{default_strategy}' is not in available strategies")
    
    # Validate API configuration if enabled
    if config['api'].get('enabled', False):
        if not config['api'].get('host'):
            raise ValueError("API host not configured")
        if not config['api'].get('port'):
            raise ValueError("API port not configured")
    
    # Validate notification settings if enabled
    for notif_type, settings in config['notifications'].items():
        if settings.get('enabled', False):
            if not settings.get('required_fields'):
                continue
                
            for field in settings['required_fields']:
                if not settings.get(field):
                    raise ValueError(f"Missing required field '{field}' for {notif_type} notifications")
