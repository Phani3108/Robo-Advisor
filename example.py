"""
Robo-Advisor Example

This script demonstrates how to use the PortfolioManager, RiskManager, and MovingAverageCrossover strategy
to manage an investment portfolio with automated trading decisions.
"""
import os
import logging
from datetime import datetime, timedelta
import pandas as pd
import yfinance as yf
from loguru import logger

# Import our modules
from src.risk.manager import RiskManager
from src.portfolio.manager import PortfolioManager
from src.portfolio.transaction import Transaction, TransactionType, TransactionStatus
from src.strategies.moving_average import MovingAverageCrossover

# Configure logging
logger.remove()
logger.add("portfolio.log", rotation="100 MB", level="INFO")

class RoboAdvisor:
    """
    A simple robo-advisor that uses Moving Average Crossover strategy
    to make investment decisions and manages portfolio risk.
    """
    
    def __init__(self, initial_cash: float = 100000.0):
        """Initialize the robo-advisor with initial cash."""
        # Initialize risk manager with conservative settings
        risk_config = {
            'max_position_size': 0.1,        # Max 10% of portfolio in single position
            'max_daily_loss': 0.02,          # Max 2% daily loss
            'max_drawdown': 0.15,            # Max 15% drawdown
            'stop_loss': 0.05,               # 5% stop loss
            'take_profit': 0.15,             # 15% take profit
            'max_leverage': 1.0,             # No leverage
            'sector_limits': {               # Sector exposure limits
                'Technology': 0.3,
                'Financials': 0.2,
                'Healthcare': 0.2,
                'Other': 0.4
            }
        }
        self.risk_manager = RiskManager(risk_config)
        
        # Initialize portfolio manager
        self.portfolio = PortfolioManager(
            initial_cash=initial_cash,
            base_currency="USD",
            risk_manager=self.risk_manager,
            account_id="robo_advisor_1"
        )
        
        # Initialize strategy
        self.strategy = MovingAverageCrossover(
            short_window=20,
            long_window=50,
            initial_capital=initial_cash,
            risk_per_trade=0.01  # Risk 1% of portfolio per trade
        )
        
        # Track symbols we're interested in
        self.symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "META"]
        self.data = {}
    
    def fetch_market_data(self, start_date: str, end_date: str) -> None:
        """Fetch historical market data for all symbols."""
        logger.info(f"Fetching market data from {start_date} to {end_date}")
        
        for symbol in self.symbols:
            try:
                # Download data using yfinance
                df = yf.download(symbol, start=start_date, end=end_date, progress=False)
                
                if not df.empty:
                    # Calculate returns and add to data dict
                    df['Returns'] = df['Adj Close'].pct_change()
                    self.data[symbol] = df
                    logger.info(f"Fetched data for {symbol}: {len(df)} rows")
                else:
                    logger.warning(f"No data found for {symbol}")
                    
            except Exception as e:
                logger.error(f"Error fetching data for {symbol}: {str(e)}")
    
    def run_backtest(self) -> None:
        """Run a backtest of the strategy."""
        logger.info("Starting backtest...")
        
        # Combine all symbols into a single DataFrame for analysis
        all_dates = set()
        for symbol, df in self.data.items():
            all_dates.update(df.index)
        
        # Sort all dates
        all_dates = sorted(all_dates)
        
        # Run simulation day by day
        for date in all_dates:
            current_prices = {}
            
            # Get current prices for all symbols
            for symbol in self.symbols:
                if symbol in self.data and date in self.data[symbol].index:
                    current_price = self.data[symbol].loc[date, 'Adj Close']
                    current_prices[symbol] = current_price
            
            if not current_prices:
                continue
                
            # Update portfolio with current prices
            self.portfolio.update_prices(current_prices)
            
            # Generate signals for each symbol
            for symbol, price in current_prices.items():
                # Get historical data up to current date
                hist_data = self.data[symbol].loc[:date]
                
                # Generate signal using strategy
                signal = self.strategy.generate_signals(hist_data)
                
                # Get current position
                position = self.portfolio.get_position(symbol)
                
                # Process signal
                self._process_signal(symbol, price, signal, date)
            
            # Update portfolio performance
            self.portfolio._update_performance()
        
        logger.info("Backtest completed")
    
    def _process_signal(self, symbol: str, price: float, signal: int, timestamp: datetime) -> None:
        """Process trading signal and execute trades."""
        position = self.portfolio.get_position(symbol)
        
        # Calculate position size based on risk management
        risk_amount = self.portfolio.equity * self.strategy.risk_per_trade
        position_size = risk_amount / (price * 0.05)  # Assuming 5% stop loss
        
        # Generate transaction
        transaction = Transaction(
            symbol=symbol,
            txn_type=TransactionType.BUY if signal > 0 else TransactionType.SELL,
            quantity=min(position_size, 10),  # Limit to 10 shares for demo
            price=price,
            currency="USD",
            timestamp=timestamp,
            status=TransactionStatus.PENDING
        )
        
        # Execute transaction if it passes risk checks
        if self.risk_manager.check_transaction_risk(transaction, self.portfolio):
            self.portfolio.execute_transaction(transaction)
            logger.info(f"Executed {transaction.txn_type.name} order for {symbol} at {price:.2f}")
    
    def generate_report(self) -> dict:
        """Generate a portfolio performance report."""
        report = {
            "portfolio_summary": self.portfolio.get_portfolio_summary(),
            "performance_metrics": self.portfolio.performance.get_detailed_report(),
            "transactions": [txn.to_dict() for txn in self.portfolio.transactions],
            "positions": [pos.to_dict() for pos in self.portfolio.positions.values()]
        }
        return report

def main():
    """Main function to run the robo-advisor example."""
    # Initialize robo-advisor with $100,000 initial capital
    robo = RoboAdvisor(initial_cash=100000.0)
    
    # Define date range for backtest (last 1 year)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)
    
    # Fetch market data
    robo.fetch_market_data(
        start_date=start_date.strftime('%Y-%m-%d'),
        end_date=end_date.strftime('%Y-%m-%d')
    )
    
    # Run backtest
    robo.run_backtest()
    
    # Generate and display report
    report = robo.generate_report()
    
    # Print summary
    print("\n=== Portfolio Summary ===")
    print(f"Initial Capital: ${robo.portfolio.initial_cash:,.2f}")
    print(f"Current Equity: ${robo.portfolio.equity:,.2f}")
    print(f"Total Return: {(robo.portfolio.equity / robo.portfolio.initial_cash - 1) * 100:.2f}%")
    print(f"Total Trades: {len(robo.portfolio.transactions)}")
    
    # Save detailed report to file
    import json
    with open("portfolio_report.json", "w") as f:
        json.dump(report, f, indent=2, default=str)
    
    print("\nDetailed report saved to 'portfolio_report.json'")

if __name__ == "__main__":
    main()
