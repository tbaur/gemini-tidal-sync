# Copyright 2025 tbaur
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
macOS Keychain utilities for secure secret storage.
"""
import json
import logging
import subprocess
import sys
from typing import Dict, Mapping, Optional

from constants import KEYCHAIN_SERVICE, LOGGER_NAME

logger = logging.getLogger(f"{LOGGER_NAME}.keychain")

def _run_security_command(args: list[str], input_data: Optional[str] = None) -> tuple[bool, str]:
    """
    Run a security command-line tool command.
    
    Args:
        args: Arguments to pass to security command
        input_data: Optional input data to pass via stdin
        
    Returns:
        Tuple of (success, output)
    """
    try:
        cmd = ["security"] + args
        result = subprocess.run(
            cmd,
            input=input_data,
            capture_output=True,
            text=True,
            timeout=10,
            shell=False  # Explicit: never use shell
        )
        return result.returncode == 0, result.stdout.strip()
    except subprocess.TimeoutExpired:
        logger.error("Security command timed out")
        return False, "Command timed out"
    except FileNotFoundError:
        logger.error("security command not found (not on macOS?)")
        return False, "security command not found"
    except Exception as e:
        logger.error(f"Error running security command: {e}")
        return False, str(e)

# `security -i` reads about 4,096 bytes per line. This leaves room to spare.
MAX_SECURITY_LINE_BYTES = 4000


def _security_line(args: list[str]) -> str:
    """One command line for `security -i`, with every argument quoted.

    Each argument goes in double quotes, with backslashes and double quotes
    escaped. A line break cannot be quoted, so it is refused. `security -i`
    reads about 4,096 bytes per line and runs the rest as a new command, so a
    longer line would store the value cut short. That is refused too.
    """
    if any("\n" in arg or "\r" in arg for arg in args):
        raise ValueError("a keychain value cannot contain a line break")
    quoted = ('"' + arg.replace("\\", "\\\\").replace('"', '\\"') + '"' for arg in args)
    line = " ".join(quoted) + "\n"
    if len(line.encode("utf-8")) > MAX_SECURITY_LINE_BYTES:
        raise ValueError("the keychain value is too long to store through security -i")
    return line

def store_secret(key: str, value: str, account: str = "default") -> bool:
    """
    Store a secret in macOS Keychain.
    
    Args:
        key: Secret key identifier
        value: Secret value to store
        account: Account identifier (default: "default")
        
    Returns:
        True if successful, False otherwise
    """
    if sys.platform != "darwin":
        logger.warning("Keychain storage only available on macOS")
        return False
    
    # Use generic password item with service, account, and key
    # Format: service=KEYCHAIN_SERVICE, account=f"{account}:{key}"
    full_account = f"{account}:{key}"
    
    # The command goes to `security -i` on stdin: as an argument, the secret
    # would show in the process list, which every account can read. It is
    # built first, so a value it refuses leaves the stored secret in place.
    try:
        command = _security_line([
            "add-generic-password",
            "-s", KEYCHAIN_SERVICE,
            "-a", full_account,
            "-w", value,
            "-U",  # Update if exists
        ])
    except ValueError as e:
        logger.error(f"Failed to store secret in keychain: {key}: {e}")
        return False

    # Try to delete existing item first (ignore errors)
    _run_security_command([
        "delete-generic-password",
        "-s", KEYCHAIN_SERVICE,
        "-a", full_account
    ])

    success, _ = _run_security_command(["-i"], input_data=command)
    
    if success:
        logger.debug(f"Stored secret in keychain: {key}")
    else:
        logger.error(f"Failed to store secret in keychain: {key}")
    
    return success

def get_secret(key: str, account: str = "default") -> Optional[str]:
    """
    Retrieve a secret from macOS Keychain.
    
    Args:
        key: Secret key identifier
        account: Account identifier (default: "default")
        
    Returns:
        Secret value if found, None otherwise
    """
    if sys.platform != "darwin":
        logger.warning("Keychain retrieval only available on macOS")
        return None
    
    full_account = f"{account}:{key}"
    success, output = _run_security_command([
        "find-generic-password",
        "-s", KEYCHAIN_SERVICE,
        "-a", full_account,
        "-w"  # Print password only
    ])
    
    if success and output:
        logger.debug(f"Retrieved secret from keychain: {key}")
        return output
    else:
        logger.debug(f"Secret not found in keychain: {key}")
        return None

def delete_secret(key: str, account: str = "default") -> bool:
    """
    Delete a secret from macOS Keychain.
    
    Args:
        key: Secret key identifier
        account: Account identifier (default: "default")
        
    Returns:
        True if successful, False otherwise
    """
    if sys.platform != "darwin":
        logger.warning("Keychain deletion only available on macOS")
        return False
    
    full_account = f"{account}:{key}"
    success, _ = _run_security_command([
        "delete-generic-password",
        "-s", KEYCHAIN_SERVICE,
        "-a", full_account
    ])
    
    if success:
        logger.debug(f"Deleted secret from keychain: {key}")
    else:
        logger.debug(f"Secret not found in keychain for deletion: {key}")
    
    return success

# Each session field is its own keychain item. Together the tokens can be
# longer than one `security -i` line takes, but each one alone fits.
TIDAL_ACCOUNT = "tidal"
TIDAL_SESSION_FIELDS = ("token_type", "access_token", "refresh_token")
LEGACY_TIDAL_SESSION_KEY = "tidal_session"

# A Tidal session: each field in TIDAL_SESSION_FIELDS maps to its token, or
# to None when the token is missing.
TidalSession = Dict[str, Optional[str]]


def parse_tidal_session(data: object) -> Optional[TidalSession]:
    """
    Read a Tidal session from data that came from outside the program.

    Keeps only the session fields. A field that is not a string becomes None.

    Args:
        data: Parsed JSON, from Keychain or the config file

    Returns:
        The session fields that data has, or None if data is not an object
    """
    if not isinstance(data, dict):
        return None
    session: TidalSession = {}
    for field in TIDAL_SESSION_FIELDS:
        if field in data:
            value = data[field]
            session[field] = value if isinstance(value, str) else None
    return session


def store_tidal_session(session_data: Mapping[str, object]) -> bool:
    """
    Store Tidal session data in Keychain, one item per field.

    Args:
        session_data: Dictionary containing token_type, access_token, refresh_token

    Returns:
        True if successful, False otherwise
    """
    try:
        for field in TIDAL_SESSION_FIELDS:
            value = session_data.get(field)
            key = f"tidal_{field}"
            if value:
                if not store_secret(key, str(value), account=TIDAL_ACCOUNT):
                    return False
            else:
                delete_secret(key, account=TIDAL_ACCOUNT)
        # The session used to be one JSON item. Remove it once the fields are saved.
        delete_secret(LEGACY_TIDAL_SESSION_KEY, account=TIDAL_ACCOUNT)
        return True
    except Exception as e:
        logger.error(f"Failed to store Tidal session: {e}")
        return False

def get_tidal_session() -> Optional[TidalSession]:
    """
    Retrieve Tidal session data from Keychain.

    Reads the per-field items, and falls back to the single JSON item that
    older versions wrote.

    Returns:
        Dictionary containing session data, or None if not found
    """
    try:
        fields: TidalSession = {
            field: get_secret(f"tidal_{field}", account=TIDAL_ACCOUNT) for field in TIDAL_SESSION_FIELDS
        }
        if fields["access_token"]:
            return fields
        json_data = get_secret(LEGACY_TIDAL_SESSION_KEY, account=TIDAL_ACCOUNT)
        if json_data:
            session = parse_tidal_session(json.loads(json_data))
            if session is None:
                logger.error("Tidal session data in Keychain is not a JSON object")
            return session
        return None
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Tidal session data: {e}")
        return None
    except Exception as e:
        logger.error(f"Failed to retrieve Tidal session: {e}")
        return None

def delete_tidal_session() -> None:
    """Remove the Tidal session from Keychain: each field, and the older single item."""
    for field in TIDAL_SESSION_FIELDS:
        delete_secret(f"tidal_{field}", account=TIDAL_ACCOUNT)
    delete_secret(LEGACY_TIDAL_SESSION_KEY, account=TIDAL_ACCOUNT)

# The Keychain item for the Gemini API key. Older versions migrated the key
# from config.json under the lowercase name, which the tool never read.
GEMINI_KEY = "GEMINI_API_KEY"
LEGACY_GEMINI_KEY = "gemini_api_key"


def get_gemini_api_key() -> Optional[str]:
    """
    Get the Gemini API key from Keychain.

    A key that an older migration stored under the lowercase name is moved to
    the name the tool reads, so it is not lost.

    Returns:
        The API key, or None if Keychain has none
    """
    api_key = get_secret(GEMINI_KEY)
    if api_key:
        return api_key
    legacy = get_secret(LEGACY_GEMINI_KEY)
    if not legacy:
        return None
    if store_secret(GEMINI_KEY, legacy):
        delete_secret(LEGACY_GEMINI_KEY)
        logger.info("Moved the Gemini API key to its Keychain name")
    return legacy


def delete_gemini_api_key() -> bool:
    """
    Delete the Gemini API key from Keychain, under both its names.

    The old name has to go too, or the next run would move it back.

    Returns:
        True if a key was deleted under either name
    """
    deleted = delete_secret(GEMINI_KEY)
    deleted_legacy = delete_secret(LEGACY_GEMINI_KEY)
    return deleted or deleted_legacy


def migrate_secrets_from_config(config: Mapping[str, object]) -> bool:
    """
    Migrate secrets from config.json to Keychain.
    
    Args:
        config: Configuration dictionary from config.json
        
    Returns:
        True if migration successful, False otherwise
    """
    if sys.platform != "darwin":
        logger.warning("Keychain migration only available on macOS")
        return False
    
    migrated = False
    
    # Migrate Gemini API key
    gemini = config.get("GEMINI")
    if isinstance(gemini, dict) and "API_KEY" in gemini:
        api_key = gemini.get("API_KEY")
        if isinstance(api_key, str) and len(api_key) >= 10:
            if store_secret(GEMINI_KEY, api_key):
                migrated = True
                logger.info("Migrated Gemini API key to Keychain")
    
    # Migrate Tidal session data
    tidal = config.get("TIDAL")
    if isinstance(tidal, dict) and "SESSION_DATA" in tidal:
        session_data = tidal.get("SESSION_DATA", {})
        if session_data and isinstance(session_data, dict):
            # Only migrate if there's actual session data
            if session_data.get("access_token"):
                if store_tidal_session(session_data):
                    migrated = True
                    logger.info("Migrated Tidal session data to Keychain")
    
    return migrated

