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


def extract_object_property_edges(g: Graph) -> list[dict]:
    edges = []
    for p in g.subjects(RDF.type, OWL.ObjectProperty):
        if not isinstance(p, URIRef):
            continue
        for dom in g.objects(p, RDFS.domain):
            for rng in g.objects(p, RDFS.range):
                if isinstance(dom, URIRef) and isinstance(rng, URIRef):
                    edges.append({
                        "source": str(dom), "target": str(rng),
                        "kind": "objectProperty", "onProperty": str(p),
                        "label": _curie(g, p), "inferred": False,
                    })
    return edges


def _restrictions_of(g: Graph, cls: URIRef):
    """Yield (restriction_bnode) that `cls` is subClassOf or equivalentClass to."""
    for pred in (RDFS.subClassOf, OWL.equivalentClass):
        for o in g.objects(cls, pred):
            if (o, RDF.type, OWL.Restriction) in g:
                yield o


def extract_restriction_edges(g: Graph) -> list[dict]:
    edges = []
    quant = {OWL.someValuesFrom: "some", OWL.allValuesFrom: "all"}
    for cls in _named_classes(g):
        for r in _restrictions_of(g, cls):
            on_prop = next(g.objects(r, OWL.onProperty), None)
            for owl_q, name in quant.items():
                for filler in g.objects(r, owl_q):
                    if isinstance(filler, URIRef):
                        edges.append({
                            "source": str(cls), "target": str(filler),
                            "kind": "restriction",
                            "onProperty": str(on_prop) if on_prop else None,
                            "quantifier": name, "inferred": False,
                        })
    return edges


def extract_datatype_properties(g: Graph) -> list[dict]:
    out = []
    for p in g.subjects(RDF.type, OWL.DatatypeProperty):
        if not isinstance(p, URIRef):
            continue
        dom = next((str(d) for d in g.objects(p, RDFS.domain) if isinstance(d, URIRef)), None)
        rng = next((str(r) for r in g.objects(p, RDFS.range)), None)
        out.append({
            "id": str(p), "curie": _curie(g, p), "label": _labels(g, p),
            "kind": "datatypeProperty", "domain": dom, "range": rng,
        })
    return out


def extract_axiom_edges(g: Graph) -> list[dict]:
    edges = []
    for s, o in g.subject_objects(OWL.disjointWith):
        if isinstance(s, URIRef) and isinstance(o, URIRef):
            edges.append({"source": str(s), "target": str(o), "kind": "disjointWith"})
    for s, o in g.subject_objects(OWL.equivalentClass):
        if isinstance(s, URIRef) and isinstance(o, URIRef):   # named-to-named only
            edges.append({"source": str(s), "target": str(o), "kind": "equivalentClass"})
    return edges


def _pref_labels(g: Graph, subj: URIRef) -> dict:
    out = {}
    for lit in g.objects(subj, SKOS.prefLabel):
        out[getattr(lit, "language", None) or "und"] = str(lit)
    return out


def extract_concepts(g: Graph) -> list[dict]:
    out = []
    for c in g.subjects(RDF.type, SKOS.Concept):
        if isinstance(c, URIRef):
            out.append({
                "id": str(c), "curie": _curie(g, c), "label": _pref_labels(g, c),
                "kind": "concept", "namespace": "own", "defined": False,
                "primitive": True, "deprecated": False, "comment": None,
                "hasShape": False, "cqs": [], "findings": [],
            })
    return out


def extract_broader_edges(g: Graph) -> list[dict]:
    edges = []
    for s, o in g.subject_objects(SKOS.broader):
        if isinstance(s, URIRef) and isinstance(o, URIRef):
            edges.append({"source": str(s), "target": str(o), "kind": "broader", "inferred": False})
    return edges
