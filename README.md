# Gemini Tidal Sync

[![Tests](https://github.com/tbaur/gemini-tidal-sync/actions/workflows/test.yml/badge.svg)](https://github.com/tbaur/gemini-tidal-sync/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![macOS](https://img.shields.io/badge/macOS-14%2B-lightgrey.svg)](https://www.apple.com/macos/)

AI-powered music discovery that uses Google Gemini to transform natural language queries into curated Tidal playlists. Every track is verified for audio quality, ISRC provenance, and metadata accuracy.

## Features

- **Conversational Discovery** — Interactive chat mode for iterative playlist building with context awareness
- **AI-Powered Search** — Gemini 3 models understand complex music queries in natural language
- **Quality Auditing** — Prioritizes Hi-Res (24-bit) and HiFi (16-bit) lossless streams
- **Tidal Integration** — Direct sync to your Tidal playlists with OAuth authentication
- **Forensic Matching** — Token-based similarity scoring ensures accurate track resolution
- **Secure by Default** — API keys and tokens stored in macOS Keychain

## Requirements

- macOS 14+
- Python 3.12+
- [Google Gemini API key](https://makersuite.google.com/app/apikey)
- Tidal HiFi subscription

## Installation

```bash
./install.sh
```

This creates an isolated environment in `~/.config/gemini-tidal-sync` with no system-wide changes.

### Complete Removal

```bash
rm -rf ~/.config/gemini-tidal-sync
rm ~/local/bin/gemini-tidal-sync
# Optionally clear Keychain: gemini-tidal-sync reset (before removal)
```

## Usage

### Interactive Chat Mode

Start a conversational session for iterative discovery:

```bash
gemini-tidal-sync chat
gemini-tidal-sync chat --model 3-pro --limit 20
```

Chat commands:
- `/tracks` — Show all discovered tracks
- `/remove <pattern>` — Remove tracks by artist or title (e.g., `/remove Luma`)
- `/new` — Clear tracks & context, start a new playlist
- `/clear` — Clear conversation context only
- `/publish <name>` — Publish to Tidal (replace, or use `--append`)
- `/quit` — Exit chat (or Ctrl+C)

**Workflow:** Query → `/remove` unwanted → `/publish "My Playlist"` → `/new` → repeat

**Smart detection:** If you type "I don't like Luma", the chat will offer to remove those tracks instead of running a new query.

### Single Query

For one-shot discovery:

```bash
gemini-tidal-sync query "Jazz classics from the 1960s"
gemini-tidal-sync query "Ambient electronic for focus" --limit 20
```

### Publish to Tidal

```bash
gemini-tidal-sync publish tidal --name "My Playlist"
gemini-tidal-sync publish tidal --name "My Playlist" --replace
```

### Keychain Management

```bash
gemini-tidal-sync keychain set GEMINI_API_KEY
gemini-tidal-sync keychain list
gemini-tidal-sync keychain delete GEMINI_API_KEY
```

### Other Commands

```bash
gemini-tidal-sync --help    # Show help
gemini-tidal-sync reset     # Clear credentials and cache
gemini-tidal-sync rebuild   # Reinstall virtual environment
```

## Models

| Model | Description |
|-------|-------------|
| `3-flash` | Gemini 3 Flash (default, fast) |
| `3-pro` | Gemini 3 Pro (best quality) |
| `2-flash` | Gemini 2 Flash (legacy) |
| `2-pro` | Gemini 2 Pro (legacy) |

## Understanding the Signal

| Indicator | Meaning |
|-----------|---------|
| **H** | HI-RES: 24-bit / Studio Master quality |
| **L** | HiFi: 16-bit / CD-quality lossless |
| **1.00** | Perfect match score |
| **0.75+** | High confidence match |

## Testing

```bash
make test                                 # All tests, with coverage
make lint                                 # flake8 and pylint errors
bash run_tests.sh                         # Test runner with an HTML coverage report
```

The development tools are pinned with their hashes in `requirements-dev.txt`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Project Structure

```
gemini-tidal-sync/
├── main.py              # CLI and orchestration
├── tidal_engine.py      # Tidal API integration
├── constants.py         # Configuration constants
├── utils.py             # Utility functions
├── keychain_utils.py    # macOS Keychain integration
├── spinner.py           # Terminal UI
├── metrics.py           # Performance metrics
├── tests/               # Test suite
└── docs/                # Documentation
```

## Security

- API keys and OAuth tokens stored in macOS Keychain
- Config files restricted to owner read/write (600)
- Input validation on all user queries
- Rate limiting (60 requests/minute)
- No secrets in logs or error messages

See [SECURITY.md](SECURITY.md) for vulnerability reporting.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

Apache License 2.0 — See [LICENSE](LICENSE)

Copyright 2025 tbaur
