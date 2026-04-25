#!/usr/bin/env python3
"""Goldstandard test runner for ontocraft ontologies.

Loads a tbox + per-class fixture file, runs the OWL-RL reasoner, evaluates
SPARQL ASK queries against `# expected:` markers in the .sparql file, and
reports RED/GREEN per class.
"""
from __future__ import annotations
import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
import rdflib
import owlrl


def load_merged_graph(tbox_path: Path, fixtures_path: Path) -> rdflib.Graph:
    """Parse tbox.ttl and fixtures.ttl, merge into a single rdflib Graph.

    The fixtures live in a separate file from the production tbox so they
    never pollute the published artifact. We merge them only at test time.
    """
    g = rdflib.Graph()
    g.parse(str(tbox_path), format="turtle")
    g.parse(str(fixtures_path), format="turtle")
    return g


@dataclass(frozen=True)
class Ask:
    """One ASK query paired with its expected boolean."""
    query: str
    expected: bool
    line_no: int


_EXPECTED_RE = re.compile(r"#\s*expected\s*:\s*(true|false)\b", re.IGNORECASE)


def parse_asks(asks_path: Path) -> list[Ask]:
    """Parse a .sparql file containing ASK queries with `# expected:` markers.

    Each ASK statement must be followed (on the same line) by a comment of
    the form `# expected: true` or `# expected: false`. Anything else raises
    ValueError — a missing marker is a test-authoring bug, not a runtime
    edge case to silently accept.

    PREFIX lines are accumulated and prepended to each ASK so every returned
    query stands alone.
    """
    text = asks_path.read_text(encoding="utf-8")
    prefix_lines: list[str] = []
    asks: list[Ask] = []
    for i, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.upper().startswith("PREFIX"):
            prefix_lines.append(line)
            continue
        if line.upper().startswith("ASK"):
            m = _EXPECTED_RE.search(raw_line)
            if not m:
                raise ValueError(
                    f"{asks_path}:{i}: ASK without `# expected: <bool>` marker"
                )
            expected = m.group(1).lower() == "true"
            # Strip the comment off the query body itself.
            query_body = raw_line.split("#", 1)[0].strip()
            full_query = "\n".join(prefix_lines + [query_body])
            asks.append(Ask(query=full_query, expected=expected, line_no=i))
    return asks


@dataclass(frozen=True)
class AskResult:
    ask: Ask
    actual: bool
    passed: bool


def reason_in_place(g: rdflib.Graph) -> None:
    """Apply OWL-RL semantics to the graph in place.

    The OWL-RL profile is intentionally limited: defined classes via
    `owl:equivalentClass` + `owl:intersectionOf` + `someValuesFrom` are
    classified, but constructs requiring full DL reasoning are not. Tasks
    later in this plan add detection for cases where a class definition
    crosses that boundary.
    """
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)


def evaluate_asks(g: rdflib.Graph, asks: list[Ask]) -> list[AskResult]:
    """Run each ASK against g, compare to expected, return results."""
    results: list[AskResult] = []
    for ask in asks:
        actual = bool(g.query(ask.query).askAnswer)
        results.append(AskResult(ask=ask, actual=actual, passed=actual == ask.expected))
    return results


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="run_tests.py",
        description="Run goldstandard ontology tests (RED/GREEN per class).",
    )
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--class", dest="class_name",
                       help="Run tests for a single named class.")
    group.add_argument("--all", action="store_true",
                       help="Run tests for all classes in tests/ directory.")
    p.add_argument("--tbox", required=False,
                   help="Path to the production tbox .ttl (defaults to repo convention).")
    p.add_argument("--tests-dir", required=False,
                   help="Directory containing <class>-fixtures.ttl + <class>-asks.sparql.")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    # Stub — implementation grows across subsequent tasks.
    print(f"[STUB] would run: class={args.class_name} all={args.all}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
