import overlays

def test_derive_slug_prefers_explicit():
    assert overlays.derive_slug("whatever/pizza-tbox.ttl", "custom") == "custom"

def test_derive_slug_from_basename_strips_tbox():
    assert overlays.derive_slug("a/b/pizza-tbox.ttl", None) == "pizza"
    assert overlays.derive_slug("a/b/geo.ttl", None) == "geo"

def test_discover_doc_single_match(tmp_path):
    d = tmp_path / "docs" / "ontocraft" / "design"
    d.mkdir(parents=True)
    (d / "2026-07-04-pizza-design.md").write_text("x")
    hit = overlays.discover_doc(tmp_path, "pizza", "design")
    assert hit is not None and hit.name.endswith("pizza-design.md")

def test_discover_doc_ambiguous_returns_none(tmp_path):
    d = tmp_path / "docs" / "ontocraft" / "review"
    d.mkdir(parents=True)
    (d / "2026-07-04-pizza-review.md").write_text("x")
    (d / "2026-07-05-pizza-review.md").write_text("x")
    assert overlays.discover_doc(tmp_path, "pizza", "review") is None

def test_parse_cqs_extracts_id_and_text():
    cqs = overlays.parse_cqs("testdata/mini-design.md")
    ids = {c["id"] for c in cqs}
    assert {"CQ-01", "CQ-02", "CQ-03"} == ids
    assert any("vegetarisch" in c["text"] for c in cqs)

def test_apply_cqs_maps_by_local_name():
    cqs = overlays.parse_cqs("testdata/mini-design.md")
    nodes = [
        {"id": "http://ex.org/onto#Pizza", "curie": ":Pizza", "cqs": []},
        {"id": "http://ex.org/onto#VegetarianPizza", "curie": ":VegetarianPizza", "cqs": []},
        {"id": "http://ex.org/onto#Country", "curie": ":Country", "cqs": []},
    ]
    overlays.apply_cqs(nodes, cqs)
    by = {n["curie"]: n["cqs"] for n in nodes}
    assert "CQ-01" in by[":Pizza"]
    assert "CQ-02" in by[":VegetarianPizza"]
    assert by[":Country"] == []          # never referenced -> unmapped

def test_parse_findings_extracts_code_severity_term():
    fs = overlays.parse_findings("testdata/mini-review.md")
    codes = {f["code"] for f in fs}
    assert {"P08", "P22"} == codes
    p08 = next(f for f in fs if f["code"] == "P08")
    assert p08["severity"] == "important"
    assert "Pizza" in p08["terms"]

def test_apply_findings_maps_to_nodes():
    fs = overlays.parse_findings("testdata/mini-review.md")
    nodes = [
        {"id": "x#Pizza", "curie": ":Pizza", "findings": []},
        {"id": "x#Topping", "curie": ":Topping", "findings": []},
    ]
    overlays.apply_findings(nodes, fs)
    pizza = next(n for n in nodes if n["curie"] == ":Pizza")
    assert any(f["code"] == "P08" and f["severity"] == "important" for f in pizza["findings"])
