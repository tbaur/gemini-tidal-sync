"""The first-run venv setup still starts the tool when the test tools cannot be installed."""

import os
import subprocess
from unittest.mock import MagicMock, patch

import pytest

import main


def test_a_failed_test_tool_install_does_not_stop_the_tool(tmp_path):
    base = tmp_path / "install"
    base.mkdir()
    (base / "requirements-dev.txt").write_text("pytest==9.2.0 --hash=sha256:00\n")
    venv = base / ".venv"
    calls = []

    def fake_run(argv, **kwargs):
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
         patch.object(main.subprocess, "run", side_effect=fake_run), \
         pytest.raises(SystemExit) as stopped:
        main.ensure_venv()

    # The last call runs the tool inside the new venv, and its status is the exit status.
    assert stopped.value.code == 0
    assert calls[-1][0] == os.path.join(str(venv), "bin", "python")
