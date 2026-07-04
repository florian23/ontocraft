"""Run the OWL-RL reasoner and return only the NEWLY inferred subclass pairs."""
from __future__ import annotations

import owlrl
from rdflib import Graph, RDFS, OWL, URIRef


def infer_subclass(g: Graph) -> set[tuple[str, str]]:
    expanded = Graph()
    for t in g:
        expanded.add(t)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(expanded)

    asserted = {(s, o) for s, o in g.subject_objects(RDFS.subClassOf)}
    out = set()
    for s, o in expanded.subject_objects(RDFS.subClassOf):
        if not (isinstance(s, URIRef) and isinstance(o, URIRef)):
            continue
        if s == o or o == OWL.Thing:
            continue
        if (s, o) in asserted:
            continue
        out.add((str(s), str(o)))
    return out
