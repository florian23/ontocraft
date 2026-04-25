#!/usr/bin/env python3
"""
Structural comparison of two RDF ontologies — input for the ontology-comparator agent.

Computes objective, deterministic metrics that the comparator agent then interprets:
  - class / property / individual counts on each side
  - external namespace usage on each side (with counts)
  - local-name overlap (intersection of slugified names of classes/properties)
  - label overlap (case-insensitive label matching for classes/properties)
  - hierarchy stats (max depth, fanout)

Emits JSON. Run via the bootstrap wrapper:
    python scripts/run.py compare_ontologies.py goldstandard.ttl candidate.ttl

The agent reads the JSON to ground its qualitative report.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def load_graph(path: Path):
    from rdflib import Graph
    g = Graph()
    g.parse(path.as_posix(), format="turtle")
    return g


def split_iri(iri: str) -> tuple[str, str]:
    """Split an IRI into (namespace, local_name). Best-effort: split on last #/."""
    for sep in ("#", "/"):
        idx = iri.rfind(sep)
        if idx != -1:
            return iri[: idx + 1], iri[idx + 1:]
    return iri, ""


def slugify(name: str) -> str:
    """Normalize a local name for fuzzy matching: lowercase, strip non-alphanum."""
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def collect_terms(graph) -> dict:
    """Inventory of terms in the graph by category."""
    from rdflib import OWL, RDF, RDFS

    classes = set()
    object_props = set()
    datatype_props = set()
    annotation_props = set()
    individuals = set()
    labels = defaultdict(set)  # iri -> set of normalized labels

    for s in graph.subjects(RDF.type, OWL.Class):
        if isinstance(s, type(graph.identifier)):
            continue
        classes.add(str(s))
    for s in graph.subjects(RDF.type, RDFS.Class):
        classes.add(str(s))
    for s in graph.subjects(RDF.type, OWL.ObjectProperty):
        object_props.add(str(s))
    for s in graph.subjects(RDF.type, OWL.DatatypeProperty):
        datatype_props.add(str(s))
    for s in graph.subjects(RDF.type, OWL.AnnotationProperty):
        annotation_props.add(str(s))
    for s in graph.subjects(RDF.type, OWL.NamedIndividual):
        individuals.add(str(s))

    # SKOS concepts — register them as a separate bucket (they are individuals)
    skos_concepts = set()
    skos_concept_iri = "http://www.w3.org/2004/02/skos/core#Concept"
    for s, p, o in graph.triples((None, RDF.type, None)):
        if str(o) == skos_concept_iri:
            skos_concepts.add(str(s))

    # Labels (rdfs:label or skos:prefLabel) for matching
    skos_pref = "http://www.w3.org/2004/02/skos/core#prefLabel"
    skos_alt = "http://www.w3.org/2004/02/skos/core#altLabel"
    for s, p, o in graph.triples((None, RDFS.label, None)):
        labels[str(s)].add(slugify(str(o)))
    for s, p, o in graph:
        if str(p) in (skos_pref, skos_alt):
            labels[str(s)].add(slugify(str(o)))

    return {
        "classes": classes,
        "object_props": object_props,
        "datatype_props": datatype_props,
        "annotation_props": annotation_props,
        "individuals": individuals,
        "skos_concepts": skos_concepts,
        "labels": {k: list(v) for k, v in labels.items()},
    }


def namespace_usage(graph) -> dict[str, int]:
    """Count how many times each namespace prefix appears as subject or predicate."""
    ns_count: Counter[str] = Counter()
    for s, p, o in graph:
        for term in (s, p, o):
            if hasattr(term, "n3") and str(term).startswith("http"):
                ns, _ = split_iri(str(term))
                ns_count[ns] += 1
    return dict(ns_count.most_common())


def hierarchy_stats(graph, classes: set[str]) -> dict:
    """Max depth and per-class subclass-fanout for the rdfs:subClassOf hierarchy."""
    from rdflib import RDFS

    parents: dict[str, set[str]] = defaultdict(set)
    children: dict[str, set[str]] = defaultdict(set)
    for s, p, o in graph.triples((None, RDFS.subClassOf, None)):
        if hasattr(o, "n3") and str(o).startswith("http") and str(s) in classes:
            parents[str(s)].add(str(o))
            children[str(o)].add(str(s))

    # Max depth from any root.
    def depth_from(node: str, seen: set[str]) -> int:
        if node in seen:
            return 0
        seen = seen | {node}
        if not children.get(node):
            return 1
        return 1 + max(depth_from(c, seen) for c in children[node])

    roots = {c for c in classes if not parents.get(c)}
    max_depth = max((depth_from(r, set()) for r in roots), default=0)
    fanout = sum(len(v) for v in children.values()) / max(len(children), 1)

    return {
        "roots": sorted(roots)[:20],
        "root_count": len(roots),
        "max_depth": max_depth,
        "average_fanout": round(fanout, 2),
    }


def fuzzy_overlap(gold: dict, cand: dict) -> dict:
    """Compute local-name and label overlap between two term inventories."""
    gold_local = {slugify(split_iri(iri)[1]) for iri in gold["classes"] | gold["object_props"] | gold["datatype_props"]}
    cand_local = {slugify(split_iri(iri)[1]) for iri in cand["classes"] | cand["object_props"] | cand["datatype_props"]}
    gold_local.discard("")
    cand_local.discard("")

    gold_labels: set[str] = set()
    for v in gold["labels"].values():
        gold_labels.update(v)
    cand_labels: set[str] = set()
    for v in cand["labels"].values():
        cand_labels.update(v)
    gold_labels.discard("")
    cand_labels.discard("")

    return {
        "local_names_in_both": sorted(gold_local & cand_local),
        "local_names_only_in_gold": sorted(gold_local - cand_local),
        "local_names_only_in_candidate": sorted(cand_local - gold_local),
        "labels_in_both": sorted(gold_labels & cand_labels),
        "labels_only_in_gold": sorted(gold_labels - cand_labels),
        "labels_only_in_candidate": sorted(cand_labels - gold_labels),
    }


def summarize(graph, label: str) -> dict:
    terms = collect_terms(graph)
    ns = namespace_usage(graph)
    hier = hierarchy_stats(graph, terms["classes"])
    return {
        "label": label,
        "triple_count": len(graph),
        "counts": {
            "classes": len(terms["classes"]),
            "object_properties": len(terms["object_props"]),
            "datatype_properties": len(terms["datatype_props"]),
            "annotation_properties": len(terms["annotation_props"]),
            "individuals": len(terms["individuals"]),
            "skos_concepts": len(terms["skos_concepts"]),
        },
        "namespace_usage": ns,
        "hierarchy": hier,
        "_terms": terms,  # kept for overlap computation, stripped from final output
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Structural comparison of a candidate ontology against a goldstandard."
    )
    parser.add_argument("goldstandard", type=Path, help="Reference ontology (.ttl)")
    parser.add_argument("candidate", type=Path, help="Candidate ontology produced by the skill (.ttl)")
    parser.add_argument(
        "--text",
        action="store_true",
        help="Also emit a brief human-readable summary to stderr.",
    )
    args = parser.parse_args()

    if not args.goldstandard.exists():
        print(f"error: goldstandard not found: {args.goldstandard}", file=sys.stderr)
        return 2
    if not args.candidate.exists():
        print(f"error: candidate not found: {args.candidate}", file=sys.stderr)
        return 2

    gold_g = load_graph(args.goldstandard)
    cand_g = load_graph(args.candidate)

    gold_summary = summarize(gold_g, label="goldstandard")
    cand_summary = summarize(cand_g, label="candidate")

    overlap = fuzzy_overlap(gold_summary["_terms"], cand_summary["_terms"])

    # Namespace overlap
    gold_ns = set(gold_summary["namespace_usage"].keys())
    cand_ns = set(cand_summary["namespace_usage"].keys())
    ns_overlap = {
        "in_both": sorted(gold_ns & cand_ns),
        "only_in_goldstandard": sorted(gold_ns - cand_ns),
        "only_in_candidate": sorted(cand_ns - gold_ns),
    }

    # Strip private fields from JSON output.
    for s in (gold_summary, cand_summary):
        s.pop("_terms", None)

    output: dict[str, Any] = {
        "goldstandard": gold_summary,
        "candidate": cand_summary,
        "overlap": {
            "namespaces": ns_overlap,
            "terms": overlap,
        },
    }

    print(json.dumps(output, indent=2))

    if args.text:
        print("\n--- summary (stderr) ---", file=sys.stderr)
        print(f"Goldstandard: {gold_summary['counts']['classes']} classes, "
              f"{gold_summary['counts']['object_properties']} obj props, "
              f"{gold_summary['counts']['datatype_properties']} data props",
              file=sys.stderr)
        print(f"Candidate:    {cand_summary['counts']['classes']} classes, "
              f"{cand_summary['counts']['object_properties']} obj props, "
              f"{cand_summary['counts']['datatype_properties']} data props",
              file=sys.stderr)
        print(f"Local-name overlap: {len(overlap['local_names_in_both'])} matches, "
              f"{len(overlap['local_names_only_in_gold'])} only in gold, "
              f"{len(overlap['local_names_only_in_candidate'])} only in candidate",
              file=sys.stderr)
        print(f"Namespace overlap: {len(ns_overlap['in_both'])} shared, "
              f"{len(ns_overlap['only_in_goldstandard'])} only gold, "
              f"{len(ns_overlap['only_in_candidate'])} only candidate",
              file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
