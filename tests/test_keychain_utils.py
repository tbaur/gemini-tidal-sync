"""Tests for how keychain_utils stores a secret.

conftest.py replaces the keychain functions for every test. This file turns that
off so it can test the real store_secret, and patches subprocess.run instead,
so nothing here touches the login keychain.
"""

import json
import os
import shlex
import subprocess
import sys
import tempfile
from typing import Iterator, Optional
from unittest.mock import patch

import pytest

import keychain_utils
from constants import KEYCHAIN_SERVICE

# Each `security` command: its arguments, and what it got on stdin.
SecurityCalls = list[tuple[list[str], Optional[str]]]

TRICKY = ["plain_token-123", "has space", 'quote"inside', "back\\slash", "single'quote", "dollar$HOME"]


@pytest.fixture(autouse=True)
def mock_keychain_operations() -> Iterator[None]:
    """Override conftest's fixture so the real functions run here."""
    yield


@pytest.fixture
def security_calls(monkeypatch: pytest.MonkeyPatch) -> Iterator[SecurityCalls]:
    """Record every `security` command, and pretend it succeeded."""
    calls: SecurityCalls = []

    def fake_run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        stdin = kwargs.get("input")
        calls.append((list(argv), stdin if isinstance(stdin, str) else None))
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(sys, "platform", "darwin")
    with patch("keychain_utils.subprocess.run", fake_run):
        yield calls


def test_store_secret_keeps_the_value_out_of_the_arguments(security_calls: SecurityCalls) -> None:
    assert keychain_utils.store_secret("gemini_api_key", "secret-value-123")

    # Every account on the Mac can read the process list.
    assert not any("secret-value-123" in arg for argv, _ in security_calls for arg in argv)
    added = [stdin for argv, stdin in security_calls if argv == ["security", "-i"]]
    assert len(added) == 1
    assert added[0] is not None
    words = shlex.split(added[0])
    assert words[0] == "add-generic-password"
    assert words[words.index("-s") + 1] == KEYCHAIN_SERVICE
    assert words[words.index("-a") + 1] == "default:gemini_api_key"
    assert words[words.index("-w") + 1] == "secret-value-123"


@pytest.mark.parametrize("value", ["two\nlines", "x" * 5000])
def test_store_secret_refuses_a_value_it_cannot_send_and_keeps_the_old_one(security_calls: SecurityCalls, value: str) -> None:
    assert not keychain_utils.store_secret("gemini_api_key", value)
    # No security command ran at all, so the stored secret was not deleted.
    assert security_calls == []


def test_security_line_refuses_a_line_that_security_would_cut() -> None:
    with pytest.raises(ValueError):
        keychain_utils._security_line(["-w", "x" * keychain_utils.MAX_SECURITY_LINE_BYTES])


@pytest.mark.parametrize("value", TRICKY)
def test_security_line_quotes_every_argument(value: str) -> None:
    line = keychain_utils._security_line(["add-generic-password", "-w", value])
    assert line.endswith("\n")
    assert shlex.split(line) == ["add-generic-password", "-w", value]


@pytest.mark.skipif(sys.platform != "darwin", reason="needs the macOS security tool")
def test_security_reads_the_quoted_line() -> None:
    # A throwaway keychain. `security -i` falls back to the login keychain when
    # the path does not exist, so the file is checked first.
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "test.keychain-db")
        subprocess.run(["security", "create-keychain", "-p", "test-pass", path], check=True, capture_output=True)
        try:
            assert os.path.exists(path)
            subprocess.run(["security", "unlock-keychain", "-p", "test-pass", path], check=True, capture_output=True)
            for value in [*TRICKY, "x" * 3500]:
                line = keychain_utils._security_line(
                    ["add-generic-password", "-a", "test", "-s", "round-trip", "-U", "-w", value, path]
                )
                added = subprocess.run(["security", "-i"], input=line, capture_output=True, text=True)
                assert added.returncode == 0, added.stderr
                read = subprocess.run(
                    ["security", "find-generic-password", "-a", "test", "-s", "round-trip", "-w", path],
                    capture_output=True, text=True, check=True,
                )
                assert read.stdout.rstrip("\n") == value
        finally:
            subprocess.run(["security", "delete-keychain", path], capture_output=True)


@pytest.fixture
def memory_keychain(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """store_secret, get_secret and delete_secret backed by a dict."""
    items: dict[str, str] = {}

    def store(key: str, value: str, account: str = "default") -> bool:
        keychain_utils._security_line(["-w", value])  # refuses what the real store would
        items[f"{account}:{key}"] = value
        return True

    monkeypatch.setattr(keychain_utils, "store_secret", store)
    monkeypatch.setattr(keychain_utils, "get_secret", lambda key, account="default": items.get(f"{account}:{key}"))
    monkeypatch.setattr(keychain_utils, "delete_secret", lambda key, account="default": items.pop(f"{account}:{key}", None) is not None)
    return items


def test_a_session_too_long_for_one_item_round_trips(memory_keychain: dict[str, str]) -> None:
    # Two long tokens: together far over one `security -i` line, each under it.
    session = {"token_type": "Bearer", "access_token": "a" * 3000, "refresh_token": "r" * 3000}
    assert len(json.dumps(session)) > keychain_utils.MAX_SECURITY_LINE_BYTES
    assert keychain_utils.store_tidal_session(session)
    assert keychain_utils.get_tidal_session() == session
    assert "tidal:tidal_session" not in memory_keychain


def test_a_session_saved_by_an_older_version_is_still_read(memory_keychain: dict[str, str]) -> None:
    old = {"token_type": "Bearer", "access_token": "old-access", "refresh_token": "old-refresh"}
    memory_keychain["tidal:tidal_session"] = json.dumps(old)
    assert keychain_utils.get_tidal_session() == old


def test_saving_replaces_the_older_single_item(memory_keychain: dict[str, str]) -> None:
    memory_keychain["tidal:tidal_session"] = json.dumps({"token_type": "Bearer", "access_token": "old"})
    new = {"token_type": "Bearer", "access_token": "new-access", "refresh_token": "new-refresh"}
    assert keychain_utils.store_tidal_session(new)
    assert "tidal:tidal_session" not in memory_keychain
    assert keychain_utils.get_tidal_session() == new


def test_a_missing_refresh_token_clears_the_stored_one(memory_keychain: dict[str, str]) -> None:
    memory_keychain["tidal:tidal_refresh_token"] = "stale"
    assert keychain_utils.store_tidal_session({"token_type": "Bearer", "access_token": "a", "refresh_token": None})
    assert keychain_utils.get_tidal_session() == {"token_type": "Bearer", "access_token": "a", "refresh_token": None}


def test_a_long_token_fits_through_the_real_store(security_calls: SecurityCalls) -> None:
    assert keychain_utils.store_secret("tidal_access_token", "a" * 3000, account="tidal")
    assert any(argv == ["security", "-i"] for argv, _ in security_calls)


def test_delete_tidal_session_removes_every_item(memory_keychain: dict[str, str]) -> None:
    assert keychain_utils.store_tidal_session({"token_type": "Bearer", "access_token": "a", "refresh_token": "r"})
    memory_keychain["tidal:tidal_session"] = json.dumps({"access_token": "old"})
    keychain_utils.delete_tidal_session()
    assert not [key for key in memory_keychain if key.startswith("tidal:")]
    assert keychain_utils.get_tidal_session() is None


def test_an_older_session_that_is_not_an_object_is_ignored(memory_keychain: dict[str, str]) -> None:
    # Without a session the tool signs in again, instead of failing on bad data.
    memory_keychain["tidal:tidal_session"] = json.dumps(["not", "a", "session"])
    assert keychain_utils.get_tidal_session() is None


def test_parse_tidal_session_keeps_only_string_tokens() -> None:
    data = {"token_type": "Bearer", "access_token": 12345, "extra": "value"}
    assert keychain_utils.parse_tidal_session(data) == {"token_type": "Bearer", "access_token": None}
    assert keychain_utils.parse_tidal_session("not an object") is None


def test_migration_stores_the_key_under_the_name_the_tool_reads(
    memory_keychain: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    api_key = "test-api-key-0001"
    assert keychain_utils.migrate_secrets_from_config({"GEMINI": {"API_KEY": api_key}})
    assert memory_keychain == {"default:GEMINI_API_KEY": api_key}
    assert keychain_utils.get_gemini_api_key() == api_key


def test_a_key_under_the_old_lowercase_name_is_moved(memory_keychain: dict[str, str]) -> None:
    # Older versions migrated the key as gemini_api_key, which nothing read.
    memory_keychain["default:gemini_api_key"] = "test-api-key-0002"
    assert keychain_utils.get_gemini_api_key() == "test-api-key-0002"
    assert memory_keychain == {"default:GEMINI_API_KEY": "test-api-key-0002"}


def test_no_key_in_keychain(memory_keychain: dict[str, str]) -> None:
    assert keychain_utils.get_gemini_api_key() is None


def test_deleting_the_key_removes_the_old_name_too(memory_keychain: dict[str, str]) -> None:
    memory_keychain["default:GEMINI_API_KEY"] = "test-api-key-0004"
    memory_keychain["default:gemini_api_key"] = "test-api-key-0005"
    assert keychain_utils.delete_gemini_api_key()
    assert memory_keychain == {}
    # Nothing is left for the next run to move back.
    assert keychain_utils.get_gemini_api_key() is None
