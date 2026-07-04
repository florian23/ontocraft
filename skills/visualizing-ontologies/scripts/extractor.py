"""Extract a render-ready graph model from an rdflib Graph."""
from __future__ import annotations

from rdflib import Graph, RDF, RDFS, OWL, URIRef
from rdflib.namespace import SKOS


def _curie(g: Graph, uri: URIRef) -> str:
    try:
        prefix, _, local = g.namespace_manager.compute_qname(uri, generate=False)
        return f"{prefix}:{local}"
    except Exception:
        return str(uri)


def _labels(g: Graph, subj: URIRef) -> dict:
    out = {}
    for lit in g.objects(subj, RDFS.label):
        lang = getattr(lit, "language", None) or "und"
        out[lang] = str(lit)
    return out


def _comment(g: Graph, subj: URIRef) -> str | None:
    for lit in g.objects(subj, RDFS.comment):
        return str(lit)
    return None


def _named_classes(g: Graph):
    seen = set()
    for c in g.subjects(RDF.type, OWL.Class):
        if isinstance(c, URIRef) and c not in seen:
            seen.add(c)
            yield c


def extract_classes(g: Graph) -> list[dict]:
    nodes = []
    for c in _named_classes(g):
        defined = (c, OWL.equivalentClass, None) in g
        nodes.append({
            "id": str(c),
            "curie": _curie(g, c),
            "label": _labels(g, c),
            "kind": "class",
            "namespace": "own",          # refined in Task 9
            "defined": bool(defined),
            "primitive": not bool(defined),
            "deprecated": (c, OWL.deprecated, None) in g,
            "comment": _comment(g, c),
            "hasShape": False,           # set in Task 9
            "cqs": [],                    # set by overlays
            "findings": [],               # set by overlays
        })
    return nodes
