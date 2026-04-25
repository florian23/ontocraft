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


def test_parse_asks_extracts_query_and_expected():
    """Each ASK in a .sparql file pairs with its `# expected:` marker."""
    from run_tests import parse_asks
    asks_file = FIXTURES_DIR / "MiniClass-asks.sparql"
    asks = parse_asks(asks_file)
    assert len(asks) == 2
    # First ASK
    assert asks[0].query.strip().startswith(("PREFIX", "ASK"))
    assert asks[0].expected is False
    # Second ASK
    assert asks[1].expected is True


def test_parse_asks_rejects_missing_expected_marker(tmp_path):
    """An ASK without a `# expected:` marker is a test-authoring bug — raise."""
    from run_tests import parse_asks
    p = tmp_path / "bad.sparql"
    p.write_text("PREFIX : <https://example.org/mini/>\nASK { :x a :Y }\n",
                 encoding="utf-8")
    try:
        parse_asks(p)
        assert False, "should have raised"
    except ValueError as e:
        assert "expected" in str(e).lower()


def test_evaluate_ask_baseline_passes():
    """Baseline ASKs (no inference required) evaluate correctly."""
    from run_tests import load_merged_graph, parse_asks, evaluate_asks, reason_in_place
    g = load_merged_graph(
        FIXTURES_DIR / "mini-tbox.ttl",
        FIXTURES_DIR / "MiniClass-fixtures.ttl",
    )
    reason_in_place(g)
    asks = parse_asks(FIXTURES_DIR / "MiniClass-asks.sparql")
    results = evaluate_asks(g, asks)
    assert all(r.passed for r in results), [r for r in results if not r.passed]
