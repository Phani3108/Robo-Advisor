#!/usr/bin/env python3
"""
Robo-Advisor: An AI-powered investment advisor

This is the main entry point for the Robo-Advisor application.
It initializes the application, loads configuration, and starts the appropriate services.
"""

import os
import sys
import logging
import signal
import argparse
from pathlib import Path
from typing import Dict, Any, Optional

import yaml
from loguru import logger
from dotenv import load_dotenv

# Add src directory to Python path
sys.path.append(str(Path(__file__).parent / "src"))

# Import application components
from utils.config import load_config, validate_config
from utils.logging import setup_logging
from data.market_data import MarketDataManager
from analysis.portfolio import PortfolioManager
from strategies.strategy_runner import StrategyRunner
from risk.manager import RiskManager
from api.server import start_api_server
from brokers.zerodha import ZerodhaBroker
from brokers.pocketbits import PocketbitsBroker

# Global variables
running = True

def signal_handler(sig, frame):
    """Handle shutdown signals gracefully."""
    global running
    logger.info("Shutdown signal received. Shutting down...")
    running = False

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Robo-Advisor - AI-powered investment advisor")
    
    # Mode selection
    parser.add_argument("--mode", type=str, default="backtest",
                      choices=["backtest", "paper", "live"],
                      help="Operation mode (default: backtest)")
    
    # Data options
    parser.add_argument("--ticker", type=str, default=None,
                      help="Ticker symbol to analyze (e.g., RELIANCE.NS, BTC-INR)")
    parser.add_argument("--start", type=str, default=None,
                      help="Start date for backtesting (YYYY-MM-DD)")
    parser.add_argument("--end", type=str, default=None,
                      help="End date for backtesting (YYYY-MM-DD)")
    
    # Strategy options
    parser.add_argument("--strategy", type=str, default=None,
                      help="Trading strategy to use")
    parser.add_argument("--initial-cash", type=float, default=None,
                      help="Initial cash balance")
    
    # Output options
    parser.add_argument("--plot", action="store_true",
                      help="Show performance plot after backtest")
    parser.add_argument("--verbose", "-v", action="count", default=0,
                      help="Increase verbosity level")
    
    return parser.parse_args()

def initialize_components(config: Dict[str, Any]) -> Dict[str, Any]:
    """Initialize application components."""
    components = {}
    
    try:
        # Initialize market data manager
        components['market_data'] = MarketDataManager(config)
        
        # Initialize portfolio manager
        components['portfolio'] = PortfolioManager(config)
        
        # Initialize risk manager
        components['risk'] = RiskManager(config)
        
        # Initialize brokers
        components['brokers'] = {
            'zerodha': ZerodhaBroker(config),
            'pocketbits': PocketbitsBroker(config)
        }
        
        # Initialize strategy runner
        components['strategy_runner'] = StrategyRunner(config, components)
        
        logger.info("All components initialized successfully")
        return components
        
    except Exception as e:
        logger.error(f"Failed to initialize components: {e}")
        raise

def run_backtest(components: Dict[str, Any], args) -> None:
    """Run backtesting with the specified parameters."""
    logger.info("Starting backtest...")
    
    # Get historical data
    ticker = args.ticker or config['strategies']['default_ticker']
    start_date = args.start or config['backtesting']['start_date']
    end_date = args.end or config['backtesting']['end_date']
    
    data = components['market_data'].get_historical_data(
        ticker=ticker,
        start_date=start_date,
        end_date=end_date,
        interval='1d'
    )
    
    if data.empty:
        logger.error(f"No data found for {ticker} in the specified date range")
        return
    
    # Run strategy
    strategy_name = args.strategy or config['strategies']['default']
    initial_cash = args.initial_cash or config['backtesting']['initial_capital']
    
    results = components['strategy_runner'].run_backtest(
        data=data,
        strategy_name=strategy_name,
        initial_cash=initial_cash,
        commission=config['backtesting']['commission'],
        slippage=config['backtesting']['slippage']
    )
    
    # Generate report
    report = components['strategy_runner'].generate_report(results)
    logger.info(f"\n{report}")
    
    # Plot results if requested
    if args.plot:
        components['strategy_runner'].plot_results(results)

def run_paper_trading(components: Dict[str, Any], args) -> None:
    """Run paper trading with the specified strategy."""
    logger.info("Starting paper trading...")
    
    # Initialize paper trading account
    initial_balance = args.initial_cash or config['paper_trading']['initial_balance']
    components['portfolio'].create_paper_account(initial_balance)
    
    # Start strategy runner in paper trading mode
    strategy_name = args.strategy or config['strategies']['default']
    
    # This would typically run in a loop, checking for market conditions
    # and executing trades according to the strategy
    logger.info(f"Paper trading with {strategy_name} strategy")
    logger.info("Paper trading simulation would run here")
    
    # In a real implementation, this would run in a loop until interrupted
    # while running:
    #     components['strategy_runner'].run_paper_trading_cycle(strategy_name)
    #     time.sleep(60)  # Check every minute

def run_live_trading(components: Dict[str, Any], args) -> None:
    """Run live trading with the specified strategy (use with caution)."""
    if not config['live_trading']['enabled']:
        logger.error("Live trading is disabled in the configuration")
        return
    
    logger.warning("LIVE TRADING ENABLED - THIS WILL EXECUTE REAL TRADES")
    logger.warning("Make sure you understand the risks before proceeding")
    
    # Confirm before proceeding
    if input("Are you sure you want to continue with live trading? (yes/no): ").lower() != 'yes':
        logger.info("Live trading cancelled")
        return
    
    # Initialize live trading
    strategy_name = args.strategy or config['strategies']['default']
    logger.info(f"Starting live trading with {strategy_name} strategy")
    
    # This would typically run in a loop, checking for market conditions
    # and executing real trades according to the strategy
    logger.info("Live trading would run here")
    
    # In a real implementation, this would run in a loop until interrupted
    # while running:
    #     components['strategy_runner'].run_live_trading_cycle(strategy_name)
    #     time.sleep(60)  # Check every minute

def main():
    """Main application entry point."""
    global config, running
    
    # Parse command line arguments
    args = parse_arguments()
    
    try:
        # Load configuration
        config = load_config()
        
        # Override config with command line arguments
        if args.verbose > 0:
            config['logging']['handlers']['console']['level'] = 'DEBUG' if args.verbose == 1 else 'TRACE'
        
        # Set up logging
        setup_logging(config['logging'])
        
        # Log startup information
        logger.info(f"Starting {config['app_name']} v{config['version']}")
        logger.info(f"Mode: {args.mode.upper()}")
        
        # Initialize application components
        components = initialize_components(config)
        
        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Start API server if enabled
        if config['api']['enabled']:
            import threading
            api_thread = threading.Thread(
                target=start_api_server,
                args=(config, components),
                daemon=True
            )
            api_thread.start()
            logger.info(f"API server started on http://{config['api']['host']}:{config['api']['port']}")
        
        # Run in the selected mode
        if args.mode == 'backtest':
            run_backtest(components, args)
        elif args.mode == 'paper':
            run_paper_trading(components, args)
        elif args.mode == 'live':
            run_live_trading(components, args)
        else:
            logger.error(f"Invalid mode: {args.mode}")
            return 1
        
        # Keep the main thread alive
        while running:
            signal.pause()
            
    except KeyboardInterrupt:
        logger.info("Shutdown requested by user")
    except Exception as e:
        logger.exception(f"Fatal error: {e}")
        return 1
    finally:
        # Cleanup code would go here
        logger.info("Shutdown complete")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
