#!/usr/bin/env python3
"""
Bootstrap wrapper for the ontology-designer skill's Python tooling.

The skill ships a self-contained virtual environment under scripts/.venv/,
isolated from the user's system Python and from any project venv. This
wrapper creates the venv on first run, installs pinned dependencies from
requirements.txt, and then delegates to the requested script (validate.py,
lov_search.py, ...) using the venv's Python interpreter.

Subsequent invocations skip bootstrapping (the venv is reused) and simply
delegate, so steady-state overhead is one extra subprocess call.

Usage:
    python run.py validate.py path/to/ontology.ttl [validate.py args ...]
    python run.py lov_search.py "person" [lov_search.py args ...]

Requirements:
    Only the system Python (3.10+ recommended). Everything else is bootstrapped.
"""

from __future__ import annotations

import os
import subprocess
import sys
import venv
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
VENV_DIR = SCRIPT_DIR / ".venv"
REQUIREMENTS = SCRIPT_DIR / "requirements.txt"
STAMP_FILE = VENV_DIR / ".requirements.stamp"


def venv_python() -> Path:
    """Path to the venv's Python interpreter (platform-aware)."""
    if sys.platform == "win32":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def requirements_hash() -> str:
    """Content hash of requirements.txt — used to detect when re-install is needed."""
    import hashlib
    return hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()


def ensure_venv() -> Path:
    """Create the venv and install dependencies if needed. Returns the venv Python path."""
    py = venv_python()
    current_hash = requirements_hash()

    needs_create = not py.exists()
    needs_install = needs_create or not STAMP_FILE.exists() or STAMP_FILE.read_text().strip() != current_hash

    if needs_create:
        print(f"[ontology-designer] Bootstrapping venv at {VENV_DIR} ...", file=sys.stderr)
        venv.EnvBuilder(with_pip=True, clear=False, upgrade_deps=False).create(VENV_DIR)

    if needs_install:
        print(
            f"[ontology-designer] Installing pinned dependencies "
            f"(rdflib, owlrl, pyshacl) into venv ...",
            file=sys.stderr,
        )
        result = subprocess.run(
            [str(py), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
             "-r", str(REQUIREMENTS)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(
                f"[ontology-designer] pip install failed:\n{result.stderr}",
                file=sys.stderr,
            )
            sys.exit(result.returncode)
        STAMP_FILE.write_text(current_hash)
        print(f"[ontology-designer] Bootstrap complete.", file=sys.stderr)

    return py


def main() -> int:
    if len(sys.argv) < 2:
        print(
            "usage: python run.py <script.py> [args ...]\n"
            "       (script.py must live in the same scripts/ directory)\n"
            "   or: python run.py -m <module> [args ...]\n"
            "       (invokes venv Python with -m <module>)",
            file=sys.stderr,
        )
        return 2

    # Branch for `-m MODULE` invocation (e.g., pytest, mypy, etc.)
    if sys.argv[1] == "-m" and len(sys.argv) >= 3:
        py = ensure_venv()
        return subprocess.call([str(py), "-m", *sys.argv[2:]])

    # Standard script-lookup path
    script_name = sys.argv[1]
    script_path = SCRIPT_DIR / script_name
    if not script_path.exists():
        print(f"error: script not found in {SCRIPT_DIR}: {script_name}", file=sys.stderr)
        return 2
    if script_path.resolve().parent != SCRIPT_DIR.resolve():
        print(f"error: script must live in {SCRIPT_DIR}", file=sys.stderr)
        return 2

    py = ensure_venv()
    return subprocess.call([str(py), str(script_path), *sys.argv[2:]])


if __name__ == "__main__":
    sys.exit(main())
