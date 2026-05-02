# Contributing to CodeForge 🤝

Thank you for your interest in contributing to CodeForge! This guide will help you get started.

## Development Setup

1. **Fork and Clone**
   ```bash
   git clone https://github.com/gitstq/CodeForge.git
   cd CodeForge
   ```

2. **Install in Development Mode**
   ```bash
   pip install -e .
   ```

3. **Run Tests**
   ```bash
   python -m pytest tests/ -v
   ```

## Code Style

- Follow PEP 8 guidelines
- Use type hints where appropriate
- Keep functions focused and under 50 lines
- Add docstrings to all public functions and classes
- Maximum line length: 100 characters

## Commit Messages

We follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

- `feat:` New features
- `fix:` Bug fixes
- `docs:` Documentation changes
- `refactor:` Code refactoring
- `test:` Test additions or changes
- `chore:` Maintenance tasks

## Pull Request Process

1. Create a feature branch from `main`
2. Make your changes with clear commit messages
3. Ensure all tests pass
4. Submit a PR with a clear description of changes

## Issue Reporting

When reporting issues, please include:
- OS and Python version
- CodeForge version
- Steps to reproduce
- Expected vs actual behavior
- Error messages or logs

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
