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


def extract_subclass_edges(g: Graph, inferred: set | None = None) -> list[dict]:
    inferred = inferred or set()
    edges = []
    for s, o in g.subject_objects(RDFS.subClassOf):
        if isinstance(s, URIRef) and isinstance(o, URIRef):
            edges.append({
                "source": str(s), "target": str(o),
                "kind": "subClassOf",
                # reasoner returns str tuples — compare as str to avoid URIRef/str mismatch
                "inferred": (str(s), str(o)) in inferred,
            })
    return edges


def max_depth(subclass_edges: list[dict]) -> int:
    parents: dict[str, list[str]] = {}
    for e in subclass_edges:
        parents.setdefault(e["source"], []).append(e["target"])

    from functools import lru_cache

    @lru_cache(maxsize=None)
    def depth(node: str, seen: tuple = ()) -> int:
        if node in seen:                    # cycle guard
            return 0
        ps = parents.get(node, [])
        if not ps:
            return 0
        return 1 + max(depth(p, seen + (node,)) for p in ps)

    return max((depth(n) for n in parents), default=0)


def orphan_count(classes: list[dict], subclass_edges: list[dict]) -> int:
    has_parent = {e["source"] for e in subclass_edges}
    has_child = {e["target"] for e in subclass_edges}
    connected = has_parent | has_child
    return sum(1 for c in classes if c["id"] not in connected)
