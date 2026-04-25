"""Unit tests for run_tests.py — built TDD-style with pytest."""
from __future__ import annotations
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
RUN_PY = SCRIPTS_DIR / "run.py"
FIXTURES_DIR = SCRIPTS_DIR.parent / "evals" / "fixtures" / "tdd-unit"


def run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    """Invoke run_tests.py via the run.py bootstrap wrapper."""
    return subprocess.run(
        [sys.executable, str(RUN_PY), "run_tests.py", *args],
        capture_output=True,
        text=True,
        cwd=SCRIPTS_DIR,
    )


def test_cli_help_works():
    """The tool exposes --help without crashing — proves it's invokable."""
    result = run_cli(["--help"])
    assert result.returncode == 0
    assert "--class" in result.stdout
    assert "--all" in result.stdout


def test_load_merged_graph_combines_tbox_and_fixtures():
    """Loading tbox + fixtures should produce a graph that contains triples from both."""
    from run_tests import load_merged_graph
    tbox = FIXTURES_DIR / "mini-tbox.ttl"
    fixtures = FIXTURES_DIR / "MiniClass-fixtures.ttl"
    g = load_merged_graph(tbox, fixtures)
    triples = set(g)
    # tbox contributes the class declaration
    assert any("Animal" in str(s) for s, _, _ in triples)
    # fixtures contribute the test individual
    assert any("cow_test" in str(s) for s, _, _ in triples)
    assert len(triples) > 5  # sanity
