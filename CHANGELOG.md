# Changelog

All notable changes to this project are documented in this file. From 1.1.1
onward this file is maintained automatically by
[release-please](https://github.com/googleapis/release-please) based on
[Conventional Commits](https://www.conventionalcommits.org). See [RELEASING.md](RELEASING.md).

## [2.0.6](https://github.com/tbaur/gemini-tidal-sync/compare/v2.0.5...v2.0.6) (2026-12-30)


### Bug Fixes

* bump google-genai from 3.11.1 to 3.12.0 ([#29](https://github.com/tbaur/gemini-tidal-sync/issues/29)) ([26b25ab](https://github.com/tbaur/gemini-tidal-sync/commit/26b25ab060d20ed0f8cc56755200b6c64c4b6f7c))

## [2.0.5](https://github.com/tbaur/gemini-tidal-sync/compare/v2.0.4...v2.0.5) (2026-12-20)


### Bug Fixes

* handle the missing and odd values that strict type checking found ([e74edf8](https://github.com/tbaur/gemini-tidal-sync/commit/e74edf8261db34f1e9a339045e6e43f2be70858b))
* keep the Gemini API key when moving it to the Keychain ([ebd4e24](https://github.com/tbaur/gemini-tidal-sync/commit/ebd4e245b265530c1d062566e0e216a014523a53))

## [2.0.4](https://github.com/tbaur/gemini-tidal-sync/compare/v2.0.3...v2.0.4) (2026-12-20)


### Bug Fixes

* install the runtime versions that CI tests ([c0d7202](https://github.com/tbaur/gemini-tidal-sync/commit/c0d7202e473ab501108a494bb9843a0a38a19283))

## [2.0.3](https://github.com/tbaur/gemini-tidal-sync/compare/v2.0.2...v2.0.3) (2026-12-20)


### Bug Fixes

* keep Tidal sessions and stored secrets safe in the keychain ([2140a60](https://github.com/tbaur/gemini-tidal-sync/commit/2140a60e218e1dbc882527cd87c2afcac73b7886))

## [2.0.2](https://github.com/tbaur/gemini-tidal-sync/compare/v2.0.1...v2.0.2) (2026-12-20)


### Bug Fixes

* keep API keys out of the process list when storing them ([6cff0ea](https://github.com/tbaur/gemini-tidal-sync/commit/6cff0ea2688a64904fea740fea2dcd2388ac7a9d))

## [2.0.1](https://github.com/tbaur/gemini-tidal-sync/compare/v2.0.0...v2.0.1) (2026-10-22)


### Bug Fixes

* **license:** restore canonical Apache 2.0 LICENSE text ([b68d744](https://github.com/tbaur/gemini-tidal-sync/commit/b68d7441b24177c4b47d864983b940f8e7427c8a))

## [2.0.0] - 2026-10-22

### Breaking Changes

- Command, config directory, log file, and Keychain service are `gemini-tidal-sync` (`~/.config/gemini-tidal-sync`, `com.gemini-tidal-sync`).

## [1.1.1](https://github.com/tbaur/playlist-builder/compare/v1.1.0...v1.1.1) (2026-07-12)


### Bug Fixes

* **license:** restore canonical Apache 2.0 LICENSE text ([b68d744](https://github.com/tbaur/playlist-builder/commit/b68d7441b24177c4b47d864983b940f8e7427c8a))

## [1.1.0] - 2026-01-18

### Added

- **Conversational Discovery** — New `chat` command for interactive, context-aware playlist building
  - Session maintains conversation history for iterative refinement
  - Accumulates tracks across multiple queries in a session
  - In-chat commands: `/tracks`, `/remove`, `/new`, `/clear`, `/publish`, `/quit`
- **In-Chat Publishing** — Publish directly from chat with `/publish <name>`
  - Replaces playlist by default, use `--append` to add to existing
- **Smart Track Filtering** — `/remove <pattern>` filters tracks by artist or title
- **Refinement Detection** — Phrases like "I don't like Luma" prompt to remove instead of query
- **Readline Support** — Up/down arrow history and line editing in chat

### Changed

- Simplified to Tidal-only (removed Spotify support)
- Renamed `search` command to `query` for clarity
- Cache file renamed from `last_search.json` to `last_query.json`
- Streamlined documentation and removed internal audit files
- Graceful Ctrl+C handling (no stack traces)

### Removed

- Spotify integration and all related code
- `--run-code-tests` and `--coverage` CLI flags (use pytest directly)
- Internal development docs (AUDIT_REPORT, CODE_EVALUATION, FIXES_APPLIED)

## [1.0.0] - 2026-01-02

### Features

- AI-Powered Discovery using Google Gemini 3 models
- Quality Auditing for Hi-Res and HiFi streams
- Tidal Integration with OAuth authentication
- Forensic track matching with similarity scoring
- Real-time performance metrics

### Security

- macOS Keychain integration for all secrets
- Input validation and rate limiting
- Secure file permissions and path validation
- JSON size limits for DoS protection
