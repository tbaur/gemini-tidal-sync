"""Tests for how keychain_utils stores a secret.

conftest.py replaces the keychain functions for every test. This file turns that
off so it can test the real store_secret, and patches subprocess.run instead,
so nothing here touches the login keychain.
"""

import os
import shlex
import subprocess
import sys
import tempfile
from unittest.mock import patch

import pytest

import keychain_utils
from constants import KEYCHAIN_SERVICE

TRICKY = ["plain_token-123", "has space", 'quote"inside', "back\\slash", "single'quote", "dollar$HOME"]


@pytest.fixture(autouse=True)
def mock_keychain_operations():
    """Override conftest's fixture so the real functions run here."""
    yield


@pytest.fixture
def security_calls(monkeypatch):
    """Record every `security` command, and pretend it succeeded."""
    calls = []

    def fake_run(argv, **kwargs):
        calls.append((list(argv), kwargs.get("input")))
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(sys, "platform", "darwin")
    with patch("keychain_utils.subprocess.run", fake_run):
        yield calls


def test_store_secret_keeps_the_value_out_of_the_arguments(security_calls):
    assert keychain_utils.store_secret("gemini_api_key", "secret-value-123")

    # Every account on the Mac can read the process list.
    assert not any("secret-value-123" in arg for argv, _ in security_calls for arg in argv)
    added = [stdin for argv, stdin in security_calls if argv == ["security", "-i"]]
    assert len(added) == 1
    words = shlex.split(added[0])
    assert words[0] == "add-generic-password"
    assert words[words.index("-s") + 1] == KEYCHAIN_SERVICE
    assert words[words.index("-a") + 1] == "default:gemini_api_key"
    assert words[words.index("-w") + 1] == "secret-value-123"


def test_store_secret_refuses_a_line_break(security_calls):
    assert not keychain_utils.store_secret("gemini_api_key", "two\nlines")
    assert not any(argv == ["security", "-i"] for argv, _ in security_calls)


@pytest.mark.parametrize("value", TRICKY)
def test_security_line_quotes_every_argument(value):
    line = keychain_utils._security_line(["add-generic-password", "-w", value])
    assert line.endswith("\n")
    assert shlex.split(line) == ["add-generic-password", "-w", value]


@pytest.mark.skipif(sys.platform != "darwin", reason="needs the macOS security tool")
def test_security_reads_the_quoted_line():
    # A throwaway keychain. `security -i` falls back to the login keychain when
    # the path does not exist, so the file is checked first.
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "test.keychain-db")
        subprocess.run(["security", "create-keychain", "-p", "test-pass", path], check=True, capture_output=True)
        try:
            assert os.path.exists(path)
            subprocess.run(["security", "unlock-keychain", "-p", "test-pass", path], check=True, capture_output=True)
            for value in TRICKY:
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
