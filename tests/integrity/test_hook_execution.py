"""Focused regression tests for the installed pre-commit hook."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


class InstalledHookExecutionTests(unittest.TestCase):
    def test_installed_hook_resolves_repository_from_unrelated_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            checkout = temporary_root / "repository with spaces"
            scripts = checkout / "scripts"
            scripts.mkdir(parents=True)

            for name in ("install-git-hooks.sh", "pre-commit-hook.sh"):
                shutil.copy2(REPOSITORY_ROOT / "scripts" / name, scripts / name)

            marker = temporary_root / "validator-invocation.txt"
            validator = scripts / "validate-staged-tree.sh"
            validator.write_text(
                "#!/usr/bin/env bash\n"
                "set -euo pipefail\n"
                'printf "%s\\n" "$PWD" > "$HOOK_TEST_MARKER"\n',
                encoding="utf-8",
            )
            validator.chmod(validator.stat().st_mode | stat.S_IXUSR)

            subprocess.run(
                ("git", "-C", checkout, "init", "--quiet"),
                check=True,
                capture_output=True,
                text=True,
            )
            install = subprocess.run(
                ("bash", scripts / "install-git-hooks.sh"),
                cwd=temporary_root,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                install.returncode,
                0,
                msg=install.stdout + install.stderr,
            )
            self.assertIn("HOOK_INSTALLED", install.stdout + install.stderr)

            hook = checkout / ".git" / "hooks" / "pre-commit"
            environment = os.environ.copy()
            environment["HOOK_TEST_MARKER"] = str(marker)
            unrelated_cwd = temporary_root / "unrelated working directory"
            unrelated_cwd.mkdir()
            execution = subprocess.run(
                ("bash", hook),
                cwd=unrelated_cwd,
                env=environment,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                execution.returncode,
                0,
                msg=execution.stdout + execution.stderr,
            )
            self.assertIn(
                "Running non-mutating staged-tree validation gates...",
                execution.stdout,
            )
            self.assertEqual(
                marker.read_text(encoding="utf-8"),
                f"{unrelated_cwd}\n",
            )


if __name__ == "__main__":
    unittest.main()
