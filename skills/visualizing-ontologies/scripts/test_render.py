import json
import re
from pathlib import Path
import render

ASSETS = Path(__file__).resolve().parent.parent / "assets"

MODEL = {"meta": {"source": "x.ttl", "counts": {}}, "nodes": [
    {"id": "http://ex.org/onto#Pizza", "curie": ":Pizza", "label": {"en": "Pizza"}}], "edges": []}

def test_render_embeds_data_and_inlines_assets():
    html = render.render(MODEL, ASSETS)
    assert '"curie": ":Pizza"' in html or '"curie":":Pizza"' in html
    assert "/*{{DATA_JSON}}*/" not in html          # placeholder consumed
    assert "/*{{APP_JS}}*/" not in html
    assert "/*{{VENDOR_JS}}*/" not in html

def test_output_is_self_contained_no_external_resources():
    html = render.render(MODEL, ASSETS)
    # AC1: no external resource is fetched at load time
    assert not re.search(r'src\s*=\s*["\']https?://', html)
    assert not re.search(r'href\s*=\s*["\']https?://', html)
    assert not re.search(r'@import\s+url\(\s*["\']?https?://', html)
    assert not re.search(r'url\(\s*["\']?https?://', html)
    assert "<script src" not in html.replace(" ", "")   # all scripts inline

def test_output_within_size_budget():
    html = render.render(MODEL, ASSETS)
    assert len(html.encode("utf-8")) < 2_500_000       # AC2: < 2.5 MB

def test_embedded_json_parses_to_model():
    # Behavioral guard (not just substring): the injected data must be valid,
    # parseable JS/JSON, so a broken injection can't pass silently.
    html = render.render(MODEL, ASSETS)
    m = re.search(r'window\.__ONTO__ = (.*?);</script>', html, re.S)
    assert m, "data injection line not found / malformed"
    data = json.loads(m.group(1))              # <\/ is a valid JSON escape for /
    assert len(data["nodes"]) == len(MODEL["nodes"])
    assert data["nodes"][0]["curie"] == ":Pizza"


def test_generated_html_has_toolbar_and_edge_styles():
    html = render.render(MODEL, ASSETS)
    for hook in ['id="cy"', 'id="detail"', 'id="tree"', 'data-layout="dagre"',
                 'data-action="toggle-vowl"', 'id="search"']:
        assert hook in html, f"missing UI hook: {hook}"

def test_app_js_defines_four_edge_kinds_styling():
    html = render.render(MODEL, ASSETS)
    for kind in ["subClassOf", "restriction", "disjointWith", "equivalentClass", "inferred"]:
        assert kind in html, f"edge kind not styled: {kind}"

def test_app_has_focus_filter_and_large_graph_guard():
    html = render.render(MODEL, ASSETS)
    for token in ['LARGE_GRAPH_THRESHOLD', 'function focusNeighborhood', 'dagre',
                  'function applyFilter', 'concentric']:
        assert token in html, f"missing behavior: {token}"

def test_app_has_detail_and_overlays():
    html = render.render(MODEL, ASSETS)
    for token in ['function showDetail', 'function buildTree', 'cqs', 'findings',
                  'toggle-cq', 'toggle-findings']:
        assert token in html, f"missing: {token}"

def test_app_has_polish_features():
    html = render.render(MODEL, ASSETS)
    for token in ['toggle-theme', 'function exportPng', 'function exportSvg', 'function explainPath']:
        assert token in html, f"missing polish: {token}"


def test_overview_first_default_view():
    # Overview-first default (this task): hierarchical layout on load, a
    # depth limit with an escape hatch, noise hidden by default.
    html = render.render(MODEL, ASSETS)
    assert "INITIAL_DEPTH" in html
    assert "toggle-depth" in html
    # the old always-force default must be gone: the toolbar now marks the
    # dagre (Hierarchie) button as active, and dagre is what's actually run
    # unconditionally on load.
    assert re.search(r'data-layout="dagre"[^>]*class="on"', html) or \
           re.search(r'class="on"[^>]*data-layout="dagre"', html)
    assert "runLayout('dagre')" in html
    # layout must fit to the VISIBLE subgraph after hiding (else the graph looks empty)
    assert "cy.fit(cy.elements(':visible')" in html
    # tree navigator is collapsible and collapsed by default
    assert 'class="tree-children" hidden' in html


def test_reader_view_is_default_and_present():
    # The editorial "Codex" reader is view #1 (default visible); the graph is
    # now the second tab. Both live in one shell.
    html = render.render(MODEL, ASSETS)
    assert 'id="reader"' in html                       # reader pane exists
    assert 'id="graph-view"' in html                   # graph is the second view
    # segmented Lesen / Graph toggle
    assert 'data-view="reader"' in html
    assert 'data-view="graph"' in html
    assert "Lesen" in html and "Graph" in html
    # the reader render function this task introduces
    assert "function renderEntry" in html
    # reader is the one marked active on load (graph carries `hidden`)
    assert re.search(r'data-view="reader"[^>]*class="on"', html)
    assert re.search(r'id="graph-view"[^>]*hidden', html) or \
           re.search(r'hidden[^>]*id="graph-view"', html)


def test_editorial_palette_present():
    # The whole shell (reader AND restyled graph) uses the warm paper palette.
    html = render.render(MODEL, ASSETS)
    assert "#c05a36" in html                            # paper accent
    assert "Fraunces" in html and "Newsreader" in html  # editorial type


def test_fonts_are_embedded_offline():
    # Fonts must be baked in as base64 @font-face rules, not linked externally.
    html = render.render(MODEL, ASSETS)
    assert "@font-face" in html
    assert "data:font/woff2;base64," in html


def test_fonts_have_no_external_google_refs():
    # Proves the font embedding is truly offline: no Google Fonts host appears
    # anywhere in the generated document.
    html = render.render(MODEL, ASSETS)
    assert "fonts.googleapis.com" not in html
    assert "fonts.gstatic.com" not in html


def test_vowl_mode_is_not_a_no_op():
    html = render.render(MODEL, ASSETS)
    # the two branches of applyVowl's ellipse-shape ternary used to be identical
    # (a no-op); that exact dead-branch string must be gone.
    assert "vowl ? 'ellipse' : 'ellipse'" not in html
    # object-property edges must have a way to reveal their property label —
    # either a dedicated CSS-selector label style or the data(label) mapping.
    has_selector_label = bool(re.search(
        r'edge\[kind\s*=\s*"objectProperty"\][^;]*label', html))
    assert has_selector_label or "data(label)" in html


def test_graph_has_spacing_control():
    # Force layout must be tunable so nodes can be spread apart to avoid overlap.
    html = render.render(MODEL, ASSETS)
    assert 'id="spacing"' in html
    assert "coseSpec" in html           # tuned cose spec exists
    assert "nodeRepulsion" in html      # repulsion is actually configured
