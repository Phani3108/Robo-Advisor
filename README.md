# Robo-Advisor

[![Python Version](https://img.shields.io/badge/python-3.8%20%7C%203.9%20%7C%203.10%20%7C%203.11-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Documentation Status](https://readthedocs.org/projects/robo-advisor/badge/?version=latest)](https://robo-advisor.readthedocs.io/)

An intelligent, AI-powered robo-advisor that provides personalized investment recommendations by analyzing your portfolio, market trends, and financial news. The platform supports multiple brokers and asset classes, including equities, cryptocurrencies, and more.

## ✨ Features

- **Multi-Broker Support**: Seamless integration with 100+ exchanges via CCXT, Interactive Brokers, Zerodha, and Pocketbits
- **Portfolio Management**: Comprehensive tracking and analysis of investments across multiple asset classes
- **Automated Trading**: Execute trades automatically based on predefined strategies
- **Risk Management**: Advanced risk assessment and position sizing
- **Backtesting**: Test strategies against historical data
- **Paper Trading**: Simulate trades without risking real money
- **Real-time Market Data**: Access to real-time and historical market data
- **Technical Analysis**: Built-in indicators and technical analysis tools
- **Performance Analytics**: Detailed performance metrics and reporting
- **Machine Learning**: AI-powered market prediction and strategy optimization

## 📊 Supported Markets

The supported markets depend on the broker you're using:

### CCXT (100+ Exchanges)
- **Cryptocurrencies**: Bitcoin, Ethereum, and 1000+ other cryptocurrencies
- **Stocks**: Available on supported exchanges (e.g., Binance US, FTX, etc.)
- **Forex**: Major currency pairs
- **Commodities**: Gold, Silver, Oil, etc.

### Interactive Brokers
- **Stocks**: Global markets
- **ETFs**: All major ETFs
- **Options & Futures**: Supported
- **Forex**: Major currency pairs
- **Commodities**: Gold, Silver, Oil, etc.

### Zerodha
- **Indian Stocks**: NSE, BSE
- **Mutual Funds**: Direct mutual funds
- **Commodities**: MCX
- **Currency**: Currency derivatives

### Pocketbits
- **Cryptocurrencies**: Major cryptocurrencies
- **INR Pairs**: Crypto to INR trading

## 📦 Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/robo-advisor.git
   cd robo-advisor
   ```

2. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. Install the required dependencies:
   ```bash
   # For basic functionality with CCXT (recommended)
   pip install -r requirements_ccxt.txt
   
   # Or for minimal dependencies (no CCXT)
   pip install -r requirements.txt
   ```
   
   Note: For CCXT with specific exchange support, you may need to install additional dependencies:
   ```bash
   # Example: For Binance support
   pip install ccxt[binance]
   
   # Example: For multiple exchanges
   pip install ccxt[binance,kraken,coinbase]
   ```

4. Install pre-commit hooks:
   ```bash
   pre-commit install
   ```

## 🚀 Quick Start

### Using CCXT (Recommended)

```python
from src.brokers import CCXTBroker

# Initialize CCXT broker with Binance
broker = CCXTBroker({
    'exchange_id': 'binance',
    'api_key': 'your_api_key',  # Better to use environment variables
    'secret': 'your_api_secret',
    'sandbox': True  # Set to False for live trading
})

# Connect to the exchange
if broker.connect():
    print(f"Successfully connected to {broker.exchange_id} exchange")
    
    # Fetch account balance
    balance = broker.get_account_balance()
    print(f"Account balance: {balance}")
    
    # Get historical data
    data = broker.get_historical_data(
        symbol='BTC/USDT',
        interval='1d',
        start_date='2023-01-01',
        end_date='2023-12-31'
    )
    print(data.head())
```

### Using Zerodha
```python
from src.brokers import ZerodhaBroker

# Initialize broker
broker = ZerodhaBroker({
    'zerodha': {
        'api_key': 'your_api_key',
        'api_secret': 'your_api_secret',
        'access_token': 'your_access_token'
    }
})

# Connect to broker
if broker.connect():
    print("Successfully connected to Zerodha")
```

## 📊 Project Structure

```
robo-advisor/
├── config/                 # Configuration files
│   ├── config.yaml         # Main configuration
│   ├── default.yaml        # Default configuration
│   └── logging.yaml        # Logging configuration
├── data/                   # Data storage
│   ├── cache/              # Cached market data
│   ├── portfolio/          # Portfolio snapshots
│   └── market_data/        # Historical market data
├── docs/                   # Documentation
├── examples/               # Example scripts
├── notebooks/              # Jupyter notebooks for research
├── reports/                # Generated reports and analytics
├── src/                    # Source code
│   ├── robo_advisor/       # Main package
│   │   ├── __init__.py
│   │   ├── analysis/       # Portfolio analysis
│   │   ├── brokers/        # Broker integrations
│   │   ├── data/           # Data handling
│   │   ├── portfolio/      # Portfolio management
│   │   ├── risk/           # Risk management
│   │   ├── strategies/     # Trading strategies
│   │   ├── utils/          # Utility functions
│   │   └── cli.py          # Command-line interface
│   └── tests/              # Unit tests
├── .gitignore
├── LICENSE
├── pyproject.toml          # Build system and project metadata
└── README.md
```

## 🤖 Usage Examples

### 1. Running the Robo-Advisor

1. **Backtesting**:
   ```bash
   # Using CCXT with Binance
   python main.py --mode backtest --strategy moving_average --symbol BTC/USDT --start 2023-01-01 --end 2023-12-31 --broker ccxt
   
   # Using Zerodha
   python main.py --mode backtest --strategy moving_average --symbol NSE:RELIANCE --start 2023-01-01 --end 2023-12-31 --broker zerodha
   ```

2. **Paper Trading Mode**:
   ```bash
   # Using CCXT with Binance (paper trading)
   python main.py --mode paper --strategy moving_average --broker ccxt --symbol BTC/USDT
   
   # Using Zerodha
   python main.py --mode paper --strategy moving_average --broker zerodha
   ```

3. **Live Trading** (Use with Caution):
   ```bash
   # Using CCXT with Binance (live trading)
   python main.py --mode live --strategy momentum --broker ccxt --symbol BTC/USDT
   
   # Using Zerodha
   python main.py --mode live --strategy momentum --broker zerodha --symbol NSE:RELIANCE
   ```

### 2. Available Command Line Arguments

- `--mode`: Operation mode (`backtest`, `paper`, `live`)
- `--strategy`: Trading strategy to use (`moving_average`, `momentum`, `mean_reversion`)
- `--broker`: Broker to use (`ccxt`, `interactive_brokers`, `zerodha`, `pocketbits`)
- `--symbol`: Trading symbol (e.g., `BTC/USDT`, `NSE:RELIANCE`)
- `--start`: Start date for backtesting (YYYY-MM-DD)
- `--end`: End date for backtesting (YYYY-MM-DD)
- `--initial-cash`: Initial cash balance (default: 100000)
- `--config`: Path to custom config file (default: `config/default.yaml`)

## Development

### Setting Up Development Environment

1. Clone the repository and navigate to the project directory:
   ```bash
   git clone https://github.com/yourusername/robo-advisor.git
   cd robo-advisor
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. Install development dependencies:
   ```bash
   pip install -r requirements-dev.txt
   ```

4. Install pre-commit hooks:
   ```bash
   pre-commit install
   ```

### Running Tests

Run the test suite with:
```bash
pytest tests/
```

### Adding a New Broker

To add support for a new broker:

1. Create a new file in `src/brokers/` (e.g., `new_broker.py`)
2. Implement the `Broker` abstract base class from `src/brokers/__init__.py`
3. Add any required API clients or SDKs to `requirements.txt`
4. Update the `__init__.py` to expose your new broker class
5. Add tests in `tests/brokers/test_new_broker.py`

### Adding a New Strategy

To add a new trading strategy:

1. Create a new file in `src/strategies/` (e.g., `new_strategy.py`)
2. Implement the `BaseStrategy` abstract class from `src/strategies/base.py`
3. Add your strategy to the strategy factory in `src/strategies/__init__.py`
4. Add tests in `tests/strategies/test_new_strategy.py`

### Code Style

This project uses:
- Black for code formatting
- isort for import sorting
- flake8 for linting
- mypy for type checking

Run the following before committing:
```bash
black .
isort .
flake8
mypy .
```

## Contributing

We welcome contributions! Here's how you can help:

1. **Report bugs**: File an issue describing the bug
2. **Suggest features**: Open an issue to discuss your ideas
3. **Fix issues**: Check the issue tracker for open issues
4. **Improve documentation**: Help us make the docs better
5. **Add tests**: Improve test coverage

### Pull Request Process

1. Fork the repository and create your feature branch (`git checkout -b feature/amazing-feature`)
2. Commit your changes (`git commit -m 'Add some amazing feature'`)
3. Push to the branch (`git push origin feature/amazing-feature`)
4. Open a Pull Request

### Code Review Process

1. All pull requests require at least one review
2. All tests must pass before merging
3. Code must follow the style guidelines
4. New features should include tests and documentation

### Reporting Issues

When reporting issues, please include:
- A clear description of the issue
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)
- Any relevant logs or screenshots

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For support, please:
- Check the [documentation](https://github.com/yourusername/robo-advisor/wiki)
- Search existing issues
- Open a new issue if your problem isn't addressed

## Roadmap

### Upcoming Features
- [ ] Support for more brokers (Binance, Coinbase, etc.)
- [ ] Advanced machine learning strategies
- [ ] Social sentiment analysis
- [ ] Portfolio optimization
- [ ] Tax reporting
- [ ] Mobile app

### Known Issues
See the [issue tracker](https://github.com/yourusername/robo-advisor/issues) for known issues and planned fixes.

## Disclaimer

This software is for educational purposes only. Use it at your own risk. The developers are not responsible for any financial losses incurred while using this software. Always consult with a qualified financial advisor before making investment decisions.

### Risk Disclosure

Trading in financial markets involves substantial risk of loss. The use of this software does not guarantee profits. Past performance is not indicative of future results. You should only trade with money you can afford to lose.

### Legal

This software is not affiliated with, endorsed by, or in any way associated with Interactive Brokers, Zerodha, or Pocketbits. All product and company names are trademarks™ or registered® trademarks of their respective holders.

---

## Author

**Created & developed by [Phani Marupaka](https://linkedin.com/in/phani-marupaka)**

© 2026 Phani Marupaka. All rights reserved.

Unauthorized reproduction, distribution, or modification of this software, in whole or in part, is strictly prohibited under applicable trademark and copyright laws including but not limited to the Digital Millennium Copyright Act (DMCA), the Lanham Act (15 U.S.C. § 1051 et seq.), and equivalent international intellectual property statutes. This software contains embedded provenance markers and attribution watermarks that are protected under 17 U.S.C. § 1202 (integrity of copyright management information). Removal or alteration of such markers constitutes a violation of federal law.

---

<p align="center">
  <a href="https://github.com/yourusername/robo-advisor">GitHub</a> •
  <a href="https://pypi.org/project/robo-advisor/">PyPI</a> •
  <a href="https://github.com/yourusername/robo-advisor/issues">Issues</a> •
  <a href="https://github.com/yourusername/robo-advisor/discussions">Discussions</a>
</p>
