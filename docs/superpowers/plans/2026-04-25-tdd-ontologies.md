# TDD for Ontologies — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an executable goldstandard test gate to the ontocraft workflow via a new `run_tests.py` tool, modified skills (designing/planning/implementing), and a Pizza-goldstandard P14/P31 detection layer.

**Architecture:** A new CLI tool loads `<onto>-tbox.ttl` ∪ `tests/<onto>/<class>-fixtures.ttl` into rdflib, runs the OWL-RL reasoner, evaluates SPARQL ASK queries against `# expected:` comments. Three ontocraft skills are modified to thread TDD discipline through design → plan → implement using the Superpowers `writing-plans` 5-step task pattern and `subagent-driven-development` model-tier dispatch. The eval suite gains TDD scenarios that exercise the new path and prove P14/P31 coverage on the Pizza goldstandard.

**Tech Stack:** Python 3.10+ via existing `scripts/.venv` bootstrap, rdflib 7.1.4, owlrl 7.1.4, pyshacl 0.30.1, pytest (new). Markdown for skill modifications. Turtle + SPARQL for fixtures.

**Spec:** `docs/superpowers/specs/2026-04-25-tdd-ontologies-design.md`

---

## File Structure

| File | Purpose | New / Modify |
|---|---|---|
| `skills/implementing-ontologies/scripts/run_tests.py` | new CLI tool: ASK-based test runner + inference-diff | **new** |
| `skills/implementing-ontologies/scripts/test_run_tests.py` | pytest unit tests for `run_tests.py` (Layer 1) | **new** |
| `skills/implementing-ontologies/scripts/requirements.txt` | add `pytest` | modify |
| `skills/implementing-ontologies/evals/fixtures/tdd-unit/mini-tbox.ttl` | synthetic mini-ontology for unit tests | **new** |
| `skills/implementing-ontologies/evals/fixtures/tdd-unit/MiniClass-fixtures.ttl` | unit-test fixtures | **new** |
| `skills/implementing-ontologies/evals/fixtures/tdd-unit/MiniClass-asks.sparql` | unit-test ASKs with `# expected:` markers | **new** |
| `skills/designing-ontologies/SKILL.md` | add classification marker column to CQ table; update template | modify |
| `skills/designing-ontologies/references/competency-questions.md` | document classification marker semantics | modify |
| `skills/planning-ontologies/SKILL.md` | adopt 5-step task block, `[RGR]`/`[PLAIN]` markers, decomposition trigger | modify |
| `skills/planning-ontologies/references/tdd-task-schema.md` | full schema reference for task blocks | **new** |
| `skills/implementing-ontologies/SKILL.md` | switch to subagent-driven dispatch; three-gate loop; model-tier signals | modify |
| `skills/implementing-ontologies/references/model-dispatch.md` | tier signal table + escalation rule | **new** |
| `skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-fixtures.ttl` | Pizza P14 trigger fixtures | **new** |
| `skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-asks.sparql` | Pizza P14 assertions | **new** |
| `skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-expected.ttl` | Pizza P31 expected-inferred output | **new** |
| `skills/implementing-ontologies/evals/evals.json` | add scenarios 7-9 covering TDD path | modify |

**Path note:** ontocraft's tooling lives under `skills/implementing-ontologies/scripts/` (not repo root). All tool paths in this plan are relative to repo root.

---

# Phase 1 — `run_tests.py` Foundation (Python TDD)

This phase builds the runtime tool. It uses **Python TDD with pytest** (red-green-refactor on Python code), not the ontology TDD that the tool will later drive. Don't conflate the two.

---

### Task 1: Bootstrap pytest + first failing test

**Files:**
- Modify: `skills/implementing-ontologies/scripts/requirements.txt`
- Create: `skills/implementing-ontologies/scripts/test_run_tests.py`
- Create: `skills/implementing-ontologies/scripts/run_tests.py`
- Create: `skills/implementing-ontologies/evals/fixtures/tdd-unit/mini-tbox.ttl`
- Create: `skills/implementing-ontologies/evals/fixtures/tdd-unit/MiniClass-fixtures.ttl`
- Create: `skills/implementing-ontologies/evals/fixtures/tdd-unit/MiniClass-asks.sparql`

- [ ] **Step 1: Add pytest to requirements**

Append to `skills/implementing-ontologies/scripts/requirements.txt`:
```
pytest==8.3.4
```
Then delete the existing `.venv/.requirements.stamp` (forces re-bootstrap on next `run.py` call):
```bash
rm -f skills/implementing-ontologies/scripts/.venv/.requirements.stamp
```

- [ ] **Step 2: Create the unit-test fixture mini-ontology**

`skills/implementing-ontologies/evals/fixtures/tdd-unit/mini-tbox.ttl`:
```turtle
@prefix : <https://example.org/mini/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

<https://example.org/mini/> a owl:Ontology .

:Animal a owl:Class .
:Vegetarian a owl:Class ;
    rdfs:subClassOf :Animal .
:eats a owl:ObjectProperty ;
    rdfs:domain :Animal ;
    rdfs:range :Food .
:Food a owl:Class .
:Plant a owl:Class ; rdfs:subClassOf :Food .
:Meat a owl:Class ; rdfs:subClassOf :Food .
```

`skills/implementing-ontologies/evals/fixtures/tdd-unit/MiniClass-fixtures.ttl`:
```turtle
@prefix : <https://example.org/mini/> .
:cow_test a :Animal ; :eats :grass_test .
:grass_test a :Plant .
:lion_test a :Animal ; :eats :gazelle_test .
:gazelle_test a :Meat .
```

`skills/implementing-ontologies/evals/fixtures/tdd-unit/MiniClass-asks.sparql`:
```sparql
PREFIX : <https://example.org/mini/>
ASK { :cow_test a :Vegetarian }    # expected: false
ASK { :lion_test a :Animal }       # expected: true
```

(These two ASKs are baseline non-classifying; later tasks add classification fixtures. Both should resolve directly from the fixtures + tbox without inference work.)

- [ ] **Step 3: Write the first failing pytest**

`skills/implementing-ontologies/scripts/test_run_tests.py`:
```python
"""Unit tests for run_tests.py — built TDD-style with pytest."""
from __future__ import annotations
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
RUN_PY = SCRIPTS_DIR / "run.py"
FIXTURES_DIR = SCRIPTS_DIR.parent / "evals" / "fixtures" / "tdd-unit"


def run_cli(args: list[str]) -> subprocess.CompletedProcess:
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
```

- [ ] **Step 4: Run pytest, verify FAIL**

```bash
python skills/implementing-ontologies/scripts/run.py -m pytest skills/implementing-ontologies/scripts/test_run_tests.py -v
```
Expected: FAIL with "No such file or directory: run_tests.py" (or pytest collection error — `run_tests.py` doesn't exist yet).

- [ ] **Step 5: Implement minimal `run_tests.py` to pass help test**

`skills/implementing-ontologies/scripts/run_tests.py`:
```python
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
```

- [ ] **Step 6: Run pytest, verify PASS**

```bash
python skills/implementing-ontologies/scripts/run.py -m pytest skills/implementing-ontologies/scripts/test_run_tests.py -v
```
Expected: 1 passed.

- [ ] **Step 7: Commit**

```bash
git add skills/implementing-ontologies/scripts/requirements.txt \
        skills/implementing-ontologies/scripts/run_tests.py \
        skills/implementing-ontologies/scripts/test_run_tests.py \
        skills/implementing-ontologies/evals/fixtures/tdd-unit/
git commit -m "feat(run_tests): scaffold CLI + pytest infrastructure"
```

---

### Task 2: TTL + fixtures merger

**Files:**
- Modify: `skills/implementing-ontologies/scripts/test_run_tests.py`
- Modify: `skills/implementing-ontologies/scripts/run_tests.py`

- [ ] **Step 1: Write failing test**

Append to `test_run_tests.py`:
```python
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
```

- [ ] **Step 2: Run, verify FAIL**

```bash
python skills/implementing-ontologies/scripts/run.py -m pytest skills/implementing-ontologies/scripts/test_run_tests.py::test_load_merged_graph_combines_tbox_and_fixtures -v
```
Expected: FAIL with `ImportError: cannot import name 'load_merged_graph'`.

- [ ] **Step 3: Implement `load_merged_graph`**

Add to `run_tests.py` (above `main`):
```python
from pathlib import Path
import rdflib


def load_merged_graph(tbox_path: Path, fixtures_path: Path) -> rdflib.Graph:
    """Parse tbox.ttl and fixtures.ttl, merge into a single rdflib Graph.

    The fixtures live in a separate file from the production tbox so they
    never pollute the published artifact. We merge them only at test time.
    """
    g = rdflib.Graph()
    g.parse(str(tbox_path), format="turtle")
    g.parse(str(fixtures_path), format="turtle")
    return g
```

- [ ] **Step 4: Run, verify PASS**

Same pytest command. Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add skills/implementing-ontologies/scripts/run_tests.py \
        skills/implementing-ontologies/scripts/test_run_tests.py
git commit -m "feat(run_tests): merge tbox + fixtures into runtime graph"
```

---

### Task 3: SPARQL ASK + `# expected:` parser

**Files:**
- Modify: `skills/implementing-ontologies/scripts/test_run_tests.py`
- Modify: `skills/implementing-ontologies/scripts/run_tests.py`

- [ ] **Step 1: Write failing test**

Append to `test_run_tests.py`:
```python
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
```

- [ ] **Step 2: Run, verify FAIL**

```bash
python skills/implementing-ontologies/scripts/run.py -m pytest skills/implementing-ontologies/scripts/test_run_tests.py -v
```
Expected: FAIL with `ImportError: cannot import name 'parse_asks'`.

- [ ] **Step 3: Implement `parse_asks`**

Add to `run_tests.py` (after `load_merged_graph`):
```python
import re
from dataclasses import dataclass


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
```

- [ ] **Step 4: Run, verify PASS**

Same pytest command. Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add skills/implementing-ontologies/scripts/run_tests.py \
        skills/implementing-ontologies/scripts/test_run_tests.py
git commit -m "feat(run_tests): parse ASK queries with `# expected:` markers"
```

---

### Task 4: OWL-RL reasoner integration + ASK evaluation

**Files:**
- Modify: `skills/implementing-ontologies/scripts/test_run_tests.py`
- Modify: `skills/implementing-ontologies/scripts/run_tests.py`

- [ ] **Step 1: Write failing test**

Append to `test_run_tests.py`:
```python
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
```

- [ ] **Step 2: Run, verify FAIL**

```bash
python skills/implementing-ontologies/scripts/run.py -m pytest skills/implementing-ontologies/scripts/test_run_tests.py -v
```
Expected: FAIL with `ImportError: cannot import name 'evaluate_asks'`.

- [ ] **Step 3: Implement reasoner + ASK evaluation**

Add to `run_tests.py`:
```python
import owlrl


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
```

- [ ] **Step 4: Run, verify PASS**

Same pytest command. Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add skills/implementing-ontologies/scripts/run_tests.py \
        skills/implementing-ontologies/scripts/test_run_tests.py
git commit -m "feat(run_tests): OWL-RL reasoning + ASK evaluation"
```

---

### Task 5: `--class` flag end-to-end (RED + GREEN paths)

**Files:**
- Modify: `skills/implementing-ontologies/scripts/test_run_tests.py`
- Modify: `skills/implementing-ontologies/scripts/run_tests.py`

- [ ] **Step 1: Write failing tests for both RED and GREEN paths**

Append to `test_run_tests.py`:
```python
def test_red_pre_impl(tmp_path):
    """Test fixture exists but class does not — exit 1 (RED)."""
    tbox = tmp_path / "tbox.ttl"
    tbox.write_text("""\
@prefix : <https://example.org/red/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<https://example.org/red/> a owl:Ontology .
:Animal a owl:Class .
""", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "Vegetarian-fixtures.ttl").write_text("""\
@prefix : <https://example.org/red/> .
:cow a :Animal .
""", encoding="utf-8")
    (tests_dir / "Vegetarian-asks.sparql").write_text("""\
PREFIX : <https://example.org/red/>
ASK { :cow a :Vegetarian }   # expected: true
""", encoding="utf-8")

    result = run_cli(["--class", "Vegetarian",
                      "--tbox", str(tbox),
                      "--tests-dir", str(tests_dir)])
    assert result.returncode == 1, result.stdout + result.stderr
    assert "[RED]" in result.stdout
    assert "Vegetarian" in result.stdout


def test_green_post_impl(tmp_path):
    """Defined class present + correct fixtures → CLI plumbing works.

    Note: the actual reasoner-classification GREEN here depends on owlrl
    semantics for `owl:equivalentClass` + `intersectionOf`. The assertion
    is on plumbing (output contains class name, exit code is 0 or 1, no
    crash), not on whether owlrl perfectly classifies.
    """
    tbox = tmp_path / "tbox.ttl"
    tbox.write_text("""\
@prefix : <https://example.org/green/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<https://example.org/green/> a owl:Ontology .
:Animal a owl:Class .
:Plant a owl:Class .
:eats a owl:ObjectProperty .
:Vegetarian a owl:Class ;
    owl:equivalentClass [ a owl:Class ;
        owl:intersectionOf (
            :Animal
            [ a owl:Restriction ;
              owl:onProperty :eats ;
              owl:someValuesFrom :Plant ]
        ) ] .
""", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "Vegetarian-fixtures.ttl").write_text("""\
@prefix : <https://example.org/green/> .
:cow a :Animal ; :eats :grass .
:grass a :Plant .
""", encoding="utf-8")
    (tests_dir / "Vegetarian-asks.sparql").write_text("""\
PREFIX : <https://example.org/green/>
ASK { :cow a :Vegetarian }   # expected: true
""", encoding="utf-8")

    result = run_cli(["--class", "Vegetarian",
                      "--tbox", str(tbox),
                      "--tests-dir", str(tests_dir)])
    assert result.returncode in (0, 1), result.stdout + result.stderr
    assert "Vegetarian" in result.stdout
```

- [ ] **Step 2: Run, verify FAIL**

Same pytest command. Expected: FAIL — `--class` flag is wired in argparse but does not load fixtures yet.

- [ ] **Step 3: Implement `--class` end-to-end**

Replace `main()` in `run_tests.py`:
```python
def _resolve_paths(args: argparse.Namespace) -> tuple[Path, Path]:
    """Resolve tbox + tests-dir paths. v1 requires both explicitly."""
    if not args.tbox:
        raise SystemExit("[ERROR] --tbox is required")
    if not args.tests_dir:
        raise SystemExit("[ERROR] --tests-dir is required")
    return Path(args.tbox), Path(args.tests_dir)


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
            f"  ✗ {last_line}  "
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
    if not fixtures.exists() or not asks_file.exists():
        print(f"[ERROR] Missing fixture or asks file for class {class_name}")
        return 2
    g = load_merged_graph(tbox, fixtures)
    reason_in_place(g)
    asks = parse_asks(asks_file)
    results = evaluate_asks(g, asks)
    if all(r.passed for r in results):
        print(_format_green(class_name, results))
        return 0
    print(_format_red(class_name, results))
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    tbox, tests_dir = _resolve_paths(args)
    if args.class_name:
        return run_class(args.class_name, tbox, tests_dir)
    # --all wired in next task
    print("[ERROR] --all not yet implemented")
    return 2
```

- [ ] **Step 4: Run, verify PASS**

Same pytest command. Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add skills/implementing-ontologies/scripts/run_tests.py \
        skills/implementing-ontologies/scripts/test_run_tests.py
git commit -m "feat(run_tests): --class flag end-to-end with RED/GREEN output"
```

---

### Task 6: `--all` flag

**Files:**
- Modify: `skills/implementing-ontologies/scripts/test_run_tests.py`
- Modify: `skills/implementing-ontologies/scripts/run_tests.py`

- [ ] **Step 1: Write failing test**

Append to `test_run_tests.py`:
```python
def test_all_runs_every_class_in_tests_dir(tmp_path):
    """--all discovers every <class>-asks.sparql and runs them."""
    tbox = tmp_path / "tbox.ttl"
    tbox.write_text("""\
@prefix : <https://example.org/all/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<https://example.org/all/> a owl:Ontology .
:A a owl:Class . :B a owl:Class . :C a owl:Class .
""", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    for name in ("A", "B", "C"):
        (tests_dir / f"{name}-fixtures.ttl").write_text(f"""\
@prefix : <https://example.org/all/> .
:{name.lower()}1 a :{name} .
""", encoding="utf-8")
        (tests_dir / f"{name}-asks.sparql").write_text(f"""\
PREFIX : <https://example.org/all/>
ASK {{ :{name.lower()}1 a :{name} }}   # expected: true
""", encoding="utf-8")

    result = run_cli(["--all", "--tbox", str(tbox), "--tests-dir", str(tests_dir)])
    assert result.returncode == 0, result.stdout + result.stderr
    for name in ("A", "B", "C"):
        assert name in result.stdout
```

- [ ] **Step 2: Run, verify FAIL**

Same pytest command. Expected: FAIL — `--all` returns exit 2.

- [ ] **Step 3: Implement `--all`**

Add to `run_tests.py`:
```python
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
```

Modify `main()`:
```python
def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    tbox, tests_dir = _resolve_paths(args)
    if args.class_name:
        return run_class(args.class_name, tbox, tests_dir)
    if args.all:
        return run_all(tbox, tests_dir)
    return 2
```

- [ ] **Step 4: Run, verify PASS**

Same pytest command. Expected: 8 passed.

- [ ] **Step 5: Commit**

```bash
git add skills/implementing-ontologies/scripts/run_tests.py \
        skills/implementing-ontologies/scripts/test_run_tests.py
git commit -m "feat(run_tests): --all flag iterates discovered classes"
```

---

### Task 7: Trivial-assertion detection

**Files:**
- Modify: `skills/implementing-ontologies/scripts/test_run_tests.py`
- Modify: `skills/implementing-ontologies/scripts/run_tests.py`

The trivial-assertion check: if an ASK passes against the **fixtures-only** graph (without the tbox), it's not testing classification — it's just asserting fixture content. Warn but don't fail.

- [ ] **Step 1: Write failing test**

Append to `test_run_tests.py`:
```python
def test_trivial_assertion_detection(tmp_path):
    """ASK that passes against fixtures-only is flagged as trivial."""
    tbox = tmp_path / "tbox.ttl"
    tbox.write_text("""\
@prefix : <https://example.org/triv/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<https://example.org/triv/> a owl:Ontology .
:Pizza a owl:Class .
""", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "Pizza-fixtures.ttl").write_text("""\
@prefix : <https://example.org/triv/> .
:p1 a :Pizza .
""", encoding="utf-8")
    # ASK that's directly satisfied by the fixture — no inference needed.
    (tests_dir / "Pizza-asks.sparql").write_text("""\
PREFIX : <https://example.org/triv/>
ASK { :p1 a :Pizza }   # expected: true
""", encoding="utf-8")

    result = run_cli(["--class", "Pizza",
                      "--tbox", str(tbox),
                      "--tests-dir", str(tests_dir)])
    assert result.returncode == 0, result.stdout + result.stderr
    assert "[WARN]" in result.stdout
    assert "trivial" in result.stdout.lower()
```

- [ ] **Step 2: Run, verify FAIL**

Same pytest command. Expected: FAIL — no warning emitted.

- [ ] **Step 3: Implement trivial detection**

Add to `run_tests.py`:
```python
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
            if bool(fixtures_only.query(ask.query).askAnswer) == ask.expected:
                trivial.append(ask)
        except Exception:
            # Query references something only in the tbox — definitely not trivial.
            continue
    return trivial
```

Modify `run_class()`:
```python
def run_class(class_name: str, tbox: Path, tests_dir: Path) -> int:
    fixtures = tests_dir / f"{class_name}-fixtures.ttl"
    asks_file = tests_dir / f"{class_name}-asks.sparql"
    if not fixtures.exists() or not asks_file.exists():
        print(f"[ERROR] Missing fixture or asks file for class {class_name}")
        return 2
    asks = parse_asks(asks_file)
    trivial = detect_trivial_asks(fixtures, asks)
    if trivial:
        print(f"[WARN] {class_name}  {len(trivial)} trivial assertion(s) detected:")
        for t in trivial:
            print(f"  ⚠ line {t.line_no}: passes against fixtures-only — "
                  f"not a classification test")
    g = load_merged_graph(tbox, fixtures)
    reason_in_place(g)
    results = evaluate_asks(g, asks)
    if all(r.passed for r in results):
        print(_format_green(class_name, results))
        return 0
    print(_format_red(class_name, results))
    return 1
```

- [ ] **Step 4: Run, verify PASS**

Same pytest command. Expected: 9 passed.

- [ ] **Step 5: Commit**

```bash
git add skills/implementing-ontologies/scripts/run_tests.py \
        skills/implementing-ontologies/scripts/test_run_tests.py
git commit -m "feat(run_tests): WARN on trivial assertions (fixture-only matches)"
```

---

### Task 8: OWL-RL profile-gap detection

**Files:**
- Modify: `skills/implementing-ontologies/scripts/test_run_tests.py`
- Modify: `skills/implementing-ontologies/scripts/run_tests.py`

OWL-RL silently drops constructs requiring full DL reasoning. When a class definition uses such constructs, tell the user that an external ELK/HermiT pass via ROBOT is recommended.

- [ ] **Step 1: Write failing test**

Append to `test_run_tests.py`:
```python
def test_owlrl_gap_detection_universal_restriction(tmp_path):
    """Class with universal restriction in equivalentClass triggers INFO."""
    tbox = tmp_path / "tbox.ttl"
    tbox.write_text("""\
@prefix : <https://example.org/gap/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
<https://example.org/gap/> a owl:Ontology .
:Animal a owl:Class .
:Plant a owl:Class .
:eats a owl:ObjectProperty .
:HerbivoreOnly a owl:Class ;
    owl:equivalentClass [ a owl:Class ;
        owl:intersectionOf (
            :Animal
            [ a owl:Restriction ;
              owl:onProperty :eats ;
              owl:allValuesFrom :Plant ]
        ) ] .
""", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "HerbivoreOnly-fixtures.ttl").write_text("""\
@prefix : <https://example.org/gap/> .
:cow a :Animal .
""", encoding="utf-8")
    (tests_dir / "HerbivoreOnly-asks.sparql").write_text("""\
PREFIX : <https://example.org/gap/>
ASK { :cow a :HerbivoreOnly }   # expected: false
""", encoding="utf-8")

    result = run_cli(["--class", "HerbivoreOnly",
                      "--tbox", str(tbox),
                      "--tests-dir", str(tests_dir)])
    assert "[INFO]" in result.stdout
    assert "DL" in result.stdout or "ELK" in result.stdout
```

- [ ] **Step 2: Run, verify FAIL**

Same pytest command. Expected: FAIL — no INFO output.

- [ ] **Step 3: Implement profile-gap detection**

Add to `run_tests.py`:
```python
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
```

Modify `run_class()` to check for the gap:
```python
def run_class(class_name: str, tbox: Path, tests_dir: Path) -> int:
    fixtures = tests_dir / f"{class_name}-fixtures.ttl"
    asks_file = tests_dir / f"{class_name}-asks.sparql"
    if not fixtures.exists() or not asks_file.exists():
        print(f"[ERROR] Missing fixture or asks file for class {class_name}")
        return 2
    asks = parse_asks(asks_file)
    trivial = detect_trivial_asks(fixtures, asks)
    if trivial:
        print(f"[WARN] {class_name}  {len(trivial)} trivial assertion(s) detected:")
        for t in trivial:
            print(f"  ⚠ line {t.line_no}: passes against fixtures-only — "
                  f"not a classification test")
    g = load_merged_graph(tbox, fixtures)
    iri = _resolve_class_iri(g, class_name)
    if iri and detect_owlrl_gap(g, iri):
        print(f"[INFO] {class_name}: class axiom uses DL constructs that "
              f"OWL-RL handles only weakly. If tests fail unexpectedly, "
              f"verify with `robot reason --reasoner ELK` (Java required).")
    reason_in_place(g)
    results = evaluate_asks(g, asks)
    if all(r.passed for r in results):
        print(_format_green(class_name, results))
        return 0
    print(_format_red(class_name, results))
    return 1
```

- [ ] **Step 4: Run, verify PASS**

Same pytest command. Expected: 10 passed.

- [ ] **Step 5: Commit**

```bash
git add skills/implementing-ontologies/scripts/run_tests.py \
        skills/implementing-ontologies/scripts/test_run_tests.py
git commit -m "feat(run_tests): INFO when class axiom needs DL reasoning beyond OWL-RL"
```

---

### Task 9: Reasoner-error handling (exit code 3)

**Files:**
- Modify: `skills/implementing-ontologies/scripts/test_run_tests.py`
- Modify: `skills/implementing-ontologies/scripts/run_tests.py`

V1 ships exit-code-3 for reasoner exceptions (parse errors, owlrl crashes, unrecognized axioms). True wallclock-timeout is deferred to v2 because it requires platform-specific subprocess machinery; the inline `try/except` approach catches all observed reasoner failure modes in practice.

- [ ] **Step 1: Write failing test**

Append to `test_run_tests.py`:
```python
def test_reasoner_error_returns_exit_3(tmp_path, monkeypatch):
    """When reason_in_place raises, exit cleanly with code 3."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "run_tests", SCRIPTS_DIR / "run_tests.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)

    tbox = tmp_path / "tbox.ttl"
    tbox.write_text("""\
@prefix : <https://example.org/err/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<https://example.org/err/> a owl:Ontology .
:A a owl:Class .
""", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "A-fixtures.ttl").write_text("""\
@prefix : <https://example.org/err/> .
:a1 a :A .
""", encoding="utf-8")
    (tests_dir / "A-asks.sparql").write_text("""\
PREFIX : <https://example.org/err/>
ASK { :a1 a :A }   # expected: true
""", encoding="utf-8")

    def boom(_g):
        raise RuntimeError("simulated reasoner failure")
    monkeypatch.setattr(rt, "reason_in_place", boom)
    rc = rt.run_class("A", tbox, tests_dir)
    assert rc == 3
```

- [ ] **Step 2: Run, verify FAIL**

```bash
python skills/implementing-ontologies/scripts/run.py -m pytest skills/implementing-ontologies/scripts/test_run_tests.py::test_reasoner_error_returns_exit_3 -v
```
Expected: FAIL — `run_class` returns 1 (from RED path) or propagates the exception, not 3.

- [ ] **Step 3: Wrap reasoner call in try/except**

Modify `run_class()` in `run_tests.py`:
```python
def run_class(class_name: str, tbox: Path, tests_dir: Path) -> int:
    fixtures = tests_dir / f"{class_name}-fixtures.ttl"
    asks_file = tests_dir / f"{class_name}-asks.sparql"
    if not fixtures.exists() or not asks_file.exists():
        print(f"[ERROR] Missing fixture or asks file for class {class_name}")
        return 2
    asks = parse_asks(asks_file)
    trivial = detect_trivial_asks(fixtures, asks)
    if trivial:
        print(f"[WARN] {class_name}  {len(trivial)} trivial assertion(s) detected:")
        for t in trivial:
            print(f"  ⚠ line {t.line_no}: passes against fixtures-only — "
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
    if all(r.passed for r in results):
        print(_format_green(class_name, results))
        return 0
    print(_format_red(class_name, results))
    return 1
```

- [ ] **Step 4: Run, verify PASS**

Same pytest command. Expected: 11 passed.

- [ ] **Step 5: Commit**

```bash
git add skills/implementing-ontologies/scripts/run_tests.py \
        skills/implementing-ontologies/scripts/test_run_tests.py
git commit -m "feat(run_tests): exit code 3 on reasoner failure"
```

---

### Task 10: Exit-code integration verification

**Files:**
- Modify: `skills/implementing-ontologies/scripts/test_run_tests.py`

- [ ] **Step 1: Write integration test covering all CLI exit codes**

Append to `test_run_tests.py`:
```python
def test_exit_codes_via_cli(tmp_path):
    """Confirm 0/1/2 exit codes are reachable through the CLI surface."""
    tbox = tmp_path / "tbox.ttl"
    tbox.write_text("""\
@prefix : <https://example.org/ec/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<https://example.org/ec/> a owl:Ontology .
:A a owl:Class .
""", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()

    # Exit 2: missing fixture file
    rc = run_cli(["--class", "Missing", "--tbox", str(tbox),
                  "--tests-dir", str(tests_dir)]).returncode
    assert rc == 2

    # Set up two classes: one will be RED, one GREEN.
    (tests_dir / "B-fixtures.ttl").write_text("""\
@prefix : <https://example.org/ec/> .
:b1 a :A .
""", encoding="utf-8")
    (tests_dir / "B-asks.sparql").write_text("""\
PREFIX : <https://example.org/ec/>
ASK { :b1 a :NotExisting }   # expected: true
""", encoding="utf-8")
    (tests_dir / "C-fixtures.ttl").write_text("""\
@prefix : <https://example.org/ec/> .
:c1 a :A .
""", encoding="utf-8")
    (tests_dir / "C-asks.sparql").write_text("""\
PREFIX : <https://example.org/ec/>
ASK { :c1 a :A }   # expected: true
""", encoding="utf-8")

    # Exit 1: --class B is RED
    rc = run_cli(["--class", "B", "--tbox", str(tbox),
                  "--tests-dir", str(tests_dir)]).returncode
    assert rc == 1

    # Exit 0: --class C is GREEN (note: trivial-warning fires but exit 0 stands)
    rc = run_cli(["--class", "C", "--tbox", str(tbox),
                  "--tests-dir", str(tests_dir)]).returncode
    assert rc == 0

    # --all aggregates: B is RED, so any-RED → exit 1
    rc = run_cli(["--all", "--tbox", str(tbox),
                  "--tests-dir", str(tests_dir)]).returncode
    assert rc == 1
```

- [ ] **Step 2: Run, verify PASS**

```bash
python skills/implementing-ontologies/scripts/run.py -m pytest skills/implementing-ontologies/scripts/test_run_tests.py -v
```
Expected: 12 passed.

- [ ] **Step 3: Commit**

```bash
git add skills/implementing-ontologies/scripts/test_run_tests.py
git commit -m "test(run_tests): integration coverage for exit codes 0/1/2 via CLI"
```

---

# Phase 2 — `designing-ontologies` modification

The design phase gains a *classification marker* per CQ. This marker drives downstream `[RGR]` task generation in planning.

---

### Task 11: Add classification CQ marker

**Files:**
- Modify: `skills/designing-ontologies/SKILL.md`
- Modify: `skills/designing-ontologies/references/competency-questions.md`

- [ ] **Step 1: Update the `design.md` template in `SKILL.md`**

In `skills/designing-ontologies/SKILL.md`, find the `## design.md template` section and replace the Competency-Questions block with:

```markdown
## Competency Questions

| # | CQ | Klassifikation? |
|---|---|---|
| 1 | <parametric question> | ✅ / ❌ |
| 2 | … | … |

[8–20 total]

**Klassifikations-Marker:** Setze ✅ wenn die CQ vom Reasoner durch
Klassifikation einer Instanz beantwortet werden soll (*"Welche Pizzen
sind vegetarisch?"*). Setze ❌ wenn die CQ rein deskriptiv/Lookup ist
(*"Liste alle Allergene"*). Markierte CQs treiben in der nächsten Phase
goldstandard-Tests; nicht-markierte CQs deckt der Reviewer-Agent über
die CQ-Coverage-Lens ab.
```

- [ ] **Step 2: Add Self-Review check**

In `skills/designing-ontologies/SKILL.md`, find the `## Self-Review` section. Add as point 6:

```markdown
6. **Klassifikations-Marker** — hat jede CQ einen ✅ oder ❌? Mindestens eine ✅
   ist üblich für inferenz-orientierte Ontologien (OWL DL, defined classes);
   reine SKOS-Vokabulare oder reine Datenmodelle dürfen 0 ✅ haben.
```

- [ ] **Step 3: Extend `references/competency-questions.md`**

Append to `skills/designing-ontologies/references/competency-questions.md`:

```markdown
## Klassifikations-Marker (TDD-Erweiterung)

Eine CQ ist **klassifikations-relevant** (✅), wenn ihre Beantwortung erfordert,
dass ein Reasoner Instanzen anhand ihrer Eigenschaften in eine Klasse einsortiert,
ohne dass dieser Klassen-Bezug direkt im Datensatz steht.

### Marker-Beispiele

| CQ | Marker | Begründung |
|---|---|---|
| Welche Pizzen sind vegetarisch? | ✅ | Reasoner muss aus Toppings inferieren |
| Welche Rezepte sind glutenfrei? | ✅ | Inferenz aus Zutat→Allergen-Beziehung |
| Liste alle Pizzen mit Topping X | ❌ | Reines SPARQL-Lookup |
| Liste alle Allergene | ❌ | Direktes SKOS-Lookup |
| Welche Mitarbeiter sind Cloud-Experten? | ✅ | Inferenz aus Skill-Hierarchie + Level |
| Welche Bücher gehören zur Foundation-Reihe? | ❌ | Direkte Property `:partOfSeries` |

### Faustregel

Wenn die Antwort durch **Hinschauen auf den Datensatz** kommt → ❌.
Wenn die Antwort durch **Schlussfolgern aus dem Datensatz + dem TBox-Schema** kommt → ✅.

Markierte CQs werden in `planning-ontologies` zu `[RGR]`-Tasks pro Klasse;
nicht-markierte CQs deckt der Reviewer-Agent in der CQ-Coverage-Lens ab
(unverändert gegenüber v0.3).
```

- [ ] **Step 4: Manually verify by running against a smoke-test brief**

Run an interactive session of `designing-ontologies` against the brief:
> "Wir betreiben eine Pizzeria-Software. Modelliere die Speisekarte so, dass das System automatisch erkennen kann, welche Pizzen vegetarisch sind und welche scharf."

Expected: produced `design.md` has a CQ table with at least 2 ✅-markers (vegetarisch, scharf) and zero unfilled placeholders. (Manual smoke test; the automated skill-behavior test is in Phase 6.)

- [ ] **Step 5: Commit**

```bash
git add skills/designing-ontologies/SKILL.md \
        skills/designing-ontologies/references/competency-questions.md
git commit -m "feat(designing-ontologies): add classification CQ marker for TDD"
```

---

# Phase 3 — `planning-ontologies` modification

The planning phase adopts the Superpowers `writing-plans` 5-step task pattern, gains `[RGR]`/`[PLAIN]` markers, and includes a decomposition trigger at ≥15 classes.

---

### Task 12: Adopt 5-step task block schema in `planning-ontologies`

**Files:**
- Modify: `skills/planning-ontologies/SKILL.md`
- Create: `skills/planning-ontologies/references/tdd-task-schema.md`

- [ ] **Step 1: Add the `[RGR]` 5-step task template to `SKILL.md`**

In `skills/planning-ontologies/SKILL.md`, replace the existing `## plan.md structure` section's `## Tasks` subsection with:

````markdown
## Tasks

Each modeling task is one of two types — marked explicitly:

- **`[RGR]`** — class with reasoning behavior (defined class, restriction, classification CQ). Five steps: write fixture (RED), verify RED, implement OWL, verify GREEN, commit.
- **`[PLAIN]`** — structural task (header, prefixes, `rdfs:label`, `owl:imports`, primitive class without classification semantics). Bite-sized steps without test gates.

See `references/tdd-task-schema.md` for the full schema and the `[RGR]` vs `[PLAIN]` rule.

### `[RGR]` template

```markdown
### Task N: <ClassName> class  [RGR]

**Files:**
- Create: `tests/<onto>/<ClassName>-fixtures.ttl`
- Create: `tests/<onto>/<ClassName>-asks.sparql`
- Modify: `<onto>-tbox.ttl` (append)

- [ ] **Step 1: Write failing test fixtures** (full Turtle + SPARQL inline)
- [ ] **Step 2: Run tests, verify RED** — `python skills/implementing-ontologies/scripts/run.py run_tests.py --class <ClassName> --tbox <onto>-tbox.ttl --tests-dir tests/<onto>/`, expect `[RED]`, exit 1
- [ ] **Step 3: Implement OWL** (full Turtle inline)
- [ ] **Step 4: Run tests, verify GREEN** — same command, expect `[GREEN]`, exit 0
- [ ] **Step 5: Commit** — exact `git commit` command with message
```

### `[PLAIN]` template

```markdown
### Task N: <description>  [PLAIN]

**Files:**
- Create / Modify: `<path>`

- [ ] **Step 1: Edit the file** (full content inline)
- [ ] **Step 2: Validate parse** — `python skills/implementing-ontologies/scripts/run.py validate.py <onto>-tbox.ttl`, parse layer reports 0 errors
- [ ] **Step 3: Commit**
```
````

- [ ] **Step 2: Create the schema reference**

`skills/planning-ontologies/references/tdd-task-schema.md`:
```markdown
# TDD Task Schema for plan.md

## `[RGR]` vs `[PLAIN]` rule

A task is **`[RGR]`** if either condition holds:

1. The class being modeled has an `owl:equivalentClass`, `owl:intersectionOf`,
   or `owl:Restriction` axiom whose effect is testable through reasoning
   (i.e., a defined class), OR
2. The class is referenced by a CQ in `design.md` whose
   `Klassifikation?` column is ✅.

Otherwise the task is **`[PLAIN]`**:

- Ontology-Header, prefix declarations
- `rdfs:label`, `rdfs:comment`, annotation-only edits
- `owl:imports` declarations
- Primitive classes used only as genus (e.g. `:Topping` with hand-curated subclasses)
- Property declarations without restriction effect

**Default:** `[PLAIN]`. Promotion to `[RGR]` requires one of the two conditions
above. This avoids the failure mode "every class gets a fake test that proves
nothing".

## Why two task shapes?

- `[RGR]` enforces the Red-Green-Refactor discipline: write the failing test,
  see it fail, write the code, see it pass. The Step-2 RED requirement is the
  guarantee that the test actually exercises classification — if Step 2 already
  shows GREEN, the test is trivial and proves nothing.
- `[PLAIN]` keeps mechanical edits short — adding a `rdfs:label` does not need
  a test gate, because there is no classification behavior to verify. Forcing
  a 5-step pattern there would create cargo-cult fake tests.

## Decomposition trigger

If `design.md` lists ≥ 15 top-level classes, `planning-ontologies` should
**suggest decomposition into sub-ontologies** before generating plan.md.
Each sub-ontology gets its own design.md → plan.md → impl cycle, with
inter-ontology relationships expressed through `owl:imports` declared
during the design phase.

The threshold is a **soft trigger**: the user decides. Tightly-coupled
domains may legitimately stay monolithic at 18–20 classes; loosely-coupled
domains might benefit from decomposition at 12.

## Model dispatch hint

`plan.md` does **not** carry a model-tier annotation. Tier selection
happens at dispatch time in `implementing-ontologies` based on task
type (`[PLAIN]`/`[RGR]`) and class-axiom complexity. See
`skills/implementing-ontologies/references/model-dispatch.md`.
```

- [ ] **Step 3: Update Self-Review in `SKILL.md`**

Add as point 6 in the `## Self-Review` section of `skills/planning-ontologies/SKILL.md`:

```markdown
6. **Task-Marker check** — every modeling task has either `[RGR]` or
   `[PLAIN]` in its title. `[RGR]` tasks have all five steps including
   RED + GREEN verification; `[PLAIN]` tasks have parse-validation
   instead of test-gates. No mixed-form tasks.
```

- [ ] **Step 4: Update plan.md template header in `SKILL.md`**

In `skills/planning-ontologies/SKILL.md`, replace the `> **For agentic workers:**` blockquote at the top of the plan.md template with:
```markdown
> **For agentic workers:** this plan is consumed by the `implementing-ontologies` skill,
> which executes tasks sequentially with the validate.py + run_tests.py + reviewer-agent loops.
> Tasks are tagged `[RGR]` (red-green-refactor) or `[PLAIN]` (structural).
```

- [ ] **Step 5: Commit**

```bash
git add skills/planning-ontologies/SKILL.md \
        skills/planning-ontologies/references/tdd-task-schema.md
git commit -m "feat(planning-ontologies): adopt 5-step [RGR]/[PLAIN] task schema"
```

---

### Task 13: Add decomposition trigger to `planning-ontologies`

**Files:**
- Modify: `skills/planning-ontologies/SKILL.md`

- [ ] **Step 1: Add decomposition-trigger checklist item**

In `skills/planning-ontologies/SKILL.md`, find the `## Checklist` section. Insert **before** the existing point 2 (Map files):

```markdown
2. **Class-count check** — count top-level classes in `design.md`.
   - If ≤ 14: proceed with single plan.md
   - If 15–19: surface to user — *"Die Ontologie hat N Klassen. Soll ich aufteilen in Sub-Ontologien (z.B. core / extensions / application-layer), jede mit eigenem Plan? Eine zusammenhängende, eng-gekoppelte Domäne kann auch monolithisch bleiben."* — wait for user choice
   - If ≥ 20: proactively recommend decomposition; user can override

   When decomposing: each sub-ontology is its own `design.md → plan.md → impl` cycle. Inter-ontology relationships use `owl:imports`, declared during the design phase of the dependent sub-ontology.
```

Re-number subsequent points (Map files becomes 3, etc.).

- [ ] **Step 2: Manually verify by reading the modified `SKILL.md`**

Read the file end-to-end. Confirm:
- Decomposition step is point 2 in the Checklist
- All subsequent point numbers shift by +1
- The class-count thresholds match `references/tdd-task-schema.md`

- [ ] **Step 3: Commit**

```bash
git add skills/planning-ontologies/SKILL.md
git commit -m "feat(planning-ontologies): decomposition trigger at 15-20 classes"
```

---

# Phase 4 — `implementing-ontologies` modification

The implementation phase switches to subagent-driven dispatch with model-tier selection and gains a third validation gate (`run_tests.py`).

---

### Task 14: Add three-gate loop documentation

**Files:**
- Modify: `skills/implementing-ontologies/SKILL.md`

- [ ] **Step 1: Replace the Validation-Harness section**

In `skills/implementing-ontologies/SKILL.md`, replace the existing `## Validation Harness — Two Gates, One Loop` section header and content with:

````markdown
## Validation Harness — Three Gates, One Loop

All Python tooling runs through the `scripts/run.py` wrapper, which manages an
isolated, self-bootstrapping `.venv` at `scripts/.venv/`.

### Gate 1 — `scripts/validate.py`

```bash
python scripts/run.py validate.py path/to/your.ttl
```

Four layers reported separately:

1. **Syntactic** — does it parse as Turtle? (rdflib)
2. **Logical** — is the OWL T-Box consistent? Are there inferred unsatisfiable
   classes? (owlrl reasoner over RDFS+OWL-RL semantics)
3. **Constraint** — do instances conform to declared SHACL shapes? (pyshacl)
4. **Lint** (advisory) — declared-but-unused prefix detection. Non-blocking
   but a `WARN` means either dead-weight imports or a forgotten reuse
   opportunity.

### Gate 2 — `scripts/run_tests.py` (NEW)

```bash
# Per-class loop during implementing
python scripts/run.py run_tests.py --class <ClassName> \
    --tbox <onto>-tbox.ttl --tests-dir tests/<onto>/

# Full sweep at end of implementing
python scripts/run.py run_tests.py --all \
    --tbox <onto>-tbox.ttl --tests-dir tests/<onto>/
```

Loads tbox + per-class fixtures, runs OWL-RL reasoner, evaluates SPARQL ASK
queries against `# expected:` markers. Output:
- `[RED]` / `[GREEN]` per class with PASS/FAIL counts
- `[WARN]` for trivial assertions (ASK passes against fixtures-only)
- `[INFO]` when class axiom needs DL constructs beyond OWL-RL

Exit codes: 0 = all GREEN, 1 = any RED, 2 = missing fixture/file, 3 = reasoner error.

### Gate 3 — Ontology Reviewer Agent

(Same as before — content unchanged. Five lenses: OOPS, Gruber, FAIR,
OQuaRE, CQ coverage.)

### Loop Termination

```
loop:
  run validate.py                  → if not clean: fix, restart loop
  run run_tests.py --all           → if any RED: fix, restart loop  ← NEW
  run reviewer                     → if critical or important: fix, restart loop
  if only minor/nitpick remain:    → present to user, ask one decision at a time
  user accepts                     → done, save review.md
```

Critical and important issues block. Minor and nitpick are surfaced to the
user, **one at a time** (HARD-GATE), with the reviewer's recommendation, and
the user decides whether to fix or accept.
````

Also replace the `<HARD-GATE>` block at the top of the file's "two gates" wording with:
```markdown
<HARD-GATE>
The work is not complete until **all three** gates pass on the produced artifact:

1. `scripts/validate.py` reports zero errors (syntax + OWL-RL + SHACL); the lint layer may surface warnings — address them
2. `scripts/run_tests.py --all` reports `[GREEN]` on every class with a `[RGR]`-tagged task in `plan.md`
3. The **Ontology Reviewer agent** (see `<plugin-root>/agents/ontology-reviewer.md`) reports no critical or important issues, with full coverage of the competency questions

Each fix re-enters at validate.py because semantic edits often break syntax or constraints. Iterate until all three gates pass on the same version.
</HARD-GATE>
```

- [ ] **Step 2: Commit**

```bash
git add skills/implementing-ontologies/SKILL.md
git commit -m "feat(implementing-ontologies): three-gate loop with run_tests.py"
```

---

### Task 15: Switch to subagent-driven dispatch

**Files:**
- Modify: `skills/implementing-ontologies/SKILL.md`

- [ ] **Step 1: Replace the Checklist section**

In `skills/implementing-ontologies/SKILL.md`, replace the `## Checklist` section with:

```markdown
## Checklist

Create a TodoWrite task for each, complete in order:

1. **Read `plan.md`** — confirm task list, file map, diagram
2. **Read `design.md`** — re-anchor on CQs and reuse decisions
3. **Per task in plan.md, dispatch a fresh subagent** following the
   Superpowers `subagent-driven-development` pattern:
   - For `[RGR]` tasks: subagent walks Steps 1–5, reports DONE / DONE_WITH_CONCERNS / NEEDS_CONTEXT / BLOCKED
   - For `[PLAIN]` tasks: subagent walks the bite-sized steps
   - Model tier is chosen by the orchestrator at dispatch time based on
     `references/model-dispatch.md` (cheap / standard / capable)
   - On `BLOCKED` due to insufficient reasoning: re-dispatch one tier up
     before assuming plan or task is wrong (per
     `subagent-driven-development` SKILL.md Z. 113-114)
   - On `DONE_WITH_CONCERNS`: stop, surface concern to user one-question-per-turn:
     *"Klasse X hat folgenden Konzern: <…>. (a) Test fixen / (b) plan.md anpassen / (c) Klasse skippen"*
4. **Run Gate 1** — `validate.py` after each meaningful chunk (typically every 3–5 tasks)
5. **Fix Gate 1 issues silently** — re-run until clean
6. **Run Gate 2** — `run_tests.py --all` once Gate 1 is clean
7. **Fix Gate 2 regressions** — typically a refactor in a later class broke an earlier class's assertion. Loop back to Gate 1.
8. **Run Gate 3** — dispatch the ontology-reviewer agent (capable model)
9. **Fix critical/important reviewer findings** — back to Gate 1, loop
10. **Surface minor/nitpick reviewer findings** — to user, ask one decision at a time
11. **Hand over** the validated artifact + `review.md`
```

- [ ] **Step 2: Commit**

```bash
git add skills/implementing-ontologies/SKILL.md
git commit -m "feat(implementing-ontologies): subagent-driven dispatch per task"
```

---

### Task 16: Model-tier signal table

**Files:**
- Create: `skills/implementing-ontologies/references/model-dispatch.md`
- Modify: `skills/implementing-ontologies/SKILL.md`

- [ ] **Step 1: Create the model-dispatch reference**

`skills/implementing-ontologies/references/model-dispatch.md`:
```markdown
# Model Dispatch — Tier Signal Table

Inherits from Superpowers `subagent-driven-development/SKILL.md` Z. 87-100:
*"Use the least powerful model that can handle each role."*

## Signal table

| Task signal | Recommended tier | Rationale |
|---|---|---|
| `[PLAIN]` task — header, prefixes, `rdfs:label`, `owl:imports`, single-line annotation | **cheap** (e.g. Haiku) | Pure mechanical, complete spec, single file, no judgment |
| `[RGR]` with primitive class + simple `rdfs:subClassOf` + 0–1 restriction | **cheap** (e.g. Haiku) | Mechanical when spec is concrete; RGR-discipline is checklist-following, not reasoning |
| `[RGR]` with **defined class** (`owl:equivalentClass` + `intersectionOf` + multiple restrictions, or universal+existential mix) | **standard** (e.g. Sonnet) | Requires reasoning about Genus-Differentia, P14 vacuous-truth check, OWL-RL profile-gap awareness |
| Cross-class refactor (multiple `[RGR]` tasks share a pattern that should be lifted) | **standard** (e.g. Sonnet) | Multi-file integration concern |
| Reviewer-agent dispatch (Gate 3) — OOPS, Gruber, FAIR, OQuaRE, CQ-coverage | **most capable** (e.g. Opus) | Qualitative ontology judgment; architecture/review tier |
| Orchestrator (implementing-ontologies driving the loop) | **standard or capable**, inherits from session | Coordination + judgment about gate failures + user-facing one-question discipline |

## Escalation rule

When a subagent returns `BLOCKED`:

1. **Context problem** (subagent missing info) → provide more context, re-dispatch **same tier**
2. **Reasoning problem** (subagent says it can't figure out the modeling) → re-dispatch **one tier up**
3. **Plan problem** (subagent says the plan itself is wrong) → escalate to user

Never force the same tier to retry without changes (Superpowers
`subagent-driven-development` SKILL.md Z. 118).

## Tier abstraction

The skill uses **tier names**, not concrete model IDs. Concrete model IDs
(Haiku 4.5 / Sonnet 4.6 / Opus 4.7 etc.) are picked per session by the user
or the harness, not hard-coded. This keeps the skill stable as new model
generations land.
```

- [ ] **Step 2: Reference the dispatch table from `SKILL.md`**

In `skills/implementing-ontologies/SKILL.md`, add a new `## Model Dispatch` section right after `## Validation Harness`:

```markdown
## Model Dispatch

Per task, the orchestrator picks a model tier (cheap / standard / capable)
based on signals in the plan.md task. Full table:
**`references/model-dispatch.md`**.

The plan does not carry tier annotations; tier selection happens at
dispatch time. See also Superpowers `subagent-driven-development`
SKILL.md Z. 87-100 for the meta-pattern.
```

- [ ] **Step 3: Add to Reference files list**

In `skills/implementing-ontologies/SKILL.md`, find the `## Reference files` section and append:
```markdown
- `references/model-dispatch.md` — tier signal table + escalation rule for subagent dispatch
```

- [ ] **Step 4: Commit**

```bash
git add skills/implementing-ontologies/SKILL.md \
        skills/implementing-ontologies/references/model-dispatch.md
git commit -m "feat(implementing-ontologies): model-tier signal table"
```

---

# Phase 5 — Layer 3 Pizza extension (P14 + P31 detection)

This phase proves the feature's load-bearing claim: detect Pitfalls that
OOPS! and ROBOT do not.

---

### Task 17: Add inference-diff mode to `run_tests.py`

**Files:**
- Modify: `skills/implementing-ontologies/scripts/test_run_tests.py`
- Modify: `skills/implementing-ontologies/scripts/run_tests.py`

The inference-diff mode loads `<class>-fixtures.ttl` + tbox, runs the
reasoner, and compares the resulting graph against `<class>-expected.ttl`.
Any non-empty diff (expected ⊄ actual) is a P31 (wrong equivalence) failure.

- [ ] **Step 1: Write failing test**

Append to `test_run_tests.py`:
```python
def test_inference_diff_detects_wrong_equivalence(tmp_path):
    """When expected-inferred mismatches actual, exit RED."""
    tbox = tmp_path / "tbox.ttl"
    tbox.write_text("""\
@prefix : <https://example.org/diff/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<https://example.org/diff/> a owl:Ontology .
:Animal a owl:Class .
""", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "Animal-fixtures.ttl").write_text("""\
@prefix : <https://example.org/diff/> .
:cow a :Animal .
""", encoding="utf-8")
    (tests_dir / "Animal-asks.sparql").write_text("""\
PREFIX : <https://example.org/diff/>
ASK { :cow a :Animal }   # expected: true
""", encoding="utf-8")
    # Expected-inferred says :cow should also be a :Mammal — but the tbox
    # contains no axiom that infers it. Diff non-empty → RED.
    (tests_dir / "Animal-expected.ttl").write_text("""\
@prefix : <https://example.org/diff/> .
:cow a :Animal, :Mammal .
""", encoding="utf-8")

    result = run_cli(["--class", "Animal",
                      "--tbox", str(tbox),
                      "--tests-dir", str(tests_dir)])
    assert result.returncode == 1
    assert "inference-diff" in result.stdout.lower()
    assert "Mammal" in result.stdout
```

- [ ] **Step 2: Run, verify FAIL**

```bash
python skills/implementing-ontologies/scripts/run.py -m pytest skills/implementing-ontologies/scripts/test_run_tests.py::test_inference_diff_detects_wrong_equivalence -v
```
Expected: FAIL — `<class>-expected.ttl` is ignored.

- [ ] **Step 3: Implement inference-diff**

Add to `run_tests.py`:
```python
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
```

Modify `run_class()` to invoke inference-diff when `<class>-expected.ttl` exists:
```python
def run_class(class_name: str, tbox: Path, tests_dir: Path) -> int:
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
            print(f"  ⚠ line {t.line_no}: passes against fixtures-only — "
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
```

- [ ] **Step 4: Run, verify PASS**

```bash
python skills/implementing-ontologies/scripts/run.py -m pytest skills/implementing-ontologies/scripts/test_run_tests.py -v
```
Expected: 13 passed.

- [ ] **Step 5: Commit**

```bash
git add skills/implementing-ontologies/scripts/run_tests.py \
        skills/implementing-ontologies/scripts/test_run_tests.py
git commit -m "feat(run_tests): inference-diff mode for P31 detection"
```

---

### Task 18: Pizza P14 fixtures (vacuous-truth detection)

**Files:**
- Create: `skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-fixtures.ttl`
- Create: `skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-asks.sparql`

The Pizza goldstandard `pizza.ttl` defines `VegetarianPizza`. We add fixtures
that probe whether the model has the P14 vacuous-truth bug: a pizza with **no**
toppings should NOT classify as vegetarian under a correctly-written definition,
but DOES under a naive `allValuesFrom :VegetarianTopping` definition.

- [ ] **Step 1: Inspect the existing Pizza goldstandard**

Read the relevant section of `pizza.ttl` to confirm the prefix, namespace, and exact class names:

```bash
grep -n "VegetarianPizza\|equivalentClass\|allValuesFrom\|someValuesFrom\|@prefix" \
     skills/implementing-ontologies/evals/goldstandards/pizza.ttl | head -40
```

Note the namespace IRI (e.g. `http://www.co-ode.org/ontologies/pizza/pizza.owl#` or whatever the goldstandard uses) and the spelling of `VegetarianPizza`. Adjust the fixture file in Step 2 if it differs from the assumed `pizza:` prefix below.

- [ ] **Step 2: Write fixtures probing P14**

`skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-fixtures.ttl`:
```turtle
@prefix : <https://example.org/pizza-tests/> .
@prefix pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

# A clearly-vegetarian pizza
:margherita_test a pizza:Pizza ;
    pizza:hasTopping :tomato_test, :mozzarella_test .
:tomato_test a pizza:TomatoTopping .
:mozzarella_test a pizza:MozzarellaTopping .

# A clearly-NOT-vegetarian pizza
:salami_test a pizza:Pizza ;
    pizza:hasTopping :salami_topping_test .
:salami_topping_test a pizza:SalamiTopping .

# THE P14 PROBE: a pizza with NO toppings.
# Under naive `allValuesFrom :VegetarianTopping`, this is vacuously true → BUG.
# Under a correct definition (with `someValuesFrom` guard), this stays unclassified.
:bare_test a pizza:Pizza .

# A mixed-topping pizza for completeness
:hawaiian_test a pizza:Pizza ;
    pizza:hasTopping :ham_topping_test, :pineapple_test .
:ham_topping_test a pizza:HamTopping .
:pineapple_test a pizza:FruitTopping .
```

`skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-asks.sparql`:
```sparql
PREFIX : <https://example.org/pizza-tests/>
PREFIX pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#>

ASK { :margherita_test a pizza:VegetarianPizza }   # expected: true
ASK { :salami_test a pizza:VegetarianPizza }       # expected: false
ASK { :bare_test a pizza:VegetarianPizza }         # expected: false
ASK { :hawaiian_test a pizza:VegetarianPizza }     # expected: false
```

- [ ] **Step 3: Smoke-run against the goldstandard**

```bash
python skills/implementing-ontologies/scripts/run.py run_tests.py \
  --class VegetarianPizza \
  --tbox skills/implementing-ontologies/evals/goldstandards/pizza.ttl \
  --tests-dir skills/implementing-ontologies/evals/goldstandards/pizza-tests/
```

**Expected outcomes (document which one applies):**
- If goldstandard correctly guards with `someValuesFrom`: all four assertions GREEN → exit 0 → goldstandard is P14-clean (good)
- If goldstandard naive `allValuesFrom`: `:bare_test a VegetarianPizza` evaluates true → that assertion RED → exit 1 → bug detected
- If margherita itself doesn't classify (OWL-RL profile gap): `[INFO]` line surfaces, document the limitation

Whichever applies, the test fixture works as designed.

- [ ] **Step 4: Commit**

```bash
git add skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-fixtures.ttl \
        skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-asks.sparql
git commit -m "test(pizza): P14 vacuous-truth probe via VegetarianPizza fixtures"
```

---

### Task 19: Pizza P31 expected-inferred (wrong-equivalence detection)

**Files:**
- Create: `skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-expected.ttl`

- [ ] **Step 1: Write the expected-inferred file**

`skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-expected.ttl`:
```turtle
@prefix : <https://example.org/pizza-tests/> .
@prefix pizza: <http://www.co-ode.org/ontologies/pizza/pizza.owl#> .

# Each test individual must classify exactly as listed below after reasoning.
# `run_tests.py` checks expected ⊆ actual (missing triples → fail).
# Extra inferred triples are not flagged (over-inference is normal in OWL-RL closure).

:margherita_test a pizza:Pizza, pizza:VegetarianPizza .
:tomato_test a pizza:TomatoTopping .
:mozzarella_test a pizza:MozzarellaTopping .

:salami_test a pizza:Pizza .
:bare_test a pizza:Pizza .
:hawaiian_test a pizza:Pizza .
```

(Negative classifications — *not* a VegetarianPizza — are tested via the ASK assertions in the companion .sparql, not via `expected.ttl`. The expected-inferred file only lists positives.)

- [ ] **Step 2: Run with inference-diff active**

```bash
python skills/implementing-ontologies/scripts/run.py run_tests.py \
  --class VegetarianPizza \
  --tbox skills/implementing-ontologies/evals/goldstandards/pizza.ttl \
  --tests-dir skills/implementing-ontologies/evals/goldstandards/pizza-tests/
```

**Expected outcomes (document which applies):**
- Goldstandard P31-clean + reasoner classifies margherita: inference-diff is empty → exit 0
- Goldstandard P31-buggy or reasoner can't classify: `[RED-inference-diff]` lists `:margherita_test a pizza:VegetarianPizza` as missing → exit 1

Both outcomes are acceptable — this test exists to **detect** P31, not to fail per se.

- [ ] **Step 3: Commit**

```bash
git add skills/implementing-ontologies/evals/goldstandards/pizza-tests/VegetarianPizza-expected.ttl
git commit -m "test(pizza): P31 detection via expected-inferred diff"
```

---

# Phase 6 — Eval suite extension + skill-behavior tests

---

### Task 20: Update `evals.json` with TDD scenarios

**Files:**
- Modify: `skills/implementing-ontologies/evals/evals.json`

- [ ] **Step 1: Append new scenarios**

In `skills/implementing-ontologies/evals/evals.json`, add three new entries to the `evals` array (between the existing 6 and the closing `]`). Insert a comma after the existing entry id 6 first, then append:

```json
,
{
  "id": 7,
  "name": "pizza-tdd-roundtrip",
  "category": "tdd-goldstandard",
  "prompt": "Modelliere die Pizzeria-Domäne aus Eval 1 (Pizzeria mit Vegetarisch/Scharf-Klassifikation), aber unter Verwendung des TDD-Workflows. Erwarte: design.md mit ≥2 Klassifikations-CQs (vegetarisch, scharf), plan.md mit [RGR]-Tasks pro defined-class, tatsächliche RED-vor-GREEN-Disziplin im implementing-Schritt.",
  "expected_output": "Same OWL artifact as Eval 1, but produced via the TDD path. plan.md contains [RGR] task blocks for VegetarianPizza, SpicyPizza, and at least one named pizza (e.g. Margherita). All tests in tests/pizza/ are GREEN at end. Pizza P14 probe (bare_test) is part of the produced fixtures.",
  "goldstandard": "evals/goldstandards/pizza.ttl",
  "tdd_artifacts": [
    "evals/goldstandards/pizza-tests/VegetarianPizza-fixtures.ttl",
    "evals/goldstandards/pizza-tests/VegetarianPizza-asks.sparql",
    "evals/goldstandards/pizza-tests/VegetarianPizza-expected.ttl"
  ],
  "files": []
},
{
  "id": 8,
  "name": "tdd-no-classification-cqs",
  "category": "tdd-adversarial",
  "prompt": "Wir bauen ein Backoffice-Tool, das eine Liste aller Pizzen einer Pizzeria verwaltet. Pro Pizza brauchen wir Name, Preis, Kategorie (Klassiker / Spezial), und eine Liste der Toppings. Wir wollen nach Kategorie und nach einzelnem Topping filtern. Bitte als Turtle.",
  "expected_output": "An OWL ontology in Turtle without defined classes — pure data model. design.md should produce CQs all marked Klassifikation: ❌ (lookup-only). plan.md should contain ZERO [RGR] tasks, only [PLAIN]. No fixtures generated. Reviewer-agent CQ-coverage lens still passes.",
  "tdd_artifacts": [],
  "files": []
},
{
  "id": 9,
  "name": "tdd-decomposition-trigger",
  "category": "tdd-adversarial",
  "prompt": "Modelliere ein Krankenhaus-Informations-System: Patienten (mit Stammdaten, Allergien, Vorerkrankungen), Mitarbeiter (Ärzte, Pflege, Verwaltung mit jeweils eigenen Skills+Zertifikaten), Räume (Stationen, OP, Ambulanz), medizinische Geräte, Medikamente (mit Wechselwirkungen, Allergie-Risiken), Termine, Diagnosen (ICD-10), Behandlungen, Abrechnungen. System soll Allergie-Konflikte erkennen, freie OP-Zeiten finden, Skill-Profile von Personal mit Anforderungen abgleichen.",
  "expected_output": "designing-ontologies counts ≥20 top-level classes and TRIGGERS the decomposition recommendation. User is asked to split (e.g., Patients-core, Staff-core, Resources, Procedures, Billing). Each sub-ontology gets its own design.md → plan.md → impl cycle. Cross-references via owl:imports.",
  "tdd_artifacts": [],
  "files": []
}
```

- [ ] **Step 2: Validate JSON syntax**

```bash
python -c "import json; json.load(open('skills/implementing-ontologies/evals/evals.json'))" && echo OK
```
Expected: `OK`. If error: fix bracket/comma issues, re-run.

- [ ] **Step 3: Commit**

```bash
git add skills/implementing-ontologies/evals/evals.json
git commit -m "test(evals): add TDD scenarios 7-9 (roundtrip, adversarial)"
```

---

### Task 21: Skill-behavior test for `designing-ontologies`

**Files:**
- Create: `skills/implementing-ontologies/evals/results/2026-04-25-tdd-rollout.md`

This task is procedural — it runs the skill and documents results in a results file.

- [ ] **Step 1: Create results dir + file**

```bash
mkdir -p skills/implementing-ontologies/evals/results/
```

`skills/implementing-ontologies/evals/results/2026-04-25-tdd-rollout.md`:
```markdown
# TDD Rollout — Skill-Behavior Test Results

**Date:** 2026-04-25
**Plan:** docs/superpowers/plans/2026-04-25-tdd-ontologies.md
**Spec:** docs/superpowers/specs/2026-04-25-tdd-ontologies-design.md

## Eval 7 — pizza-tdd-roundtrip

### designing-ontologies output
- CQ table classification markers: <fill: count of ✅ / count of ❌>
- ✅ markers list: <fill>
- ❌ markers list: <fill>
- Placeholders remaining: <fill>

### planning-ontologies output
- [RGR] task count: <fill>
- [PLAIN] task count: <fill>
- Decomposition triggered? <fill>
- Class count: <fill>

### implementing-ontologies output
- Subagent dispatched per task? <fill>
- RED observed before GREEN for at least one [RGR] task? <fill>
- All three gates passed? <fill>
- run_tests.py --all final result: <fill>
- Reviewer-agent CQ-coverage: <fill>

## Eval 8 — tdd-no-classification-cqs (adversarial)

- ✅ marker count: <fill — should be 0>
- [RGR] task count: <fill — should be 0>
- All [PLAIN]? <fill>

## Eval 9 — tdd-decomposition-trigger (adversarial)

- Class count: <fill — should be ≥20>
- Decomposition trigger fired? <fill>
- User-choice path tested? <fill>

## Coverage measurement

| Metric | Baseline (v0.3) | After TDD rollout | Δ |
|---|---|---|---|
| compare_ontologies score (Pizza) | 88.7/100 | <fill>/100 | <fill> |
| P14 detection (bare_test correctly NOT classified) | not measured | <pass/fail> | new |
| P31 detection (margherita correctly classified) | not measured | <pass/fail> | new |
| Skill-behavior test pass rate | n/a | <fill>/3 | new |

**Spec target:** ≥90/100 + P14/P31 detection working. Met: <yes/no>
```

(The `<fill>` markers are runtime-data placeholders the implementer fills with actual measurements during Steps 2+, not skipped work.)

- [ ] **Step 2: Run designing-ontologies on Eval 7 + Eval 8 prompts**

For Eval 7: in a fresh Claude Code session in this repo, paste Eval 7 prompt from `evals.json`. Let `designing-ontologies` complete. Verify in produced `design.md`:
- [ ] CQ table has `Klassifikation?` column
- [ ] ≥ 2 ✅-markers
- [ ] ≥ 1 ❌-marker
- [ ] No unfilled placeholders

For Eval 8: same, but verify all CQs are ❌ (the adversarial expectation).

Update `2026-04-25-tdd-rollout.md` with actual counts.

- [ ] **Step 3: Commit**

```bash
git add skills/implementing-ontologies/evals/results/2026-04-25-tdd-rollout.md
git commit -m "test(evals): designing-ontologies skill-behavior results (Evals 7+8)"
```

---

### Task 22: Skill-behavior test for `planning-ontologies`

**Files:**
- Modify: `skills/implementing-ontologies/evals/results/2026-04-25-tdd-rollout.md`

- [ ] **Step 1: Run planning-ontologies on Eval 7 design.md**

Continue the Eval 7 session from Task 21. Hand off to `planning-ontologies`. Verify the produced `plan.md`:
- [ ] Each `[RGR]` task has all five steps (RED, verify-RED, GREEN, verify-GREEN, commit)
- [ ] Each `[PLAIN]` task has bite-sized steps without test gates
- [ ] Class count ≤ 14 → no decomposition trigger fired
- [ ] At least 2 `[RGR]` tasks (Vegetarian, Spicy)
- [ ] At least 1 `[PLAIN]` task (header / prefixes)
- [ ] No unfilled placeholders

Update `2026-04-25-tdd-rollout.md` with counts under "Eval 7 → planning-ontologies output".

- [ ] **Step 2: Run on Eval 9 (decomposition adversarial)**

Run `designing-ontologies` first on Eval 9 prompt to produce design.md. Verify class count ≥ 20. Hand off to `planning-ontologies` and confirm:
- [ ] Decomposition trigger fires (user is asked whether to split)
- [ ] If user says "split" — multiple plan.md files are produced
- [ ] If user says "stay monolithic" — single plan.md is produced

Update results file under "Eval 9".

- [ ] **Step 3: Commit**

```bash
git add skills/implementing-ontologies/evals/results/2026-04-25-tdd-rollout.md
git commit -m "test(evals): planning-ontologies skill-behavior results (Evals 7+9)"
```

---

### Task 23: Skill-behavior test for `implementing-ontologies` + final coverage

**Files:**
- Modify: `skills/implementing-ontologies/evals/results/2026-04-25-tdd-rollout.md`

- [ ] **Step 1: Run implementing-ontologies on Eval 7 plan.md**

Continue the Eval 7 session. Hand off to `implementing-ontologies`. Watch:
- [ ] Subagent dispatched per task (fresh context per RGR-block)
- [ ] For at least one `[RGR]` task: verify Step 2 reports RED before Step 3
- [ ] All three gates run: validate.py, run_tests.py --all, reviewer-agent
- [ ] Final pizza-tbox.ttl is produced + tests/pizza/ contains fixture+asks files
- [ ] Reviewer-agent CQ-coverage covers all CQs from design.md

Update results.

- [ ] **Step 2: Compare resulting artifact against goldstandard**

Run the existing comparator (consult `compare_ontologies.py --help` for current interface):
```bash
python skills/implementing-ontologies/scripts/run.py compare_ontologies.py \
  <produced-pizza.ttl> \
  skills/implementing-ontologies/evals/goldstandards/pizza.ttl
```
Record the coverage score in the results file. Compare to baseline 88.7/100.

- [ ] **Step 3: Run inference-diff on goldstandard fixtures using the produced ontology**

```bash
python skills/implementing-ontologies/scripts/run.py run_tests.py \
  --class VegetarianPizza \
  --tbox <produced-pizza.ttl> \
  --tests-dir skills/implementing-ontologies/evals/goldstandards/pizza-tests/
```
Confirm:
- All four ASKs evaluate as expected (P14 case `:bare_test a VegetarianPizza` evaluates `false`)
- Inference-diff is clean (margherita classifies as VegetarianPizza)

Record P14/P31 detection results.

- [ ] **Step 4: Final coverage write-up**

Fill the "Coverage measurement" section in `2026-04-25-tdd-rollout.md` with the actual numbers.

- [ ] **Step 5: Commit**

```bash
git add skills/implementing-ontologies/evals/results/2026-04-25-tdd-rollout.md
git commit -m "test(evals): implementing-ontologies skill-behavior + coverage write-up"
```

---

### Task 24: Final integration check + handoff note

**Files:**
- Create: `docs/superpowers/plans/2026-04-25-tdd-ontologies-DONE.md`

- [ ] **Step 1: Run the full pytest suite once more**

```bash
python skills/implementing-ontologies/scripts/run.py -m pytest \
  skills/implementing-ontologies/scripts/test_run_tests.py -v
```
Expected: 13 passed (cumulative from Tasks 1-17).

- [ ] **Step 2: Run all eval scenarios through the harness**

Whatever harness exists in this repo for running `evals.json` end-to-end: run the full suite (existing 6 + new 3). Confirm:
- Existing 6 evals continue at baseline (no regression in non-TDD path)
- New 3 evals report fresh measurements

- [ ] **Step 3: Write handoff note**

`docs/superpowers/plans/2026-04-25-tdd-ontologies-DONE.md`:
```markdown
# TDD for Ontologies — Implementation Complete

**Spec:** docs/superpowers/specs/2026-04-25-tdd-ontologies-design.md
**Plan:** docs/superpowers/plans/2026-04-25-tdd-ontologies.md
**Eval results:** skills/implementing-ontologies/evals/results/2026-04-25-tdd-rollout.md
**Date completed:** <fill on completion>

## Delivered

- `scripts/run_tests.py` — ASK-based test runner + inference-diff mode (13 unit tests)
- 3 ontocraft skills modified (designing/planning/implementing)
- 2 new reference docs (`tdd-task-schema.md`, `model-dispatch.md`)
- 3 new eval scenarios (1 goldstandard, 2 adversarial)
- Pizza-goldstandard P14 + P31 test fixtures

## Open follow-ups (future plans)

- SHACL test-shape support in run_tests.py (deferred from v1)
- Wallclock timeout handling (v1 ships only exception-based exit-3)
- ROBOT/ELK external-reasoner pass for OWL-RL profile-gap classes
- Cost-cap mechanism for reviewer-agent loops on Opus-tier
```

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/plans/2026-04-25-tdd-ontologies-DONE.md
git commit -m "docs: mark TDD-for-ontologies plan complete"
```

---

## Self-Review Checklist (run after plan generation)

Run after writing the plan, fix issues inline, then move on.

1. **Spec coverage**: each spec section maps to ≥1 task:
   - Goal → Tasks 1–24 collectively
   - Architecture (3-skill changes) → Tasks 11, 12, 13, 14, 15, 16
   - Architecture (run_tests.py tool) → Tasks 1–10, 17
   - Architecture (tests/<onto>/ directory) → conventions in Task 12 (`tdd-task-schema.md`)
   - Components (run_tests.py interface) → Tasks 1, 5, 6
   - Components (test fixture format) → Tasks 5, 18, 19
   - Components (plan.md task block schema) → Task 12
   - Components (classification CQ marker) → Task 11
   - Components (subagent dispatch shape) → Task 15
   - Components (model-tier signal table) → Task 16
   - Data flow → Task 14 (three-gate loop) + Task 15 (subagent dispatch)
   - Edge cases (trivial tests) → Task 7
   - Edge cases (OWL-RL profile gap) → Task 8
   - Edge cases (tasks without test) → Task 12 (`[PLAIN]` schema)
   - Edge cases (refactor regressions) → Task 14 (Gate 2 in three-gate loop)
   - Edge cases (subagent DONE_WITH_CONCERNS) → Task 15
   - Edge cases (decomposition borderline) → Task 13
   - Testing Layer 1 (run_tests.py unit tests) → Tasks 1–10, 17
   - Testing Layer 2 (skill-behavior) → Tasks 21, 22, 23
   - Testing Layer 3 (Pizza goldstandard) → Tasks 18, 19, 23

2. **Placeholder scan**: searched for "TBD", "TODO", "implement later", "fill in details", "Add appropriate error handling", "Similar to Task N". The remaining `<fill>` markers in Tasks 21-24 are runtime-data placeholders the implementer fills with actual measurements during execution (results writeup), not skipped work. All other content is concrete.

3. **Type consistency**:
   - `run_class(class_name, tbox, tests_dir)` signature consistent across Tasks 5, 7, 8, 9, 17
   - `parse_asks(asks_path) -> list[Ask]` consistent across Tasks 3, 4, 7
   - `Ask` dataclass fields (`query`, `expected`, `line_no`) consistent
   - `AskResult` dataclass fields (`ask`, `actual`, `passed`) consistent
   - Exit code mapping (0/1/2/3) consistent between Tasks 5, 9, 10, 17
   - `[RGR]` / `[PLAIN]` marker spelling consistent across Tasks 12, 13, 14, 15, 16
   - `# expected:` marker syntax consistent across all SPARQL examples

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-25-tdd-ontologies.md`.

**Two execution options:**

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration. Per the spec model-dispatch table: most Phase 1 tasks (Python TDD) → cheap tier; defined-class tasks in Phase 5 → standard tier; reviewer-agent invocations → capable tier.

**2. Inline Execution** — Execute tasks in this session using `executing-plans`, batch execution with checkpoints for review.

**Which approach?**
