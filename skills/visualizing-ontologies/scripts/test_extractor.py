from rdflib import Graph, RDF, OWL, URIRef
from rdflib.namespace import SKOS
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

def test_object_property_edges():
    edges = extractor.extract_object_property_edges(_graph())
    hop = [e for e in edges if e["kind"] == "objectProperty"]
    assert any(e["source"].endswith("Pizza") and e["target"].endswith("Topping") for e in hop)
    assert all("onProperty" in e for e in hop)

def test_restriction_edges_carry_quantifier():
    edges = extractor.extract_restriction_edges(_graph())
    some = [e for e in edges if e["quantifier"] == "some"]
    allv = [e for e in edges if e["quantifier"] == "all"]
    assert any(e["source"].endswith("Pizza") and e["target"].endswith("Topping") for e in some)
    # VegetarianPizza's equivalentClass restriction is allValuesFrom
    assert any(e["source"].endswith("VegetarianPizza") for e in allv)
    assert all(e["kind"] == "restriction" for e in edges)

def test_datatype_property_nodes():
    dps = extractor.extract_datatype_properties(_graph())
    cal = next(d for d in dps if d["curie"] == ":calories")
    assert cal["kind"] == "datatypeProperty"
    assert cal["domain"].endswith("Food")
    assert cal["range"] == "http://www.w3.org/2001/XMLSchema#integer"

def test_defined_vs_primitive_badge():
    classes = extractor.extract_classes(_graph())
    veg = _by_curie(classes, ":VegetarianPizza")
    pizza = _by_curie(classes, ":Pizza")
    assert veg["defined"] is True and veg["primitive"] is False
    assert pizza["defined"] is False and pizza["primitive"] is True

def test_disjoint_and_equivalence_edges():
    edges = extractor.extract_axiom_edges(_graph())
    kinds = {e["kind"] for e in edges}
    assert "disjointWith" in kinds
    assert any(e["kind"] == "disjointWith" and
               {e["source"].split("#")[-1], e["target"].split("#")[-1]} == {"Pizza", "Country"}
               for e in edges)
    # equivalentClass only emitted between two NAMED classes; VegetarianPizza's is to a bnode -> skipped here
    assert all(isinstance(e["source"], str) and "#" in e["target"] for e in edges)

def test_named_equivalence_edge():
    g = Graph(); g.parse("testdata/equiv-mini.ttl", format="turtle")
    edges = extractor.extract_axiom_edges(g)
    assert any(e["kind"] == "equivalentClass"
               and e["source"].endswith("Pie") and e["target"].endswith("Pizza")
               for e in edges)

def _skos_graph():
    g = Graph(); g.parse("testdata/skos-mini.ttl", format="turtle"); return g

def test_skos_concepts_and_broader():
    nodes = extractor.extract_concepts(_skos_graph())
    assert {n["curie"] for n in nodes} == {":EU", ":DE", ":BY"}
    assert all(n["kind"] == "concept" for n in nodes)
    de = next(n for n in nodes if n["curie"] == ":DE")
    assert de["label"] == {"en": "Germany", "de": "Deutschland"}
    edges = extractor.extract_broader_edges(_skos_graph())
    pairs = {(e["source"].split("#")[-1], e["target"].split("#")[-1]) for e in edges}
    assert pairs == {("DE", "EU"), ("BY", "DE")}
    assert all(e["kind"] == "broader" for e in edges)

def test_shacl_target_marks_class():
    g = Graph(); g.parse("testdata/shacl-mini.ttl", format="turtle")
    model = extractor.build_model(g)
    pizza = next(n for n in model["nodes"] if n["curie"] == ":Pizza")
    assert pizza["hasShape"] is True
    assert "shacl" in model["meta"]["flavors"]

def test_build_model_shape_and_counts():
    g = _graph()
    model = extractor.build_model(g)
    assert set(model.keys()) == {"meta", "nodes", "edges"}
    m = model["meta"]
    assert m["counts"]["classes"] == 6
    assert m["counts"]["objectProps"] == 1
    assert m["counts"]["datatypeProps"] == 1
    assert m["counts"]["maxDepth"] == 2
    assert m["counts"]["axioms"] == len(g)
    # edge kinds present
    kinds = {e["kind"] for e in model["edges"]}
    assert {"subClassOf", "restriction", "objectProperty", "disjointWith"} <= kinds
    assert "owl" in m["flavors"]

def test_namespace_classification():
    g = _graph()
    model = extractor.build_model(g)
    assert all(n["namespace"] == "own" for n in model["nodes"] if n["kind"] == "class")
    assert model["meta"]["ownNamespace"] == "http://ex.org/onto#"

def test_own_namespace_prefers_class_namespace_over_ontology_iri():
    # Manchester-Pizza style: the owl:Ontology IRI ends '/o' but the classes
    # live under '/o/model#'. Own-namespace must follow the classes, not the IRI.
    g = Graph()
    g.parse(data="""
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<http://ex.org/o> a owl:Ontology .
<http://ex.org/o/model#Foo> a owl:Class .
<http://ex.org/o/model#Bar> a owl:Class .
""", format="turtle")
    model = extractor.build_model(g)
    assert model["meta"]["ownNamespace"] == "http://ex.org/o/model#"
    assert all(n["namespace"] == "own" for n in model["nodes"] if n["kind"] == "class")


def test_build_model_appends_inferred_only_edges():
    g = _graph()
    # simulate a reasoner result: Margherita ⊑ Food is entailed but not asserted
    fake_inferred = {("http://ex.org/onto#Margherita", "http://ex.org/onto#Food")}
    model = extractor.build_model(g, fake_inferred)
    inf = [e for e in model["edges"] if e["kind"] == "subClassOf" and e.get("inferred")]
    assert any(e["source"].endswith("Margherita") and e["target"].endswith("Food") for e in inf)
    assert model["meta"]["reasoned"] is True

def test_datatype_attribute_edges_connect_to_domain():
    model = extractor.build_model(_graph())
    attr = [e for e in model["edges"] if e["kind"] == "attribute"]
    # :calories has domain :Food
    assert any(e["target"].endswith("calories") and e["source"].endswith("Food") for e in attr)

def test_build_model_dedupes_dual_typed_resource():
    # A resource typed BOTH owl:Class and skos:Concept must yield exactly one
    # node with that id (class wins since classes are concatenated first).
    g = Graph()
    dual = URIRef("http://ex.org/dual#Thing")
    g.add((dual, RDF.type, OWL.Class))
    g.add((dual, RDF.type, SKOS.Concept))
    model = extractor.build_model(g)
    matches = [n for n in model["nodes"] if n["id"] == str(dual)]
    assert len(matches) == 1
    assert matches[0]["kind"] == "class"
