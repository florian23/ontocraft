from rdflib import Graph
import extractor

def _graph():
    g = Graph()
    g.parse("testdata/mini-tbox.ttl", format="turtle")
    return g

def _by_curie(nodes, curie):
    return next(n for n in nodes if n["curie"] == curie)

def test_extract_classes_includes_named_only():
    nodes = extractor.extract_classes(_graph())
    curies = {n["curie"] for n in nodes}
    assert {":Food", ":Pizza", ":Margherita", ":Topping", ":Country", ":VegetarianPizza"} <= curies
    # blank-node restrictions must NOT appear as class nodes
    assert all(not n["id"].startswith("_:") for n in nodes)

def test_class_labels_are_language_keyed():
    food = _by_curie(extractor.extract_classes(_graph()), ":Food")
    assert food["label"] == {"en": "Food", "de": "Essen"}
    assert food["comment"] == "Anything edible."
    assert food["kind"] == "class"

def test_subclass_edges_named_only():
    edges = extractor.extract_subclass_edges(_graph())
    pairs = {(e["source"].split("#")[-1], e["target"].split("#")[-1]) for e in edges}
    assert ("Pizza", "Food") in pairs
    assert ("Margherita", "Pizza") in pairs
    # a blank-node restriction is NOT a subClassOf edge
    assert all(e["kind"] == "subClassOf" for e in edges)
    assert all(e["inferred"] is False for e in edges)

def test_depth_and_orphans():
    edges = extractor.extract_subclass_edges(_graph())
    classes = extractor.extract_classes(_graph())
    assert extractor.max_depth(edges) == 2          # Food>Pizza>Margherita
    # Topping/Country have no super and no sub-class -> orphans
    orphans = extractor.orphan_count(classes, edges)
    assert orphans == 2
