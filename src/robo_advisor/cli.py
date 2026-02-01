"""
Command-line interface for the Robo-Advisor application.

This module provides the main entry point for the command-line interface.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional, List

from loguru import logger

from robo_advisor import __version__
from robo_advisor.portfolio import PortfolioManager
from robo_advisor.analysis import PortfolioAnalyzer
from robo_advisor.risk import RiskManager


def parse_args(args: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments.
    
    Args:
        args: List of command-line arguments. If None, uses sys.argv[1:].
        
    Returns:
        Parsed command-line arguments.
    """
    parser = argparse.ArgumentParser(
        description="Robo-Advisor: AI-powered investment advisor",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    
    # Global arguments
    parser.add_argument(
        "--version",
        action="version",
        version=f"Robo-Advisor {__version__}",
        help="Show version and exit",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help="Increase verbosity (can be used multiple times)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default="config/config.yaml",
        help="Path to configuration file",
    )
    
    # Subcommands
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Portfolio command
    portfolio_parser = subparsers.add_parser(
        "portfolio", help="Portfolio management commands"
    )
    portfolio_subparsers = portfolio_parser.add_subparsers(
        dest="portfolio_command", help="Portfolio subcommand"
    )
    
    # Portfolio analyze
    analyze_parser = portfolio_subparsers.add_parser(
        "analyze", help="Analyze portfolio performance"
    )
    analyze_parser.add_argument(
        "--output",
        type=Path,
        default="portfolio_analysis.html",
        help="Output file for analysis report",
    )
    
    # Backtest command
    backtest_parser = subparsers.add_parser(
        "backtest", help="Backtest trading strategies"
    )
    backtest_parser.add_argument(
        "strategy",
        choices=["momentum", "mean_reversion", "moving_average"],
        help="Strategy to backtest",
    )
    backtest_parser.add_argument(
        "--symbols",
        nargs="+",
        required=True,
        help="List of symbols to backtest on",
    )
    backtest_parser.add_argument(
        "--start-date",
        required=True,
        help="Start date for backtesting (YYYY-MM-DD)",
    )
    backtest_parser.add_argument(
        "--end-date",
        default=None,
        help="End date for backtesting (YYYY-MM-DD). If not provided, uses current date.",
    )
    
    # Trade command
    trade_parser = subparsers.add_parser("trade", help="Execute trades")
    trade_parser.add_argument(
        "--paper",
        action="store_true",
        help="Run in paper trading mode (no real trades)",
    )
    
    return parser.parse_args(args)


def setup_logging(verbosity: int) -> None:
    """Configure logging based on verbosity level.
    
    Args:
        verbosity: Verbosity level (0=WARNING, 1=INFO, 2=DEBUG)
    """
    log_level = max(3 - verbosity, 0) * 10  # 3->DEBUG, 2->INFO, 1->WARNING, 0->ERROR
    logger.remove()
    logger.add(
        sys.stderr,
        level=log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    )


def main(args: Optional[List[str]] = None) -> int:
    """Main entry point for the CLI.
    
    Args:
        args: Command-line arguments. If None, uses sys.argv[1:].
        
    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    args = parse_args(args)
    setup_logging(args.verbose)
    
    logger.info(f"Starting Robo-Advisor {__version__}")
    
    try:
        if args.command == "portfolio":
            if args.portfolio_command == "analyze":
                return analyze_portfolio(args)
            else:
                logger.error(f"Unknown portfolio command: {args.portfolio_command}")
                return 1
                
        elif args.command == "backtest":
            return run_backtest(args)
            
        elif args.command == "trade":
            return run_trading(args)
            
        else:
            logger.error("No command specified. Use --help for usage information.")
            return 1
            
    except Exception as e:
        logger.exception("An error occurred")
        return 1


def analyze_portfolio(args: argparse.Namespace) -> int:
    """Analyze portfolio performance.
    
    Args:
        args: Parsed command-line arguments.
        
    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    logger.info("Analyzing portfolio...")
    
    try:
        # Initialize portfolio manager
        portfolio = PortfolioManager()
        analyzer = PortfolioAnalyzer(portfolio)
        
        # Generate analysis report
        report = analyzer.generate_performance_report()
        
        # Save report to file
        with open(args.output, "w") as f:
            f.write(report)
            
        logger.info(f"Analysis report saved to {args.output}")
        return 0
        
    except Exception as e:
        logger.error(f"Failed to analyze portfolio: {e}")
        return 1


def run_backtest(args: argparse.Namespace) -> int:
    """Run backtesting for a trading strategy.
    
    Args:
        args: Parsed command-line arguments.
        
    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    logger.info(f"Running backtest for {args.strategy} strategy...")
    
    try:
        # TODO: Implement backtesting logic
        logger.info(f"Backtesting {args.strategy} on {', '.join(args.symbols)} from {args.start_date} to {args.end_date or 'now'}")
        return 0
        
    except Exception as e:
        logger.error(f"Backtest failed: {e}")
        return 1


def run_trading(args: argparse.Namespace) -> int:
    """Run trading in live or paper mode.
    
    Args:
        args: Parsed command-line arguments.
        
    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    mode = "paper" if args.paper else "live"
    logger.info(f"Starting {mode} trading...")
    
    try:
        # TODO: Implement trading logic
        logger.info("Trading strategy is running. Press Ctrl+C to stop.")
        
        # Keep the process running until interrupted
        import time
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Trading stopped by user")
        return 0
        
    except Exception as e:
        logger.error(f"Trading failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
