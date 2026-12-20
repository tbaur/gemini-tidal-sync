# Contributing

Thank you for your interest in contributing to Gemini Tidal Sync.

## Reporting Issues

1. Check [existing issues](https://github.com/tbaur/gemini-tidal-sync/issues) first
2. Include: macOS version, Python version, steps to reproduce, expected vs actual behavior

## Pull Requests

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make changes following the code style below
4. Add tests for new functionality
5. Ensure all tests pass: `pytest`
6. Submit a pull request with a **Conventional Commit** title

### Commit / PR titles

Follow [Conventional Commits](https://www.conventionalcommits.org). PR titles drive automated releases via release-please, so use prefixes like:

- `feat:` — New feature
- `fix:` — Bug fix
- `docs:` — Documentation only
- `test:` — Test changes
- `refactor:` — Code refactoring
- `chore:` / `ci:` — Maintenance (no release)

Example: `feat: add /shuffle chat command`

> `CHANGELOG.md` is generated automatically by release-please from your Conventional Commit / PR titles — do not edit it by hand for routine releases. See [RELEASING.md](RELEASING.md).

### PR checklist

- [ ] Tests added/updated
- [ ] Tests pass (`pytest`)
- [ ] `make typecheck` passes
- [ ] Documentation updated if needed
- [ ] Descriptive PR title (Conventional Commits)

## Development Setup

```bash
git clone git@github.com:YOUR_USERNAME/gemini-tidal-sync.git
cd gemini-tidal-sync
./install.sh
make dev
```

`make dev` builds `.venv` from `requirements-dev.txt`, which pins every development tool, and everything those tools need, to one version with its hashes, plus the runtime packages in `requirements.txt`. To change a tool, edit `requirements-dev.in` and run `make lock`, which picks releases that are at least 3 days old. `make lint`, `make typecheck`, `make test` and `make audit` run what CI runs. `make check` runs lint, typecheck and test together, and `make help` lists the targets.

## Code Style

- Follow PEP 8
- Use type hints for all functions. `make typecheck` runs `mypy --strict` on the tool and the tests, with the settings in `pyproject.toml`.
- Data from outside the program, such as JSON files, API responses and Keychain output, starts as `object`. Check it with `isinstance` before you use it, instead of using `Any` or `cast`.
- Add docstrings to public functions
- Maximum line length: 100 characters
- Use f-strings for formatting

## Testing

```bash
make test                                       # All tests, with coverage
.venv/bin/python -m pytest tests/test_main.py -v  # One file
make lint                                       # flake8 and pylint errors, as CI runs them
make typecheck                                  # mypy --strict, as CI runs it
```

Requirements:
- All tests must pass
- New features need tests
- Use mocking for external APIs

## Security

- Never commit secrets
- Use Keychain for sensitive data
- Validate all user inputs
- See [SECURITY.md](SECURITY.md) for details

## License

Contributions are licensed under Apache License 2.0.
