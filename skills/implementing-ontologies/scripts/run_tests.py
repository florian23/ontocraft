#!/usr/bin/env python3
"""Goldstandard test runner for ontocraft ontologies.

Loads a tbox + per-class fixture file, runs the OWL-RL reasoner, evaluates
SPARQL ASK queries against `# expected:` markers in the .sparql file, and
reports RED/GREEN per class.
"""
from __future__ import annotations
import argparse
import sys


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
