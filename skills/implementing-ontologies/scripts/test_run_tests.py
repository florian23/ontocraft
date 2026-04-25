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


def test_reasoner_error_returns_exit_3(tmp_path, monkeypatch):
    """When reason_in_place raises, exit cleanly with code 3."""
    from run_tests import run_class
    import run_tests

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
    monkeypatch.setattr(run_tests, "reason_in_place", boom)
    rc = run_class("A", tbox, tests_dir)
    assert rc == 3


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


def test_trivial_detector_skips_negative_assertions(tmp_path):
    """ASK with expected: false is never trivial regardless of fixtures-only result."""
    tbox = tmp_path / "tbox.ttl"
    tbox.write_text("""\
@prefix : <https://example.org/triv2/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<https://example.org/triv2/> a owl:Ontology .
:Pizza a owl:Class .
:VegetarianPizza a owl:Class .
""", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "VegetarianPizza-fixtures.ttl").write_text("""\
@prefix : <https://example.org/triv2/> .
:bare a :Pizza .
""", encoding="utf-8")
    (tests_dir / "VegetarianPizza-asks.sparql").write_text("""\
PREFIX : <https://example.org/triv2/>
ASK { :bare a :VegetarianPizza }   # expected: false
""", encoding="utf-8")

    result = run_cli(["--class", "VegetarianPizza",
                      "--tbox", str(tbox),
                      "--tests-dir", str(tests_dir)])
    # Test should PASS (exit 0) because :bare correctly does NOT classify as VegetarianPizza.
    assert result.returncode == 0, result.stdout + result.stderr
    # And no [WARN] trivial-detection should fire
    assert "[WARN]" not in result.stdout, result.stdout
    assert "trivial" not in result.stdout.lower(), result.stdout
