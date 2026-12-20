"""The first-run venv setup still starts the tool when the test tools cannot be installed."""

import os
import subprocess
from pathlib import Path
from typing import Callable, Optional
from unittest.mock import MagicMock, patch

import pytest

import main


def test_a_failed_test_tool_install_does_not_stop_the_tool(tmp_path: Path) -> None:
    base = tmp_path / "install"
    base.mkdir()
    (base / "requirements-dev.txt").write_text("pytest==9.2.0 --hash=sha256:00\n")
    venv = base / ".venv"
    calls: list[list[str]] = []

    def fake_run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(argv)
        if argv[1:3] == ["-m", "venv"]:
            (venv / "bin").mkdir(parents=True)
            (venv / "bin" / "pip").write_text("")
            (venv / "bin" / "python").write_text("")
        elif "--require-hashes" in argv:
            # As pip fails on a Python that a locked package has no wheel for.
            raise subprocess.CalledProcessError(1, argv)
        return subprocess.CompletedProcess(argv, 0)

    with patch.object(main, "BASE_DIR", str(base)), \
         patch.object(main, "VENV_DIR", str(venv)), \
         patch.object(main, "logger", MagicMock()), \
         patch.object(subprocess, "run", side_effect=fake_run), \
         pytest.raises(SystemExit) as stopped:
        main.ensure_venv()

    # The last call runs the tool inside the new venv, and its status is the exit status.
    assert stopped.value.code == 0
    assert calls[-1][0] == os.path.join(str(venv), "bin", "python")


FakeRun = Callable[..., subprocess.CompletedProcess[str]]


def _fake_pip(
    venv: Path,
    calls: list[list[str]],
    fail: Optional[Callable[[list[str]], bool]] = None,
) -> FakeRun:
    def fake_run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(argv)
        if argv[1:3] == ["-m", "venv"]:
            (venv / "bin").mkdir(parents=True)
            (venv / "bin" / "pip").write_text("")
            (venv / "bin" / "python").write_text("")
        elif fail is not None and fail(argv):
            raise subprocess.CalledProcessError(1, argv)
        return subprocess.CompletedProcess(argv, 0)

    return fake_run


def test_setup_installs_the_pinned_runtime_versions(tmp_path: Path) -> None:
    base = tmp_path / "install"
    base.mkdir()
    venv = base / ".venv"
    script_dir = tmp_path / "app"
    script_dir.mkdir()
    (script_dir / "requirements.txt").write_text("google-genai==3.11.1\n")
    calls: list[list[str]] = []

    with patch.object(main, "BASE_DIR", str(base)), \
         patch.object(main, "VENV_DIR", str(venv)), \
         patch.object(main, "__file__", str(script_dir / "main.py")), \
         patch.object(main, "logger", MagicMock()), \
         patch.object(subprocess, "run", side_effect=_fake_pip(venv, calls)), \
         pytest.raises(SystemExit):
        main.ensure_venv()

    runtime = [argv for argv in calls if "-r" in argv and "--require-hashes" not in argv]
    assert runtime == [[os.path.join(str(venv), "bin", "pip"), "install", "-r", str(script_dir / "requirements.txt")]]
    # Nothing is installed by name, which would take whatever version is newest.
    assert not any("google-genai" in argv or "tidalapi" in argv for argv in calls)


def test_setup_stops_and_cleans_up_without_requirements(tmp_path: Path) -> None:
    base = tmp_path / "install"
    base.mkdir()
    venv = base / ".venv"
    script_dir = tmp_path / "app"
    script_dir.mkdir()
    calls: list[list[str]] = []

    with patch.object(main, "BASE_DIR", str(base)), \
         patch.object(main, "VENV_DIR", str(venv)), \
         patch.object(main, "__file__", str(script_dir / "main.py")), \
         patch.object(main, "logger", MagicMock()), \
         patch.object(subprocess, "run", side_effect=_fake_pip(venv, calls)), \
         pytest.raises(SystemExit) as stopped:
        main.ensure_venv()

    assert stopped.value.code == 1
    # The unfinished venv is gone, so the next run sets it up again.
    assert not venv.exists()
    assert not any(argv[0].endswith("/bin/pip") for argv in calls)


def test_a_failed_runtime_install_removes_the_unfinished_venv(tmp_path: Path) -> None:
    base = tmp_path / "install"
    base.mkdir()
    venv = base / ".venv"
    script_dir = tmp_path / "app"
    script_dir.mkdir()
    (script_dir / "requirements.txt").write_text("google-genai==3.11.1\n")
    calls: list[list[str]] = []
    runtime_fails = _fake_pip(venv, calls, fail=lambda argv: "-r" in argv and "--require-hashes" not in argv)

    with patch.object(main, "BASE_DIR", str(base)), \
         patch.object(main, "VENV_DIR", str(venv)), \
         patch.object(main, "__file__", str(script_dir / "main.py")), \
         patch.object(main, "logger", MagicMock()), \
         patch.object(subprocess, "run", side_effect=runtime_fails), \
         pytest.raises(SystemExit) as stopped:
        main.ensure_venv()

    assert stopped.value.code == 1
    assert not venv.exists()


def test_setup_finds_requirements_through_the_command_symlink(tmp_path: Path) -> None:
    # install.sh puts main.py and requirements.txt in one folder and links the
    # command to main.py from ~/local/bin.
    base = tmp_path / "install"
    base.mkdir()
    venv = base / ".venv"
    (base / "main.py").write_text("")
    (base / "requirements.txt").write_text("google-genai==3.11.1\n")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    command = bin_dir / "gemini-tidal-sync"
    command.symlink_to(base / "main.py")
    calls: list[list[str]] = []

    with patch.object(main, "BASE_DIR", str(base)), \
         patch.object(main, "VENV_DIR", str(venv)), \
         patch.object(main, "__file__", str(command)), \
         patch.object(main, "logger", MagicMock()), \
         patch.object(subprocess, "run", side_effect=_fake_pip(venv, calls)), \
         pytest.raises(SystemExit) as stopped:
        main.ensure_venv()

    assert stopped.value.code == 0
    assert [os.path.join(str(venv), "bin", "pip"), "install", "-r", os.path.realpath(base / "requirements.txt")] in calls
