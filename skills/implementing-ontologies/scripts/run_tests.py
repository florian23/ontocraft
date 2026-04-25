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


def detect_trivial_asks(fixtures_path: Path, asks: list[Ask]) -> list[Ask]:
    """Return the subset of ASKs that already pass against fixtures alone.

    These assertions test fixture content, not classification — they prove
    nothing about the ontology under test. Caller surfaces them as a WARN
    but does not fail the run; an over-zealous trivial detector would block
    legitimate sanity checks.
    """
    fixtures_only = rdflib.Graph()
    fixtures_only.parse(str(fixtures_path), format="turtle")
    trivial: list[Ask] = []
    for ask in asks:
        try:
            # Only flag positive assertions that already pass without reasoning as trivial.
            # Negative assertions (expected: false) testing absence-after-reasoning are
            # never trivial — the fixtures-only state of false is the baseline, not evidence.
            if ask.expected and bool(fixtures_only.query(ask.query).askAnswer):
                trivial.append(ask)
        except Exception:
            # Query references something only in the tbox — definitely not trivial.
            continue
    return trivial


_DL_AXIOM_QUERY = """\
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
ASK {
  <%s> owl:equivalentClass ?eq .
  ?eq owl:intersectionOf/rdf:rest*/rdf:first ?expr .
  { ?expr owl:allValuesFrom ?_ }
  UNION
  { ?expr owl:complementOf ?_ }
}
"""


def detect_owlrl_gap(g: rdflib.Graph, class_iri: str) -> bool:
    """Return True if class_iri's equivalence axiom uses constructs OWL-RL
    handles only weakly: universal restrictions, complement.

    Heuristic — false positives possible but acceptable; the INFO is advisory.
    """
    q = _DL_AXIOM_QUERY % class_iri
    try:
        return bool(g.query(q).askAnswer)
    except Exception:
        return False


def _resolve_class_iri(g: rdflib.Graph, class_name: str) -> str | None:
    """Find the IRI of a class given its local name. Returns None if not found."""
    for s in g.subjects(rdflib.RDF.type, rdflib.OWL.Class):
        s_str = str(s)
        if s_str.endswith(f"/{class_name}") or s_str.endswith(f"#{class_name}"):
            return s_str
    return None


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


def _resolve_paths(args: argparse.Namespace) -> tuple[Path, Path]:
    """Resolve tbox + tests-dir paths. v1 requires both explicitly."""
    if not args.tbox:
        raise SystemExit("[ERROR] --tbox is required")
    if not args.tests_dir:
        raise SystemExit("[ERROR] --tests-dir is required")
    return Path(args.tbox), Path(args.tests_dir)


def diff_inferred(actual: rdflib.Graph, expected: rdflib.Graph) -> list[str]:
    """Return human-readable diff of triples present in expected but not in actual.

    The diff is **directional**: expected ⊆ actual is the success criterion.
    Extra triples in actual (over-inference) are not flagged here — they often
    arise from OWL-RL closure and are normal.
    """
    actual_triples = set(actual)
    missing: list[str] = []
    for s, p, o in expected:
        if (s, p, o) not in actual_triples:
            missing.append(f"  - {_pp(s)} {_pp(p)} {_pp(o)} .")
    return missing


def _pp(node) -> str:
    """Pretty-print an rdflib node as compact form."""
    if isinstance(node, rdflib.URIRef):
        s = str(node)
        if "#" in s:
            return f":{s.rsplit('#', 1)[1]}"
        return f":{s.rsplit('/', 1)[-1]}"
    return str(node)


def _format_red(class_name: str, results: list[AskResult]) -> str:
    n_pass = sum(1 for r in results if r.passed)
    n_fail = len(results) - n_pass
    lines = [f"[RED] {class_name}  {len(results)} fixtures, "
             f"{n_pass} PASS, {n_fail} FAIL"]
    for r in results:
        if r.passed:
            continue
        last_line = r.ask.query.splitlines()[-1].strip()
        lines.append(
            f"  FAIL {last_line}  "
            f"expected={str(r.ask.expected).lower()}  "
            f"actual={str(r.actual).lower()}"
        )
    return "\n".join(lines)


def _format_green(class_name: str, results: list[AskResult]) -> str:
    return f"[GREEN] {class_name}  {len(results)}/{len(results)} PASS"


def run_class(class_name: str, tbox: Path, tests_dir: Path) -> int:
    """Run all assertions for one class. Returns the desired exit code."""
    fixtures = tests_dir / f"{class_name}-fixtures.ttl"
    asks_file = tests_dir / f"{class_name}-asks.sparql"
    expected_file = tests_dir / f"{class_name}-expected.ttl"
    if not fixtures.exists() or not asks_file.exists():
        print(f"[ERROR] Missing fixture or asks file for class {class_name}")
        return 2
    asks = parse_asks(asks_file)
    trivial = detect_trivial_asks(fixtures, asks)
    if trivial:
        print(f"[WARN] {class_name}  {len(trivial)} trivial assertion(s) detected:")
        for t in trivial:
            print(f"  WARN-LINE line {t.line_no}: passes against fixtures-only — "
                  f"not a classification test")
    g = load_merged_graph(tbox, fixtures)
    iri = _resolve_class_iri(g, class_name)
    if iri and detect_owlrl_gap(g, iri):
        print(f"[INFO] {class_name}: class axiom uses DL constructs that "
              f"OWL-RL handles only weakly. If tests fail unexpectedly, "
              f"verify with `robot reason --reasoner ELK` (Java required).")
    try:
        reason_in_place(g)
    except Exception as e:
        print(f"[ERROR] {class_name}: reasoner failed: {type(e).__name__}: {e}")
        return 3
    results = evaluate_asks(g, asks)
    asks_failed = not all(r.passed for r in results)

    diff_failed = False
    if expected_file.exists():
        expected_g = rdflib.Graph()
        expected_g.parse(str(expected_file), format="turtle")
        missing = diff_inferred(g, expected_g)
        if missing:
            diff_failed = True
            print(f"[RED-inference-diff] {class_name}  "
                  f"{len(missing)} expected triple(s) NOT inferred:")
            for line in missing:
                print(line)

    if asks_failed or diff_failed:
        if asks_failed:
            print(_format_red(class_name, results))
        return 1
    print(_format_green(class_name, results))
    return 0


def discover_classes(tests_dir: Path) -> list[str]:
    """Return class names discovered from <name>-asks.sparql files."""
    return sorted(p.stem.removesuffix("-asks") for p in tests_dir.glob("*-asks.sparql"))


def run_all(tbox: Path, tests_dir: Path) -> int:
    """Run every class in tests_dir. Returns 0 if all GREEN, 1 if any RED."""
    classes = discover_classes(tests_dir)
    if not classes:
        print(f"[WARN] No classes discovered in {tests_dir}")
        return 0
    any_red = False
    for class_name in classes:
        rc = run_class(class_name, tbox, tests_dir)
        if rc != 0:
            any_red = True
    return 1 if any_red else 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    tbox, tests_dir = _resolve_paths(args)
    if args.class_name:
        return run_class(args.class_name, tbox, tests_dir)
    if args.all:
        return run_all(tbox, tests_dir)
    return 2


if __name__ == "__main__":
    sys.exit(main())
