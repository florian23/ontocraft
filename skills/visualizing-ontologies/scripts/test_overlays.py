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
