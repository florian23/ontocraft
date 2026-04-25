#!/usr/bin/env python3
"""
Ontology validation harness — Gate 1 of the ontology-designer skill.

Performs three layers of validation on a Turtle file:
  1. Syntactic   — parses as Turtle?                  (rdflib)
  2. Logical     — OWL-RL consistent?                 (owlrl)
  3. Constraint  — instances conform to SHACL shapes? (pyshacl)

Exit code 0 only when ALL three layers pass. Any failure in any layer
causes a non-zero exit and a structured report.

Usage:
    python validate.py path/to/ontology.ttl
    python validate.py path/to/ontology.ttl --shapes path/to/shapes.ttl
    python validate.py path/to/ontology.ttl --json    # machine-readable output

Dependencies:
    pip install rdflib owlrl pyshacl
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any


@dataclass
class LayerResult:
    name: str
    passed: bool
    messages: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationReport:
    artifact: str
    shapes: str | None
    layers: list[LayerResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(layer.passed for layer in self.layers)

    def add(self, layer: LayerResult) -> None:
        self.layers.append(layer)


def validate_syntax(ttl_path: Path) -> tuple[LayerResult, "object | None"]:
    """Layer 1: parse the Turtle file. Returns the parsed graph if successful."""
    from rdflib import Graph

    result = LayerResult(name="syntactic", passed=False)
    graph = Graph()
    try:
        graph.parse(ttl_path.as_posix(), format="turtle")
        result.passed = True
        result.details["triples"] = len(graph)
        result.messages.append(f"Parsed {len(graph)} triples.")
        return result, graph
    except Exception as exc:
        result.messages.append(f"Parse error: {exc}")
        return result, None


def validate_logic(graph: "object") -> LayerResult:
    """Layer 2: run OWL-RL reasoner and check consistency."""
    from rdflib import OWL, RDF, Graph
    import owlrl

    result = LayerResult(name="logical", passed=False)
    try:
        # Materialize inferences over a copy so the original artifact stays clean.
        inferred = Graph()
        for triple in graph:
            inferred.add(triple)

        owlrl.DeductiveClosure(
            owlrl.OWLRL_Semantics,
            rdfs_closure=True,
            axiomatic_triples=False,
            datatype_axioms=False,
        ).expand(inferred)

        # Check for owl:Nothing instances (unsatisfiability marker). Filter out
        # owl:Nothing itself — it is trivially "of type owl:Nothing" via the
        # axiomatic semantics and is not an error.
        nothing_instances = [
            ind for ind in inferred.subjects(RDF.type, OWL.Nothing)
            if ind != OWL.Nothing
        ]
        if nothing_instances:
            result.messages.append(
                f"Inconsistency detected: {len(nothing_instances)} "
                f"individual(s) inferred to be of type owl:Nothing."
            )
            for ind in nothing_instances[:10]:
                result.messages.append(f"  - {ind}")
            if len(nothing_instances) > 10:
                result.messages.append(
                    f"  ... ({len(nothing_instances) - 10} more)"
                )
            result.details["owl_nothing_count"] = len(nothing_instances)
            return result

        # Check for unsatisfiable classes (any class equivalent to owl:Nothing,
        # other than owl:Nothing itself which is trivially self-equivalent).
        unsat_classes = set()
        for cls in inferred.subjects(OWL.equivalentClass, OWL.Nothing):
            if cls != OWL.Nothing:
                unsat_classes.add(cls)
        for cls in inferred.objects(OWL.Nothing, OWL.equivalentClass):
            if cls != OWL.Nothing:
                unsat_classes.add(cls)
        if unsat_classes:
            result.messages.append(
                f"Unsatisfiable class(es) detected: {len(unsat_classes)}."
            )
            for cls in sorted(unsat_classes)[:10]:
                result.messages.append(f"  - {cls}")
            result.details["unsatisfiable_classes"] = len(unsat_classes)
            return result

        result.passed = True
        result.details["triples_after_inference"] = len(inferred)
        result.details["new_triples_inferred"] = len(inferred) - len(graph)
        result.messages.append(
            f"OWL-RL reasoning OK. "
            f"{len(inferred) - len(graph)} new triples inferred."
        )
        result.messages.append(
            "Note: only OWL-RL semantics checked. Full DL consistency "
            "requires an external reasoner (e.g., HermiT via `robot reason`)."
        )
        return result
    except Exception as exc:
        result.messages.append(f"Reasoner error: {exc}")
        return result


def validate_shapes(ttl_path: Path, shapes_path: Path | None) -> LayerResult:
    """Layer 3: run pyshacl over the artifact (and optional separate shapes file).

    Important: pyshacl accepts string paths but on Windows interprets a leading
    drive letter (e.g. "C:") as a SPARQL/Turtle prefix declaration, which
    corrupts the input. Workaround: pre-parse with rdflib and pass the Graph
    object directly. This is also faster (no double parsing).
    """
    from rdflib import Graph
    import pyshacl

    result = LayerResult(name="constraint", passed=False)
    try:
        data_graph = Graph()
        data_graph.parse(ttl_path.as_posix(), format="turtle")

        shacl_graph = None
        if shapes_path:
            shacl_graph = Graph()
            shacl_graph.parse(shapes_path.as_posix(), format="turtle")

        conforms, report_graph, report_text = pyshacl.validate(
            data_graph=data_graph,
            shacl_graph=shacl_graph,
            inference="rdfs",
            abort_on_first=False,
            allow_warnings=True,
            meta_shacl=False,
            advanced=True,
            js=False,
            debug=False,
        )
        result.passed = conforms
        result.messages.append(report_text.strip() if report_text else "")
        result.details["conforms"] = conforms
        if not conforms:
            # Extract violation count from the text report (best-effort).
            violation_count = report_text.count("Severity: sh:Violation")
            warning_count = report_text.count("Severity: sh:Warning")
            info_count = report_text.count("Severity: sh:Info")
            result.details["violations"] = violation_count
            result.details["warnings"] = warning_count
            result.details["infos"] = info_count
        return result
    except Exception as exc:
        result.messages.append(f"SHACL validation error: {exc}")
        return result


PREFIX_DECL_RE = re.compile(r"@prefix\s+([A-Za-z_][\w-]*)\s*:\s*<[^>]+>\s*\.")
SPARQL_PREFIX_RE = re.compile(r"PREFIX\s+([A-Za-z_][\w-]*)\s*:\s*<[^>]+>", re.IGNORECASE)


def lint_artifact(ttl_path: Path) -> LayerResult:
    """Layer 4 (advisory): best-practice lints. Always passes (warnings only).

    Currently checks:
      - Unused prefix declarations: a `@prefix` whose namespace is never
        referenced in the body of the artifact. Why this matters: importing a
        namespace signals intent to reuse that vocabulary; an unused import is
        either dead weight or, worse, evidence that the author forgot to use
        what they imported (the "imported skos: but defined no skos:prefLabel"
        anti-pattern). Reviewer agent should call this out as a Minor finding.
    """
    result = LayerResult(name="lint", passed=True)
    try:
        text = ttl_path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        result.messages.append(f"Could not read artifact for lint: {exc}")
        return result

    declared = {m.group(1) for m in PREFIX_DECL_RE.finditer(text)}
    declared |= {m.group(1) for m in SPARQL_PREFIX_RE.finditer(text)}

    # Strip prefix declarations themselves before usage scanning so they don't
    # count as their own usage.
    body = PREFIX_DECL_RE.sub("", text)
    body = SPARQL_PREFIX_RE.sub("", body)

    # `rdf` is special: the Turtle `a` keyword is shorthand for `rdf:type`, so
    # an artifact that uses only `a` instead of `rdf:type` would still depend
    # on rdf semantics implicitly. Treat `rdf` as used if either an explicit
    # `rdf:...` token or a bare `a` keyword in predicate position appears.
    a_keyword_re = re.compile(r"(?:^|[\s;,\[])a(?:\s)")
    rdf_implicitly_used = bool(a_keyword_re.search(body))

    unused: list[str] = []
    for prefix in sorted(declared):
        usage = re.compile(rf"(?<![A-Za-z0-9_\-]){re.escape(prefix)}:[A-Za-z_]")
        if usage.search(body):
            continue
        if prefix == "rdf" and rdf_implicitly_used:
            continue
        unused.append(prefix)

    if unused:
        result.messages.append(f"WARN: declared but unused prefixes: {unused}")
        result.messages.append(
            "  Each unused prefix is either dead weight or a signal that the "
            "author forgot to use what they imported."
        )
        result.messages.append(
            "  Examples of remediation: drop the @prefix line, or actually use "
            "the vocabulary (e.g. if you imported skos: then use skos:prefLabel "
            "instead of rdfs:label, or skos:definition for richer semantics)."
        )
        result.details["unused_prefixes"] = unused
        result.details["severity"] = "warning"
    else:
        result.messages.append("All declared prefixes are referenced in the body.")
        result.details["unused_prefixes"] = []
        result.details["severity"] = "info"

    return result


def render_text(report: ValidationReport) -> str:
    lines: list[str] = []
    lines.append("=" * 72)
    lines.append(f"Ontology validation report")
    lines.append(f"Artifact: {report.artifact}")
    if report.shapes:
        lines.append(f"Shapes:   {report.shapes}")
    lines.append("=" * 72)
    for layer in report.layers:
        if not layer.passed:
            status = "FAIL"
        elif layer.details.get("severity") == "warning":
            status = "WARN"
        else:
            status = "PASS"
        lines.append(f"\n[{status}] Layer: {layer.name}")
        for msg in layer.messages:
            if msg:
                for sub in msg.splitlines():
                    lines.append(f"    {sub}")
    lines.append("\n" + "=" * 72)
    if report.passed:
        lines.append("OVERALL: ALL LAYERS PASS - Gate 1 clean.")
        lines.append("Next step: dispatch the Ontology Reviewer agent (Gate 2).")
    else:
        failed = [layer.name for layer in report.layers if not layer.passed]
        lines.append(f"OVERALL: FAIL - {len(failed)} layer(s) failed: {', '.join(failed)}")
        lines.append("Fix the issues above and re-run. The loop re-enters here.")
    lines.append("=" * 72)
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate a Turtle ontology against syntax, OWL-RL logic, and SHACL shapes."
    )
    parser.add_argument(
        "artifact",
        type=Path,
        help="Path to the .ttl file to validate.",
    )
    parser.add_argument(
        "--shapes",
        type=Path,
        default=None,
        help="Optional path to a separate SHACL shapes file. "
             "If omitted, shapes are loaded from the artifact itself (if any).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a machine-readable JSON report instead of human text.",
    )
    parser.add_argument(
        "--skip-logic",
        action="store_true",
        help="Skip the OWL-RL reasoning layer (e.g., for very large artifacts).",
    )
    parser.add_argument(
        "--skip-shacl",
        action="store_true",
        help="Skip the SHACL constraint layer (e.g., when no shapes are defined).",
    )
    parser.add_argument(
        "--skip-lint",
        action="store_true",
        help="Skip the advisory lint layer (unused-prefix detection, etc).",
    )
    args = parser.parse_args()

    if not args.artifact.exists():
        print(f"error: artifact not found: {args.artifact}", file=sys.stderr)
        return 2
    if args.shapes is not None and not args.shapes.exists():
        print(f"error: shapes file not found: {args.shapes}", file=sys.stderr)
        return 2

    report = ValidationReport(
        artifact=str(args.artifact),
        shapes=str(args.shapes) if args.shapes else None,
    )

    syntax_result, graph = validate_syntax(args.artifact)
    report.add(syntax_result)

    if syntax_result.passed and graph is not None:
        if not args.skip_logic:
            report.add(validate_logic(graph))
        if not args.skip_shacl:
            report.add(validate_shapes(args.artifact, args.shapes))
        if not args.skip_lint:
            report.add(lint_artifact(args.artifact))

    if args.json:
        print(json.dumps({
            "artifact": report.artifact,
            "shapes": report.shapes,
            "passed": report.passed,
            "layers": [asdict(layer) for layer in report.layers],
        }, indent=2, default=str))
    else:
        print(render_text(report))

    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
