"""config.json keeps a secret until Keychain has it. Placeholder data only."""

import json
import sys
from pathlib import Path
from typing import Optional
from unittest.mock import MagicMock, patch

import main

API_KEY = "test-api-key-0003"


def _load(tmp_path: Path, keychain_key: Optional[str]) -> tuple[dict[str, object], dict[str, object]]:
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({"GEMINI": {"API_KEY": API_KEY}, "TIDAL": {"SESSION_DATA": {}}}))
    with patch.object(sys, "platform", "darwin"), \
         patch.object(main, "CONFIG_FILE", str(config_file)), \
         patch.object(main, "logger", MagicMock()), \
         patch.object(main, "migrate_secrets_from_config", return_value=keychain_key is not None), \
         patch.object(main, "get_gemini_api_key", return_value=keychain_key), \
         patch.object(main, "get_tidal_session", return_value=None), \
         patch.object(main, "set_config_permissions"):
        loaded = main.load_or_create_config()
    on_disk = json.loads(config_file.read_text())
    return loaded, on_disk


def test_the_key_stays_in_config_when_keychain_did_not_store_it(tmp_path: Path) -> None:
    loaded, on_disk = _load(tmp_path, keychain_key=None)
    gemini = on_disk["GEMINI"]
    assert isinstance(gemini, dict) and gemini.get("API_KEY") == API_KEY
    loaded_gemini = loaded["GEMINI"]
    assert isinstance(loaded_gemini, dict) and loaded_gemini.get("API_KEY") == API_KEY


def test_the_key_leaves_config_once_keychain_has_it(tmp_path: Path) -> None:
    loaded, on_disk = _load(tmp_path, keychain_key=API_KEY)
    gemini = on_disk["GEMINI"]
    assert isinstance(gemini, dict) and "API_KEY" not in gemini
    loaded_gemini = loaded["GEMINI"]
    assert isinstance(loaded_gemini, dict) and loaded_gemini.get("API_KEY") == API_KEY
