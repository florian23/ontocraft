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
