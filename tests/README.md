# Test Suite for Robo Advisor

This directory contains the test suite for the Robo Advisor project. The tests are organized by module and cover unit tests, integration tests, and end-to-end tests.

## Test Organization

```
tests/
├── __init__.py
├── conftest.py           # Pytest configuration and fixtures
├── analysis/             # Tests for analysis modules
├── brokers/              # Tests for broker integrations
├── data/                 # Tests for data handling
├── portfolio/            # Tests for portfolio management
├── risk/                 # Tests for risk management
├── strategies/           # Tests for trading strategies
└── integration/          # Integration tests
```

## Running Tests

### Prerequisites

1. Install the required dependencies:
   ```bash
   pip install -r ../requirements.txt
   pip install -r ../test-requirements.txt
   ```

### Running All Tests

```bash
# Run all tests with coverage report
pytest --cov=src

# Run tests with verbose output
pytest -v

# Run tests and generate HTML coverage report
pytest --cov=src --cov-report=html
```

### Running Specific Tests

```bash
# Run tests in a specific directory
pytest tests/portfolio

# Run a specific test file
pytest tests/portfolio/test_manager.py

# Run a specific test function
pytest tests/portfolio/test_manager.py::TestPortfolioManager::test_add_position

# Run tests by marker
pytest -m "not slow"               # Skip slow tests
pytest -m "integration"            # Run only integration tests
pytest --run-slow -m "not slow"    # Run all tests including slow ones
```

### Test Coverage

To generate a coverage report:

```bash
coverage run -m pytest
coverage report -m
coverage html
```

Open `htmlcov/index.html` in your browser to view the coverage report.

## Writing Tests

### Test Naming Conventions

- Test files: `test_*.py`
- Test classes: `Test*`
- Test methods: `test_*`

### Fixtures

Common test fixtures are defined in `conftest.py`. These include:

- `mock_config`: A sample configuration dictionary
- `sample_market_data`: Sample OHLCV data
- `sample_trades`: Sample trade data
- `sample_portfolio`: A pre-configured portfolio instance

### Best Practices

1. **Isolation**: Each test should be independent and not rely on the state from other tests.
2. **Descriptive Names**: Use descriptive names for test functions and classes.
3. **AAA Pattern**: Follow the Arrange-Act-Assert pattern.
4. **Mocks**: Use mocks for external dependencies.
5. **Parameterization**: Use `@pytest.mark.parametrize` for testing multiple inputs.

## Continuous Integration

The test suite is configured to run on every push and pull request. The CI pipeline:

1. Installs dependencies
2. Runs linting
3. Runs tests with coverage
4. Uploads coverage reports

## Debugging

To debug a failing test:

```bash
# Run with pdb on failure
pytest --pdb

# Print stdout/stderr during test execution
pytest -s

# Run with higher verbosity
pytest -v
```

## Adding New Tests

1. Create a new test file in the appropriate directory.
2. Write test functions following the naming conventions.
3. Use existing fixtures or create new ones if needed.
4. Add appropriate assertions.
5. Run the test locally before pushing.

## Performance

- Mark slow tests with `@pytest.mark.slow`
- Run performance tests separately: `pytest --run-slow`

## License

This test suite is part of the Robo Advisor project and is licensed under the MIT License.
