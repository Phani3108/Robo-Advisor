# Contributing to Robo-Advisor

First off, thank you for considering contributing to Robo-Advisor! We appreciate your time and effort in making this project better.

## Code of Conduct

This project and everyone participating in it is governed by our [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.

## How Can I Contribute?

### Reporting Bugs

- Ensure the bug was not already reported by searching on GitHub under [Issues](https://github.com/yourusername/robo-advisor/issues).
- If you're unable to find an open issue addressing the problem, [open a new one](https://github.com/yourusername/robo-advisor/issues/new). Be sure to include:
  - A clear, descriptive title
  - A detailed description of the bug
  - Steps to reproduce the issue
  - Expected vs. actual behavior
  - Any relevant screenshots or error messages
  - Version information (Python, package versions, etc.)

### Suggesting Enhancements

- Check if the enhancement has already been suggested in the [issues](https://github.com/yourusername/robo-advisor/issues).
- Open a new issue with a clear title and description of the enhancement.
- Explain why this enhancement would be useful to other users.
- Include any relevant examples or screenshots.

### Your First Code Contribution

1. **Fork** the repository on GitHub.
2. **Clone** your fork locally:
   ```bash
   git clone git@github.com:yourusername/robo-advisor.git
   cd robo-advisor
   ```
3. **Create a branch** for your changes:
   ```bash
   git checkout -b feature/your-feature-name
   ```
4. **Set up the development environment** (see below).
5. **Make your changes** and ensure tests pass.
6. **Commit** your changes with a descriptive message:
   ```bash
   git commit -m "Add your feature description"
   ```
7. **Push** to your fork:
   ```bash
   git push origin feature/your-feature-name
   ```
8. **Open a Pull Request** with a clear title and description.

## Development Environment Setup

1. **Fork and clone** the repository.
2. **Set up a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. **Install the package in development mode** with all dependencies:
   ```bash
   pip install -e ".[dev]"
   ```
4. **Install pre-commit hooks** for code formatting and linting:
   ```bash
   pre-commit install
   ```

## Code Style and Guidelines

- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/) style guide.
- Use [Black](https://black.readthedocs.io/) for code formatting.
- Use [isort](https://pycqa.github.io/isort/) for import sorting.
- Write docstrings following [Google style](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings).
- Type hints are encouraged for better code clarity and IDE support.

## Testing

- Write tests for new features and bug fixes.
- Run tests before submitting a PR:
  ```bash
  pytest
  ```
- Aim for good test coverage (90%+).
- Run type checking:
  ```bash
  mypy src/robo_advisor
  ```

## Documentation

- Update documentation when adding new features or changing behavior.
- Follow the existing documentation style.
- Build docs locally to verify changes:
  ```bash
  cd docs
  make html
  ```

## Pull Request Process

1. Update the README.md with details of changes if needed.
2. Ensure tests pass and coverage remains high.
3. Add or update documentation as needed.
4. The PR will be reviewed by maintainers who may suggest changes.
5. Once approved, a maintainer will merge your PR.

## Questions?

If you have any questions, feel free to open an issue or reach out to the maintainers.
