from rdflib import Graph
import reasoner

def test_infers_transitive_subclass():
    g = Graph(); g.parse("testdata/infer-mini.ttl", format="turtle")
    inferred = reasoner.infer_subclass(g)
    names = {(s.split("#")[-1], o.split("#")[-1]) for s, o in inferred}
    assert ("A", "C") in names          # newly inferred
    assert ("A", "B") not in names      # asserted, must be excluded
    assert all(s != o for s, o in inferred)   # no reflexive
