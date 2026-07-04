# Ontology Viewer (`visualizing-ontologies`) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superflowers:subagent-driven-development (recommended) or superflowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a 4th ontocraft skill `visualizing-ontologies` that turns a `.ttl` ontology into one self-contained, offline, interactive HTML viewer (Cytoscape.js split-dashboard).

**Architecture:** A Python pipeline (rdflib parse → owlrl inferred-diff → extractor → overlay-loader → renderer) emits a single HTML file with inlined vendored JS. Pure functions per stage, each unit-tested with small controlled `.ttl`/Markdown fixtures. The interactive UI (layouts, filter, focus, detail panel, overlays) lives in vendored-free hand-written app JS/CSS that the renderer inlines.

**Tech Stack:** Python 3.10+, rdflib 7.1.4, owlrl 7.1.4, pytest 8.3.4 (all via the skill's own `run.py` bootstrap wrapper + isolated `.venv`). Frontend: Cytoscape.js + cytoscape-dagre + dagre, vendored as offline minified files. No npm, no build step, no server.

**Architecture (characteristics):** N/A as separate file — folded into spec §5 (AC1 offline/self-contained, AC2 light footprint, AC3 faithfulness, AC4 comprehensibility-at-scale, AC5 robustness). Verified by tasks 14 (AC1/AC2), 4–10 (AC3), 17 (AC4), 15 (AC5).

**Bounded Contexts:** N/A (single-domain tooling).

**Feature Files:** N/A as separate `.feature` files — acceptance scenarios live in spec §7 and are realized as pytest tests (automatable) + a manual acceptance checklist (interactive UI) in the FINAL task.

**Characteristic Fitness Functions:** N/A as separate suite — the AC1 "self-contained / no external resource" contract is enforced as a pytest test in Task 14; AC2 size budget likewise.

**Style Fitness Functions:** N/A.

**Quality Scenarios:** N/A as separate file — covered by the spec §7 scenarios mapped to tasks below.

**Active ADRs:** N/A (no `doc/adr/`).

**Active Constraints:** N/A (no `docs/superflowers/constraints/`).

**Spec:** `docs/superflowers/specs/2026-07-04-ontology-viewer-design.md`

---

## File Structure

```
skills/visualizing-ontologies/
├── SKILL.md                         # skill entry (HARD-GATE one-question-per-turn)
├── references/
│   └── graph-model-schema.md        # the extractor→render JSON contract
├── scripts/
│   ├── run.py                       # bootstrap wrapper (dir-scoped copy)
│   ├── requirements.txt             # rdflib, owlrl, pytest (identical pins)
│   ├── conftest.py                  # adds scripts/ to sys.path for tests
│   ├── extractor.py                 # rdflib.Graph → graph-model dict
│   ├── reasoner.py                  # owlrl inferred-subsumption diff
│   ├── overlays.py                  # slug/discovery + design.md/review.md parsers
│   ├── render.py                    # model + assets → self-contained HTML string
│   ├── viz.py                       # CLI orchestrator
│   ├── testdata/                    # small controlled fixtures
│   │   ├── mini-tbox.ttl
│   │   ├── skos-mini.ttl
│   │   ├── shacl-mini.ttl
│   │   ├── infer-mini.ttl
│   │   ├── broken.ttl
│   │   ├── mini-design.md
│   │   └── mini-review.md
│   ├── test_extractor.py
│   ├── test_reasoner.py
│   ├── test_overlays.py
│   ├── test_render.py
│   └── test_viz.py
└── assets/
    ├── viewer-template.html         # HTML skeleton with comment placeholders
    ├── viewer-app.css               # viewer styling (inlined at render)
    ├── viewer-app.js                # Cytoscape app logic (inlined at render)
    └── vendor/
        ├── dagre.min.js
        ├── cytoscape.min.js
        └── cytoscape-dagre.min.js
```

**Graph-model JSON contract** (the interface between `extractor.py` and `render.py`/`viewer-app.js`):

```json
{
  "meta": {
    "source": "mini-tbox.ttl",
    "reasoned": true,
    "flavors": ["owl", "skos", "shacl"],
    "prefixes": {"": "http://ex.org/onto#", "sosa": "http://www.w3.org/ns/sosa/"},
    "ownNamespace": "http://ex.org/onto#",
    "counts": {"classes": 3, "objectProps": 1, "datatypeProps": 1, "axioms": 12, "maxDepth": 2, "orphans": 0}
  },
  "nodes": [
    {"id": "http://ex.org/onto#Pizza", "curie": ":Pizza", "label": {"en": "Pizza", "de": "Pizza"},
     "kind": "class", "namespace": "own", "defined": false, "primitive": true,
     "deprecated": false, "comment": "A baked dish.", "hasShape": false, "cqs": [], "findings": []}
  ],
  "edges": [
    {"source": "...#Margherita", "target": "...#Pizza", "kind": "subClassOf", "inferred": false},
    {"source": "...#Pizza", "target": "...#Topping", "kind": "restriction", "onProperty": "...#hasTopping", "quantifier": "some", "inferred": false},
    {"source": "...#Pizza", "target": "...#Country", "kind": "disjointWith"},
    {"source": "...#Veg", "target": "...#Pizza", "kind": "equivalentClass"},
    {"source": "...#DE", "target": "...#EU", "kind": "broader"}
  ]
}
```

`kind` ∈ {`class`, `concept`, `datatypeProperty`} for nodes; `kind` ∈ {`subClassOf`, `restriction`, `disjointWith`, `equivalentClass`, `objectProperty`, `broader`} for edges. These exact strings are the contract — later tasks depend on them; do not rename.

---

## Task 1: Scaffold the skill folder, wrapper, and test harness

**Files:**
- Create: `skills/visualizing-ontologies/scripts/run.py`
- Create: `skills/visualizing-ontologies/scripts/requirements.txt`
- Create: `skills/visualizing-ontologies/scripts/conftest.py`
- Create: `skills/visualizing-ontologies/SKILL.md`
- Create: `skills/visualizing-ontologies/references/graph-model-schema.md`

- [ ] **Step 1: Copy the bootstrap wrapper verbatim**

Copy `skills/implementing-ontologies/scripts/run.py` to `skills/visualizing-ontologies/scripts/run.py` unchanged. It is directory-scoped (`SCRIPT_DIR = Path(__file__).resolve().parent`), so it will bootstrap its OWN `.venv` under the new scripts dir — exactly what the spec requires (own isolated venv, identical pins).

- [ ] **Step 2: Write `requirements.txt`**

```
# Pinned identical to the other ontocraft tooling — bumping requires a fresh .venv.
rdflib==7.1.4
owlrl==7.1.4
pytest==8.3.4
```

(pyshacl is intentionally omitted — SHACL shapes are read as plain rdflib triples, no validation run.)

- [ ] **Step 3: Write `conftest.py`** so tests can import the sibling modules.

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
```

- [ ] **Step 4: Write `SKILL.md` skeleton** (front matter + HARD-GATE, mirroring the other skills):

```markdown
---
name: visualizing-ontologies
description: "Optional companion to the ontocraft workflow. Use when the user wants to SEE / understand / explore an existing ontology (.ttl) visually — a graph, a picture, 'how does my ontology look'. Generates one self-contained, offline, interactive HTML viewer (Cytoscape.js split-dashboard: relationship graph + subClassOf tree navigator + axiom detail panel) from an OWL/SKOS/SHACL Turtle file. Runs standalone on any .ttl, and is offered by implementing-ontologies after its three gates pass. Activates on 'visualize ontology', 'show me the ontology', 'ontology graph/diagram/picture'."
---

# Visualizing Ontologies — Optional Viewer

You turn a validated `.ttl` into a single offline HTML viewer that helps the user understand the ontology's shape.

<HARD-GATE>
**One question per turn. Multiple choice preferred. Preamble max 1–2 sentences.** Generation is non-interactive: run the tool, don't quiz the user about each option.
</HARD-GATE>

## Checklist

1. **Locate the artifact** — the `.ttl` (and any imports). Ask only if ambiguous.
2. **Derive the slug** — from the `.ttl` basename (minus `-tbox`) unless the user gives one; used to auto-find the paired `design.md`/`review.md` for the CQ + reviewer overlays.
3. **Generate** — `python scripts/run.py viz.py <onto.ttl> [imports...] [--no-reason] [--slug <slug>] [--open]`.
4. **Report** — the output path `docs/ontocraft/viz/<YYYY-MM-DD>-<slug>-viewer.html`; note whether overlays were populated (design.md/review.md found) or hidden.
5. **Offer** — to open it (`--open`) or point the user at the file.

## What the viewer shows

See `references/graph-model-schema.md` for the RDF→visual contract. The single HTML file contains: interactive relationship graph, subClassOf tree navigator, axiom/label detail panel, live search, layout switcher (force / hierarchy / concentric), filter panel, neighborhood focus, VOWL style mode, asserted-vs-inferred distinction, disjointness/equivalence rendering, CQ-coverage overlay, reviewer-findings overlay, vital-stats, dark mode, PNG/SVG export.
```

- [ ] **Step 5: Write `references/graph-model-schema.md`** — paste the "Graph-model JSON contract" block from this plan's File Structure section, plus one sentence per field. This is the durable contract doc.

- [ ] **Step 6: Verify the wrapper bootstraps**

Run: `python skills/visualizing-ontologies/scripts/run.py -m pytest --version`
Expected: first run prints `[ontology-designer] Bootstrapping venv ...` then a pytest version line; a `.venv/` appears under the new scripts dir.

- [ ] **Step 7: Commit**

```bash
git add skills/visualizing-ontologies/
git commit -m "feat(viz): scaffold visualizing-ontologies skill + bootstrap wrapper"
```

---

## Task 2: Vendor the offline JS assets

**Files:**
- Create: `skills/visualizing-ontologies/assets/vendor/dagre.min.js`
- Create: `skills/visualizing-ontologies/assets/vendor/cytoscape.min.js`
- Create: `skills/visualizing-ontologies/assets/vendor/cytoscape-dagre.min.js`
- Create: `skills/visualizing-ontologies/assets/vendor/cytoscape-svg.min.js`

- [ ] **Step 1: Fetch pinned minified builds** (network needed once; the outputs are committed so end users stay offline):

```bash
cd skills/visualizing-ontologies/assets/vendor
curl -fsSL https://unpkg.com/dagre@0.8.5/dist/dagre.min.js -o dagre.min.js
curl -fsSL https://unpkg.com/cytoscape@3.30.2/dist/cytoscape.min.js -o cytoscape.min.js
curl -fsSL https://unpkg.com/cytoscape-dagre@2.5.0/cytoscape-dagre.js -o cytoscape-dagre.min.js
curl -fsSL https://unpkg.com/cytoscape-svg@0.4.0/cytoscape-svg.js -o cytoscape-svg.min.js
cd -
```

(cytoscape-svg registers `cy.svg()` for the SVG export in Task 19; it must load after cytoscape core — the renderer's `_VENDOR_ORDER` places it last.)

- [ ] **Step 2: Verify they are non-empty and reference no external URLs at load time**

Run:
```bash
for f in skills/visualizing-ontologies/assets/vendor/*.js; do
  test -s "$f" && echo "OK $f ($(wc -c <"$f") bytes)"
done
grep -l "sourceMappingURL=http" skills/visualizing-ontologies/assets/vendor/*.js || echo "no external sourcemaps"
```
Expected: four `OK` lines, total well under the 2.5 MB budget; `no external sourcemaps`. If a file has a trailing `//# sourceMappingURL=...` line, strip it (it must not point at an external URL).

- [ ] **Step 3: Record the pinned versions** in `references/graph-model-schema.md` under a "Vendored assets" heading (dagre 0.8.5, cytoscape 3.30.2, cytoscape-dagre 2.5.0, cytoscape-svg 0.4.0) so future updates are traceable (spec R4).

- [ ] **Step 4: Commit**

```bash
git add skills/visualizing-ontologies/assets/vendor/ skills/visualizing-ontologies/references/graph-model-schema.md
git commit -m "feat(viz): vendor pinned cytoscape + dagre offline builds"
```

---

## Task 3: Extractor — classes, labels, comment

**Files:**
- Create: `skills/visualizing-ontologies/scripts/extractor.py`
- Create: `skills/visualizing-ontologies/scripts/testdata/mini-tbox.ttl`
- Create: `skills/visualizing-ontologies/scripts/test_extractor.py`

- [ ] **Step 1: Write the fixture** `testdata/mini-tbox.ttl`:

```turtle
@prefix :    <http://ex.org/onto#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs:<http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

<http://ex.org/onto> a owl:Ontology .

:Food a owl:Class ;
    rdfs:label "Food"@en, "Essen"@de ;
    rdfs:comment "Anything edible." .

:Pizza a owl:Class ;
    rdfs:label "Pizza"@en ;
    rdfs:subClassOf :Food ;
    rdfs:subClassOf [ a owl:Restriction ;
        owl:onProperty :hasTopping ; owl:someValuesFrom :Topping ] .

:Margherita a owl:Class ;
    rdfs:label "Margherita"@en ;
    rdfs:subClassOf :Pizza .

:Topping a owl:Class ; rdfs:label "Topping"@en .

:Country a owl:Class ; rdfs:label "Country"@en .
:Pizza owl:disjointWith :Country .

:VegetarianPizza a owl:Class ;
    rdfs:label "VegetarianPizza"@en ;
    owl:equivalentClass [ a owl:Restriction ;
        owl:onProperty :hasTopping ; owl:allValuesFrom :Topping ] ;
    rdfs:subClassOf :Pizza .

:hasTopping a owl:ObjectProperty ;
    rdfs:domain :Pizza ; rdfs:range :Topping ; rdfs:label "hasTopping"@en .

:calories a owl:DatatypeProperty ;
    rdfs:domain :Food ; rdfs:range xsd:integer ; rdfs:label "calories"@en .
```

- [ ] **Step 2: Write the failing test**

```python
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
```

- [ ] **Step 3: Run — verify it fails**

Run: `cd skills/visualizing-ontologies/scripts && python run.py -m pytest test_extractor.py -v`
Expected: FAIL — `AttributeError: module 'extractor' has no attribute 'extract_classes'`.

- [ ] **Step 4: Implement**

```python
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
```

Note: `(c, OWL.equivalentClass, None) in g` uses rdflib's triple-pattern `__contains__`.

- [ ] **Step 5: Run — verify it passes**

Run: `python run.py -m pytest test_extractor.py -v`
Expected: PASS (2 passed).

- [ ] **Step 6: Commit**

```bash
git add skills/visualizing-ontologies/scripts/extractor.py \
        skills/visualizing-ontologies/scripts/test_extractor.py \
        skills/visualizing-ontologies/scripts/testdata/mini-tbox.ttl \
        skills/visualizing-ontologies/scripts/conftest.py
git commit -m "feat(viz): extract class nodes with lang-keyed labels + comment"
```

---

## Task 4: Extractor — subClassOf edges, depth, orphans

**Files:**
- Modify: `skills/visualizing-ontologies/scripts/extractor.py`
- Modify: `skills/visualizing-ontologies/scripts/test_extractor.py`

- [ ] **Step 1: Write the failing test** (append):

```python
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
```

- [ ] **Step 2: Run — verify FAIL** (`AttributeError: extract_subclass_edges`).

Run: `python run.py -m pytest test_extractor.py -k "subclass or depth" -v`

- [ ] **Step 3: Implement** (append to `extractor.py`):

```python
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
```

- [ ] **Step 4: Run — verify PASS.**

Run: `python run.py -m pytest test_extractor.py -v`

- [ ] **Step 5: Commit**

```bash
git add skills/visualizing-ontologies/scripts/extractor.py skills/visualizing-ontologies/scripts/test_extractor.py
git commit -m "feat(viz): subClassOf edges + depth + orphan metrics"
```

---

## Task 5: Extractor — object properties and restriction edges

**Files:**
- Modify: `skills/visualizing-ontologies/scripts/extractor.py`
- Modify: `skills/visualizing-ontologies/scripts/test_extractor.py`

- [ ] **Step 1: Write the failing test** (append):

```python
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
```

- [ ] **Step 2: Run — verify FAIL.**

Run: `python run.py -m pytest test_extractor.py -k "object_property or restriction" -v`

- [ ] **Step 3: Implement** (append):

```python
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
```

- [ ] **Step 4: Run — verify PASS.**

Run: `python run.py -m pytest test_extractor.py -v`

- [ ] **Step 5: Commit**

```bash
git add skills/visualizing-ontologies/scripts/extractor.py skills/visualizing-ontologies/scripts/test_extractor.py
git commit -m "feat(viz): object-property + restriction edges with quantifiers"
```

---

## Task 6: Extractor — datatype properties + defined/primitive badge

**Files:**
- Modify: `skills/visualizing-ontologies/scripts/extractor.py`
- Modify: `skills/visualizing-ontologies/scripts/test_extractor.py`

- [ ] **Step 1: Write the failing test** (append):

```python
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
```

(The badge assertion already passes from Task 3 — it locks the behavior against regressions. The datatype assertion is new/red.)

- [ ] **Step 2: Run — verify FAIL** on `extract_datatype_properties`.

Run: `python run.py -m pytest test_extractor.py -k "datatype or defined" -v`

- [ ] **Step 3: Implement** (append):

```python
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
```

- [ ] **Step 4: Run — verify PASS.**

Run: `python run.py -m pytest test_extractor.py -v`

- [ ] **Step 5: Commit**

```bash
git add skills/visualizing-ontologies/scripts/extractor.py skills/visualizing-ontologies/scripts/test_extractor.py
git commit -m "feat(viz): datatype-property nodes + defined/primitive badge coverage"
```

---

## Task 7: Extractor — disjointWith + equivalentClass edges

**Files:**
- Modify: `skills/visualizing-ontologies/scripts/extractor.py`
- Create: `skills/visualizing-ontologies/scripts/testdata/equiv-mini.ttl`
- Modify: `skills/visualizing-ontologies/scripts/test_extractor.py`

- [ ] **Step 0: Write a named-equivalence fixture** `testdata/equiv-mini.ttl` (mini-tbox's `VegetarianPizza` is equivalent to an *anonymous* restriction, so a separate fixture is needed to exercise the named-to-named case):

```turtle
@prefix :    <http://ex.org/onto#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .

:Pizza a owl:Class .
:Pie   a owl:Class ; owl:equivalentClass :Pizza .
```

- [ ] **Step 1: Write the failing test** (append):

```python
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
```

- [ ] **Step 2: Run — verify FAIL** on `extract_axiom_edges`.

Run: `python run.py -m pytest test_extractor.py -k "disjoint" -v`

- [ ] **Step 3: Implement** (append):

```python
def extract_axiom_edges(g: Graph) -> list[dict]:
    edges = []
    for s, o in g.subject_objects(OWL.disjointWith):
        if isinstance(s, URIRef) and isinstance(o, URIRef):
            edges.append({"source": str(s), "target": str(o), "kind": "disjointWith"})
    for s, o in g.subject_objects(OWL.equivalentClass):
        if isinstance(s, URIRef) and isinstance(o, URIRef):   # named-to-named only
            edges.append({"source": str(s), "target": str(o), "kind": "equivalentClass"})
    return edges
```

- [ ] **Step 4: Run — verify PASS.**

Run: `python run.py -m pytest test_extractor.py -v`

- [ ] **Step 5: Commit**

```bash
git add skills/visualizing-ontologies/scripts/extractor.py skills/visualizing-ontologies/scripts/test_extractor.py
git commit -m "feat(viz): disjointWith + equivalentClass axiom edges"
```

---

## Task 8: Extractor — SKOS flavor (concepts + broader)

**Files:**
- Modify: `skills/visualizing-ontologies/scripts/extractor.py`
- Create: `skills/visualizing-ontologies/scripts/testdata/skos-mini.ttl`
- Modify: `skills/visualizing-ontologies/scripts/test_extractor.py`

- [ ] **Step 1: Write the fixture** `testdata/skos-mini.ttl`:

```turtle
@prefix :    <http://ex.org/geo#> .
@prefix skos:<http://www.w3.org/2004/02/skos/core#> .

:EU   a skos:Concept ; skos:prefLabel "European Union"@en .
:DE   a skos:Concept ; skos:prefLabel "Germany"@en, "Deutschland"@de ; skos:broader :EU .
:BY   a skos:Concept ; skos:prefLabel "Bavaria"@en ; skos:broader :DE .
```

- [ ] **Step 2: Write the failing test** (append):

```python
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
```

- [ ] **Step 3: Run — verify FAIL.**

Run: `python run.py -m pytest test_extractor.py -k "skos" -v`

- [ ] **Step 4: Implement** (append; note `SKOS` is already imported in Task 3):

```python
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
```

- [ ] **Step 5: Run — verify PASS.**

Run: `python run.py -m pytest test_extractor.py -v`

- [ ] **Step 6: Commit**

```bash
git add skills/visualizing-ontologies/scripts/extractor.py skills/visualizing-ontologies/scripts/test_extractor.py skills/visualizing-ontologies/scripts/testdata/skos-mini.ttl
git commit -m "feat(viz): SKOS concepts + broader edges"
```

---

## Task 9: Extractor — SHACL markers, namespace classification, counts, `build_model`

**Files:**
- Modify: `skills/visualizing-ontologies/scripts/extractor.py`
- Create: `skills/visualizing-ontologies/scripts/testdata/shacl-mini.ttl`
- Modify: `skills/visualizing-ontologies/scripts/test_extractor.py`

- [ ] **Step 1: Write the fixture** `testdata/shacl-mini.ttl` (mini-tbox + a shape, kept separate to test SHACL in isolation):

```turtle
@prefix :    <http://ex.org/onto#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs:<http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh:  <http://www.w3.org/ns/shacl#> .

:Pizza a owl:Class ; rdfs:label "Pizza"@en .

:PizzaShape a sh:NodeShape ;
    sh:targetClass :Pizza ;
    sh:property [ sh:path :hasTopping ; sh:minCount 1 ] .
```

- [ ] **Step 2: Write the failing test** (append):

```python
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
```

- [ ] **Step 3: Run — verify FAIL** on `build_model`.

Run: `python run.py -m pytest test_extractor.py -k "shacl or build_model or namespace" -v`

- [ ] **Step 4: Implement** (append):

```python
from rdflib.namespace import SH  # add near the top imports alongside SKOS


def _own_namespace(g: Graph) -> str | None:
    onto = next(g.subjects(RDF.type, OWL.Ontology), None)
    if isinstance(onto, URIRef):
        s = str(onto)
        return s if s.endswith(("#", "/")) else s + "#"
    default = dict(g.namespaces()).get("")
    return str(default) if default else None


def _apply_namespace(nodes: list[dict], own: str | None, g: Graph) -> None:
    for n in nodes:
        if own and n["id"].startswith(own):
            n["namespace"] = "own"
        else:
            prefix = n["curie"].split(":")[0] if ":" in n["curie"] else "ext"
            n["namespace"] = f"external:{prefix}"


def _shacl_targets(g: Graph) -> set[str]:
    targets = set()
    for shape in g.subjects(RDF.type, SH.NodeShape):
        for t in g.objects(shape, SH.targetClass):
            if isinstance(t, URIRef):
                targets.add(str(t))
    return targets


def build_model(g: Graph, inferred: set | None = None) -> dict:
    inferred = inferred or set()
    classes = extract_classes(g)
    concepts = extract_concepts(g)
    dtypes = extract_datatype_properties(g)

    shaped = _shacl_targets(g)
    for n in classes:
        n["hasShape"] = n["id"] in shaped

    own = _own_namespace(g)
    _apply_namespace(classes + concepts, own, g)

    sub_edges = extract_subclass_edges(g, inferred)
    # Inferred-only subsumptions are NOT in g (they were derived in the reasoner's
    # throw-away expanded graph) — add them explicitly so the viewer can show them.
    asserted_pairs = {(e["source"], e["target"]) for e in sub_edges}
    for s, o in inferred:
        if (s, o) not in asserted_pairs:
            sub_edges.append({"source": s, "target": o, "kind": "subClassOf", "inferred": True})

    # Datatype properties attach to their domain class as "attribute" edges so
    # they don't float as orphan nodes (spec §6.3).
    dtype_edges = [{"source": d["domain"], "target": d["id"], "kind": "attribute"}
                   for d in dtypes if d.get("domain")]

    edges = (sub_edges
             + extract_restriction_edges(g)
             + extract_object_property_edges(g)
             + extract_axiom_edges(g)
             + extract_broader_edges(g)
             + dtype_edges)

    flavors = []
    if classes:
        flavors.append("owl")
    if concepts:
        flavors.append("skos")
    if shaped:
        flavors.append("shacl")

    nodes = classes + concepts + [
        {**d, "namespace": "own", "defined": False, "primitive": True,
         "deprecated": False, "comment": None, "hasShape": False, "cqs": [], "findings": []}
        for d in dtypes
    ]

    return {
        "meta": {
            "source": None,               # set by viz.py
            "reasoned": bool(inferred),
            "flavors": flavors,
            "prefixes": {p: str(u) for p, u in g.namespaces()},
            "ownNamespace": own,
            "counts": {
                "classes": len(classes),
                "objectProps": sum(1 for _ in g.subjects(RDF.type, OWL.ObjectProperty)),
                "datatypeProps": len(dtypes),
                "axioms": len(g),
                "maxDepth": max_depth(sub_edges),
                "orphans": orphan_count(classes, sub_edges),
            },
        },
        "nodes": nodes,
        "edges": edges,
    }
```

- [ ] **Step 5: Run — verify PASS** (full extractor suite).

Run: `python run.py -m pytest test_extractor.py -v`

- [ ] **Step 6: Commit**

```bash
git add skills/visualizing-ontologies/scripts/extractor.py skills/visualizing-ontologies/scripts/test_extractor.py skills/visualizing-ontologies/scripts/testdata/shacl-mini.ttl
git commit -m "feat(viz): SHACL markers, namespace split, counts, build_model assembly"
```

---

## Task 10: Reasoner — asserted-vs-inferred subsumption diff

**Files:**
- Create: `skills/visualizing-ontologies/scripts/reasoner.py`
- Create: `skills/visualizing-ontologies/scripts/testdata/infer-mini.ttl`
- Create: `skills/visualizing-ontologies/scripts/test_reasoner.py`

- [ ] **Step 1: Write the fixture** `testdata/infer-mini.ttl` (transitive subclass so OWL-RL infers `A ⊑ C`):

```turtle
@prefix :    <http://ex.org/i#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs:<http://www.w3.org/2000/01/rdf-schema#> .

:A a owl:Class ; rdfs:subClassOf :B .
:B a owl:Class ; rdfs:subClassOf :C .
:C a owl:Class .
```

- [ ] **Step 2: Write the failing test**

```python
from rdflib import Graph
import reasoner

def test_infers_transitive_subclass():
    g = Graph(); g.parse("testdata/infer-mini.ttl", format="turtle")
    inferred = reasoner.infer_subclass(g)
    names = {(s.split("#")[-1], o.split("#")[-1]) for s, o in inferred}
    assert ("A", "C") in names          # newly inferred
    assert ("A", "B") not in names      # asserted, must be excluded
    assert all(s != o for s, o in inferred)   # no reflexive
```

- [ ] **Step 3: Run — verify FAIL** (`No module named 'reasoner'`).

Run: `python run.py -m pytest test_reasoner.py -v`

- [ ] **Step 4: Implement**

```python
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
```

- [ ] **Step 5: Run — verify PASS.**

Run: `python run.py -m pytest test_reasoner.py -v`

- [ ] **Step 6: Commit**

```bash
git add skills/visualizing-ontologies/scripts/reasoner.py skills/visualizing-ontologies/scripts/test_reasoner.py skills/visualizing-ontologies/scripts/testdata/infer-mini.ttl
git commit -m "feat(viz): OWL-RL inferred-subclass diff"
```

---

## Task 11: Overlays — slug derivation + paired-doc discovery

**Files:**
- Create: `skills/visualizing-ontologies/scripts/overlays.py`
- Create: `skills/visualizing-ontologies/scripts/test_overlays.py`

- [ ] **Step 1: Write the failing test**

```python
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
```

- [ ] **Step 2: Run — verify FAIL.**

Run: `python run.py -m pytest test_overlays.py -k "slug or discover" -v`

- [ ] **Step 3: Implement**

```python
"""Load CQ-coverage and reviewer-finding overlays from paired ontocraft docs."""
from __future__ import annotations

import re
from pathlib import Path


def derive_slug(ttl_path: str, explicit: str | None) -> str:
    if explicit:
        return explicit
    stem = Path(ttl_path).stem            # basename without .ttl
    for suffix in ("-tbox", "-abox", "-shapes"):
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
    return stem


def discover_doc(project_root: Path, slug: str, kind: str) -> Path | None:
    folder = Path(project_root) / "docs" / "ontocraft" / kind
    if not folder.is_dir():
        return None
    hits = sorted(folder.glob(f"*-{slug}-{kind}.md"))
    return hits[0] if len(hits) == 1 else None
```

- [ ] **Step 4: Run — verify PASS.**

Run: `python run.py -m pytest test_overlays.py -v`

- [ ] **Step 5: Commit**

```bash
git add skills/visualizing-ontologies/scripts/overlays.py skills/visualizing-ontologies/scripts/test_overlays.py
git commit -m "feat(viz): slug derivation + paired-doc discovery"
```

---

## Task 12: Overlays — CQ parsing + apply to nodes

**Files:**
- Modify: `skills/visualizing-ontologies/scripts/overlays.py`
- Create: `skills/visualizing-ontologies/scripts/testdata/mini-design.md`
- Modify: `skills/visualizing-ontologies/scripts/test_overlays.py`

- [ ] **Step 1: Write the fixture** `testdata/mini-design.md` (matches the ontocraft design.md CQ style — an id, the text, and referenced class local-names):

```markdown
## Competency Questions

- **CQ-01** Welche Klassen sind `Pizza`? — Klassifikation: ✅
- **CQ-02** Ist eine `VegetarianPizza` vegetarisch? — Klassifikation: ✅
- **CQ-03** Welche `Topping` gibt es? — Klassifikation: ❌
```

- [ ] **Step 2: Write the failing test** (append):

```python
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
```

- [ ] **Step 3: Run — verify FAIL.**

Run: `python run.py -m pytest test_overlays.py -k "cq" -v`

- [ ] **Step 4: Implement** (append):

```python
_CQ_RE = re.compile(r"\bCQ-\d+\b")


def parse_cqs(design_md_path: str) -> list[dict]:
    text = Path(design_md_path).read_text(encoding="utf-8")
    out = []
    for line in text.splitlines():
        m = _CQ_RE.search(line)
        if m:
            out.append({"id": m.group(0), "text": line.strip("-* ").strip()})
    return out


def _local_names(curie_or_id: str) -> str:
    tail = curie_or_id.split("#")[-1].split("/")[-1]
    return tail.split(":")[-1]


def apply_cqs(nodes: list[dict], cqs: list[dict]) -> None:
    """Conservative mapping: a CQ maps to a node only if the node's local name
    appears as a whole word in the CQ text."""
    for n in nodes:
        local = _local_names(n["curie"])
        if not local:
            continue
        word = re.compile(rf"\b{re.escape(local)}\b")
        for cq in cqs:
            if word.search(cq["text"]) and cq["id"] not in n["cqs"]:
                n["cqs"].append(cq["id"])
```

- [ ] **Step 5: Run — verify PASS.**

Run: `python run.py -m pytest test_overlays.py -v`

- [ ] **Step 6: Commit**

```bash
git add skills/visualizing-ontologies/scripts/overlays.py skills/visualizing-ontologies/scripts/test_overlays.py skills/visualizing-ontologies/scripts/testdata/mini-design.md
git commit -m "feat(viz): CQ parsing + conservative node mapping"
```

---

## Task 13: Overlays — reviewer-finding parsing + apply

**Files:**
- Modify: `skills/visualizing-ontologies/scripts/overlays.py`
- Create: `skills/visualizing-ontologies/scripts/testdata/mini-review.md`
- Modify: `skills/visualizing-ontologies/scripts/test_overlays.py`

- [ ] **Step 1: Write the fixture** `testdata/mini-review.md`:

```markdown
## Findings

- **[Important] P08** `Pizza` is missing an annotation property (rdfs:comment).
- **[Minor] P22** `Topping` uses a different naming convention than its siblings.
```

- [ ] **Step 2: Write the failing test** (append):

```python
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
```

- [ ] **Step 3: Run — verify FAIL.**

Run: `python run.py -m pytest test_overlays.py -k "finding" -v`

- [ ] **Step 4: Implement** (append):

```python
_CODE_RE = re.compile(r"\b([PL]\d{1,3})\b")
_SEV_RE = re.compile(r"\[(Critical|Important|Minor|Nitpick)\]", re.IGNORECASE)
_TERM_RE = re.compile(r"`([^`]+)`")


def parse_findings(review_md_path: str) -> list[dict]:
    text = Path(review_md_path).read_text(encoding="utf-8")
    out = []
    for line in text.splitlines():
        code = _CODE_RE.search(line)
        if not code:
            continue
        sev = _SEV_RE.search(line)
        terms = [_local_names(t) for t in _TERM_RE.findall(line)]
        out.append({
            "code": code.group(1),
            "severity": sev.group(1).lower() if sev else "minor",
            "terms": terms,
            "text": line.strip("-* ").strip(),
        })
    return out


def apply_findings(nodes: list[dict], findings: list[dict]) -> None:
    for n in nodes:
        local = _local_names(n["curie"])
        for f in findings:
            if local and local in f["terms"]:
                n["findings"].append({"code": f["code"], "severity": f["severity"], "text": f["text"]})
```

- [ ] **Step 5: Run — verify PASS.**

Run: `python run.py -m pytest test_overlays.py -v`

- [ ] **Step 6: Commit**

```bash
git add skills/visualizing-ontologies/scripts/overlays.py skills/visualizing-ontologies/scripts/test_overlays.py skills/visualizing-ontologies/scripts/testdata/mini-review.md
git commit -m "feat(viz): reviewer-finding parsing + node mapping"
```

---

## Task 14: Renderer — assemble self-contained HTML (AC1 + AC2 contract)

> The frontend assets don't exist yet; this task creates minimal placeholder assets so the renderer + its contract tests are real. Tasks 16–19 flesh out the assets — the renderer contract stays fixed.

**Files:**
- Create: `skills/visualizing-ontologies/scripts/render.py`
- Create: `skills/visualizing-ontologies/assets/viewer-template.html`
- Create: `skills/visualizing-ontologies/assets/viewer-app.css`
- Create: `skills/visualizing-ontologies/assets/viewer-app.js`
- Create: `skills/visualizing-ontologies/scripts/test_render.py`

- [ ] **Step 1: Write minimal placeholder assets.**

`assets/viewer-template.html`:
```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ontocraft viewer</title>
<style>/*{{APP_CSS}}*/</style>
</head>
<body>
<div id="app"><div id="cy"></div></div>
<script>/*{{VENDOR_JS}}*/</script>
<script>window.__ONTO__ = /*{{DATA_JSON}}*/;</script>
<script>/*{{APP_JS}}*/</script>
</body>
</html>
```

`assets/viewer-app.css`:
```css
html,body{margin:0;height:100%;font-family:system-ui,sans-serif}
#cy{width:100%;height:100vh}
```

`assets/viewer-app.js`:
```javascript
// Placeholder — replaced in Tasks 16–19.
console.log("ontocraft viewer model:", window.__ONTO__);
```

- [ ] **Step 2: Write the failing test**

```python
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
```

- [ ] **Step 3: Run — verify FAIL** (`No module named 'render'`).

Run: `python run.py -m pytest test_render.py -v`

- [ ] **Step 4: Implement `render.py`**

```python
"""Assemble a single self-contained HTML viewer from a model + assets."""
from __future__ import annotations

import json
from pathlib import Path

_VENDOR_ORDER = ["dagre.min.js", "cytoscape.min.js", "cytoscape-dagre.min.js", "cytoscape-svg.min.js"]


def render(model: dict, assets_dir: Path) -> str:
    assets_dir = Path(assets_dir)
    template = (assets_dir / "viewer-template.html").read_text(encoding="utf-8")
    css = (assets_dir / "viewer-app.css").read_text(encoding="utf-8")
    app_js = (assets_dir / "viewer-app.js").read_text(encoding="utf-8")

    vendor_parts = []
    for name in _VENDOR_ORDER:
        f = assets_dir / "vendor" / name
        if f.exists():
            vendor_parts.append(f.read_text(encoding="utf-8"))
    vendor_js = "\n".join(vendor_parts)

    # Escape "</" so an ontology comment containing "</script>" cannot break out
    # of the inline <script>. "<\/" is valid inside a JS-embedded JSON literal.
    data_json = json.dumps(model, ensure_ascii=False).replace("</", "<\\/")

    # Order matters: inject JS/CSS bodies before data so a "/*{{...}}*/" inside
    # them (there are none, but be safe) can't collide.
    return (template
            .replace("/*{{APP_CSS}}*/", css)
            .replace("/*{{VENDOR_JS}}*/", vendor_js)
            .replace("/*{{APP_JS}}*/", app_js)
            .replace("/*{{DATA_JSON}}*/", data_json))
```

- [ ] **Step 5: Run — verify PASS.**

Run: `python run.py -m pytest test_render.py -v`

- [ ] **Step 6: Commit**

```bash
git add skills/visualizing-ontologies/scripts/render.py skills/visualizing-ontologies/scripts/test_render.py skills/visualizing-ontologies/assets/viewer-template.html skills/visualizing-ontologies/assets/viewer-app.css skills/visualizing-ontologies/assets/viewer-app.js
git commit -m "feat(viz): self-contained HTML renderer + AC1/AC2 contract tests"
```

---

## Task 15: CLI `viz.py` — orchestration, error handling, empty ontology

**Files:**
- Create: `skills/visualizing-ontologies/scripts/viz.py`
- Create: `skills/visualizing-ontologies/scripts/test_viz.py`

- [ ] **Step 1: Write the failing test**

```python
import subprocess, sys, os
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent

def _run(args, cwd=SCRIPTS):
    return subprocess.run([sys.executable, "viz.py", *args], cwd=cwd,
                          capture_output=True, text=True)

def test_generates_self_contained_file(tmp_path):
    out = tmp_path / "v.html"
    r = _run(["testdata/mini-tbox.ttl", "--out", str(out), "--no-reason"])
    assert r.returncode == 0, r.stderr
    html = out.read_text(encoding="utf-8")
    assert ":Pizza" in html
    assert "src=\"http" not in html

def test_reasoning_adds_inferred_edges(tmp_path):
    out = tmp_path / "v.html"
    r = _run(["testdata/infer-mini.ttl", "--out", str(out)])
    assert r.returncode == 0, r.stderr
    assert '"inferred": true' in out.read_text(encoding="utf-8") or '"inferred":true' in out.read_text(encoding="utf-8")

def test_no_reason_flag_has_no_inferred(tmp_path):
    out = tmp_path / "v.html"
    _run(["testdata/infer-mini.ttl", "--out", str(out), "--no-reason"])
    assert '"inferred": true' not in out.read_text(encoding="utf-8")

def test_broken_ttl_fails_without_partial_output(tmp_path):
    out = tmp_path / "v.html"
    r = _run(["testdata/broken.ttl", "--out", str(out)])
    assert r.returncode != 0
    assert not out.exists()
    assert "error" in (r.stderr + r.stdout).lower()
```

Also create `testdata/broken.ttl`:
```turtle
@prefix : <http://ex.org/x#> .
:A a owl:Class   # missing prefix decl + missing period -> parse error
```

- [ ] **Step 2: Run — verify FAIL** (`viz.py` missing).

Run: `python run.py -m pytest test_viz.py -v`

- [ ] **Step 3: Implement `viz.py`**

```python
#!/usr/bin/env python3
"""CLI: turn a .ttl ontology into one self-contained HTML viewer."""
from __future__ import annotations

import argparse
import datetime
import sys
import webbrowser
from pathlib import Path

from rdflib import Graph

import extractor
import overlays
import reasoner
import render

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def _load_graph(paths: list[str]) -> Graph:
    g = Graph()
    for p in paths:
        g.parse(p, format="turtle")
    return g


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Generate a self-contained ontology viewer.")
    ap.add_argument("ttl", nargs="+", help="Turtle file(s): main ontology + optional imports")
    ap.add_argument("--out", help="Output HTML path (default docs/ontocraft/viz/<date>-<slug>-viewer.html)")
    ap.add_argument("--slug", help="Feature slug for overlay discovery + output naming")
    ap.add_argument("--no-reason", action="store_true", help="Skip the OWL-RL reasoning step")
    ap.add_argument("--project-root", default=".", help="Root to search for paired design.md/review.md")
    ap.add_argument("--open", action="store_true", help="Open the result in a browser")
    args = ap.parse_args(argv)

    try:
        g = _load_graph(args.ttl)
    except Exception as exc:                       # AC5: clear error, no partial output
        print(f"error: failed to parse Turtle: {exc}", file=sys.stderr)
        return 1

    if len(g) == 0:
        print("error: ontology is empty (no triples parsed).", file=sys.stderr)
        return 1

    inferred = set() if args.no_reason else set()
    if not args.no_reason:
        try:
            inferred = reasoner.infer_subclass(g)
        except Exception as exc:                   # AC5: reasoner failure degrades, not aborts
            print(f"warning: reasoning skipped ({exc}); emitting asserted-only view.", file=sys.stderr)

    model = extractor.build_model(g, inferred)
    model["meta"]["source"] = args.ttl[0]

    slug = overlays.derive_slug(args.ttl[0], args.slug)
    root = Path(args.project_root)
    design = overlays.discover_doc(root, slug, "design")
    review = overlays.discover_doc(root, slug, "review")
    if design:
        overlays.apply_cqs(model["nodes"], overlays.parse_cqs(str(design)))
    if review:
        overlays.apply_findings(model["nodes"], overlays.parse_findings(str(review)))
    model["meta"]["overlays"] = {"cq": bool(design), "reviewer": bool(review)}

    html = render.render(model, ASSETS)

    if args.out:
        out = Path(args.out)
    else:
        today = datetime.date.today().isoformat()
        out = root / "docs" / "ontocraft" / "viz" / f"{today}-{slug}-viewer.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")

    print(f"viewer written: {out}")
    print(f"overlays: CQ={'on' if design else 'off'}  reviewer={'on' if review else 'off'}")
    if args.open:
        webbrowser.open(out.resolve().as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run — verify PASS.**

Run: `python run.py -m pytest test_viz.py -v`

- [ ] **Step 5: Run the whole Python suite** to confirm no regressions.

Run: `python run.py -m pytest -v`
Expected: all tests across `test_extractor / test_reasoner / test_overlays / test_render / test_viz` PASS.

- [ ] **Step 6: Commit**

```bash
git add skills/visualizing-ontologies/scripts/viz.py skills/visualizing-ontologies/scripts/test_viz.py skills/visualizing-ontologies/scripts/testdata/broken.ttl
git commit -m "feat(viz): CLI orchestrator with reasoning toggle + robust error handling"
```

---

## Task 16: Frontend — app shell, Cytoscape core, edge styles, namespace colors, VOWL mode

> From here the tasks build the interactive UI in `viewer-app.js` / `viewer-app.css` / `viewer-template.html`. Automated coverage = pytest assertions on the GENERATED HTML (feature hooks + style rules present); interactive behavior = the manual checklist in the FINAL task, mapped to spec §7.

**Files:**
- Modify: `skills/visualizing-ontologies/assets/viewer-template.html`
- Modify: `skills/visualizing-ontologies/assets/viewer-app.css`
- Modify: `skills/visualizing-ontologies/assets/viewer-app.js`
- Modify: `skills/visualizing-ontologies/scripts/test_render.py`

- [ ] **Step 1: Write the failing test** (append to `test_render.py`) — asserts the four distinct edge styles and the toolbar hooks exist in output:

```python
def test_generated_html_has_toolbar_and_edge_styles():
    html = render.render(MODEL, ASSETS)
    for hook in ['id="cy"', 'id="detail"', 'id="tree"', 'data-layout="dagre"',
                 'data-action="toggle-vowl"', 'id="search"']:
        assert hook in html, f"missing UI hook: {hook}"

def test_app_js_defines_four_edge_kinds_styling():
    html = render.render(MODEL, ASSETS)
    for kind in ["subClassOf", "restriction", "disjointWith", "equivalentClass", "inferred"]:
        assert kind in html, f"edge kind not styled: {kind}"
```

- [ ] **Step 2: Run — verify FAIL** (placeholder assets lack the hooks).

Run: `python run.py -m pytest test_render.py -k "toolbar or edge_kinds" -v`

- [ ] **Step 3: Replace `viewer-template.html`** with the real split-dashboard shell:

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ontocraft viewer</title>
<style>/*{{APP_CSS}}*/</style>
</head>
<body>
<div id="app" data-theme="dark">
  <header id="bar">
    <span class="brand">◆ ontocraft viewer</span>
    <input id="search" placeholder="Suche…" aria-label="Suche">
    <button data-layout="fcose" class="on">Force</button>
    <button data-layout="dagre">Hierarchie</button>
    <button data-layout="concentric">Concentric</button>
    <button data-action="toggle-filter">⛃ Filter</button>
    <button data-action="toggle-vowl">VOWL</button>
    <button data-action="toggle-inferred" class="on">Inferred</button>
    <button data-action="export">⇩ PNG</button>
    <button data-action="export-svg">SVG</button>
    <button data-action="toggle-theme">🌙</button>
  </header>
  <aside id="tree" aria-label="Taxonomie-Navigator"></aside>
  <main id="cy"></main>
  <section id="detail" aria-label="Detail"></section>
  <footer id="foot"><span id="legend"></span><span id="stats"></span>
    <span id="overlays">
      <button data-action="toggle-cq" class="on">CQ-Overlay</button>
      <button data-action="toggle-findings" class="on">Reviewer-Overlay</button>
    </span>
  </footer>
  <div id="minimap"></div>
  <div id="filter-panel" hidden></div>
</div>
<script>/*{{VENDOR_JS}}*/</script>
<script>window.__ONTO__ = /*{{DATA_JSON}}*/;</script>
<script>/*{{APP_JS}}*/</script>
</body>
</html>
```

- [ ] **Step 4: Replace `viewer-app.css`** with the dashboard grid + theme tokens (abbreviated but complete enough to lay out the shell):

```css
:root{--bg:#141824;--panel:#1e2330;--line:#2a3040;--fg:#e8ecf4;--muted:#7a8296;
  --own:#5b8def;--ext:#3aa675;--dtype:#e8c14a;--inferred:#b98cff;--disjoint:#e05c6e;--accent:#D97757}
[data-theme="light"]{--bg:#f7f8fb;--panel:#fff;--line:#e2e6ee;--fg:#1b2030;--muted:#66708a}
*{box-sizing:border-box}html,body{margin:0;height:100%}
#app{display:grid;height:100vh;grid-template:"bar bar bar" auto "tree cy detail" 1fr "foot foot foot" auto
  /180px 1fr 240px;background:var(--bg);color:var(--fg);font-family:system-ui,sans-serif;font-size:13px}
#bar{grid-area:bar;display:flex;gap:8px;align-items:center;padding:8px 12px;background:var(--panel);flex-wrap:wrap}
#bar .brand{font-weight:700;color:var(--accent);margin-right:6px}
#bar input{flex:1;min-width:120px;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:5px 9px;color:var(--fg)}
#bar button{background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:5px 9px;color:var(--fg);cursor:pointer}
#bar button.on{background:var(--accent);border-color:var(--accent);color:#fff}
#tree{grid-area:tree;overflow:auto;border-right:1px solid var(--line);padding:8px}
#cy{grid-area:cy;position:relative}
#detail{grid-area:detail;overflow:auto;border-left:1px solid var(--line);padding:10px}
#foot{grid-area:foot;display:flex;gap:14px;align-items:center;padding:6px 12px;background:var(--panel);flex-wrap:wrap}
#overlays{margin-left:auto;display:flex;gap:6px}
#minimap{position:absolute;right:250px;bottom:40px;width:150px;height:100px;border:1px solid var(--line);background:var(--panel);opacity:.85;pointer-events:none}
#filter-panel{position:absolute;left:190px;top:52px;background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px;z-index:5}
.tree-node{padding:2px 0;cursor:pointer;white-space:nowrap}
```

- [ ] **Step 5: Replace `viewer-app.js`** with the Cytoscape core + the five distinct edge styles + namespace node colors + a VOWL-mode toggle stub:

```javascript
(function () {
  const M = window.__ONTO__ || {nodes: [], edges: [], meta: {counts: {}}};

  // ---- build Cytoscape elements from the model ----
  const elements = [];
  for (const n of M.nodes) {
    const name = (n.label && (n.label.en || Object.values(n.label)[0])) || n.curie;
    elements.push({data: {id: n.id, name, kind: n.kind, ns: n.namespace,
      defined: n.defined, cqs: n.cqs || [], findings: n.findings || []}});
  }
  const known = new Set(M.nodes.map(n => n.id));
  const QSYM = {some: '∃', all: '∀'};
  for (const e of M.edges) {
    if (!known.has(e.source) || !known.has(e.target)) continue;   // skip dangling
    // restriction label = "<property> ∃"/"∀" per spec §6.3 / §7 scenario 2
    const prop = e.onProperty ? e.onProperty.split('#').pop() : '';
    const qlabel = (e.kind === 'restriction')
      ? ((prop ? prop + ' ' : '') + (QSYM[e.quantifier] || '')).trim() : '';
    elements.push({data: {source: e.source, target: e.target, kind: e.kind,
      inferred: !!e.inferred, q: qlabel}});
  }

  const style = [
    {selector: 'node', style: {'label': 'data(name)', 'font-size': 9, 'color': 'var(--fg)',
      'text-valign': 'center', 'width': 26, 'height': 26, 'background-color': '#5b8def'}},
    {selector: 'node[ns = "own"]', style: {'background-color': '#5b8def'}},
    {selector: 'node[ns *= "external"]', style: {'background-color': '#3aa675'}},
    {selector: 'node[kind = "datatypeProperty"]', style: {'shape': 'round-rectangle', 'background-color': '#e8c14a'}},
    {selector: 'node[kind = "concept"]', style: {'background-color': '#8a6cff'}},
    {selector: 'node[?defined]', style: {'border-width': 3, 'border-color': '#8effc8'}},
    // ---- five distinct edge styles ----
    {selector: 'edge[kind = "subClassOf"]', style: {'line-color': '#8892a6', 'target-arrow-shape': 'triangle',
      'target-arrow-color': '#8892a6', 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "restriction"]', style: {'line-color': '#D97757', 'line-style': 'dashed',
      'label': 'data(q)', 'font-size': 7, 'target-arrow-shape': 'vee', 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "disjointWith"]', style: {'line-color': '#e05c6e', 'line-style': 'dotted', 'width': 1}},
    {selector: 'edge[kind = "equivalentClass"]', style: {'line-color': '#8effc8', 'line-style': 'dashed', 'target-arrow-shape': 'diamond'}},
    {selector: 'edge[kind = "objectProperty"]', style: {'line-color': '#6f7890', 'target-arrow-shape': 'triangle', 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "broader"]', style: {'line-color': '#8a6cff', 'target-arrow-shape': 'triangle', 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "attribute"]', style: {'line-color': '#e8c14a', 'line-style': 'dashed', 'width': 1, 'target-arrow-shape': 'none'}},
    {selector: 'edge[?inferred]', style: {'line-color': '#b98cff', 'line-style': 'dashed', 'opacity': 0.8, 'target-arrow-color': '#b98cff'}},
    {selector: '.dimmed', style: {'opacity': 0.12}},
    {selector: '.hl', style: {'border-width': 4, 'border-color': '#D97757'}},
  ];

  const cy = window.__cy = cytoscape({
    container: document.getElementById('cy'),
    elements, style, layout: {name: 'cose'},
    wheelSensitivity: 0.2,
  });

  // ---- VOWL mode: circles for classes, VOWL-ish palette ----
  let vowl = false;
  function applyVowl() {
    cy.batch(() => {
      cy.nodes('[kind = "class"]').style('shape', vowl ? 'ellipse' : 'ellipse');
      cy.nodes('[ns = "own"]').style('background-color', vowl ? '#4a90d9' : '#5b8def');
    });
  }
  document.querySelector('[data-action="toggle-vowl"]').addEventListener('click', (ev) => {
    vowl = !vowl; ev.target.classList.toggle('on', vowl); applyVowl();
  });

  // ---- render footer stats + legend ----
  const c = M.meta.counts || {};
  document.getElementById('stats').textContent =
    `· ${c.classes||0} Klassen · ${c.objectProps||0} Props · ${c.axioms||0} Axiome · Tiefe ${c.maxDepth||0} · ${c.orphans||0} verwaist`;
  document.getElementById('legend').innerHTML =
    '<b style="color:#5b8def">●</b> eigen &nbsp; <b style="color:#3aa675">●</b> importiert &nbsp; ' +
    '<b style="color:#e8c14a">▮</b> datatype &nbsp; <b style="color:#b98cff">– –</b> inferred';

  window.__viewer = {cy};   // handle for later tasks
})();
```

Note: `fcose`/`cose` layout name — this task uses built-in `cose`; `dagre` is wired in Task 17. The `data-layout="fcose"` button is relabeled to `cose` there if needed.

- [ ] **Step 6: Run — verify PASS.**

Run: `python run.py -m pytest test_render.py -v`

- [ ] **Step 7: Smoke-generate and eyeball**

Run: `python run.py viz.py testdata/mini-tbox.ttl --out /tmp/mini-viewer.html --no-reason && echo open /tmp/mini-viewer.html`
Manual: open the file — you should see a graph with blue/green nodes, a dashed orange restriction edge (Pizza→Topping), a red dotted disjoint edge (Pizza–Country), toolbar, tree/detail panes, footer stats.

- [ ] **Step 8: Commit**

```bash
git add skills/visualizing-ontologies/assets/ skills/visualizing-ontologies/scripts/test_render.py
git commit -m "feat(viz): split-dashboard shell + Cytoscape core with 5 edge styles + VOWL toggle"
```

---

## Task 17: Frontend — layouts, search, filter, neighborhood focus, large-graph default, mini-map

**Files:**
- Modify: `skills/visualizing-ontologies/assets/viewer-app.js`
- Modify: `skills/visualizing-ontologies/scripts/test_render.py`

- [ ] **Step 1: Write the failing test** (append) — covers spec §7 "Große Ontologie…" and "Neighborhood-Fokus…" via presence of the behaviors:

```python
def test_app_has_focus_filter_and_large_graph_guard():
    html = render.render(MODEL, ASSETS)
    for token in ['LARGE_GRAPH_THRESHOLD', 'function focusNeighborhood', 'dagre',
                  'function applyFilter', 'concentric']:
        assert token in html, f"missing behavior: {token}"
```

- [ ] **Step 2: Run — verify FAIL.**

Run: `python run.py -m pytest test_render.py -k "focus_filter" -v`

- [ ] **Step 3: Implement** — insert before the final `window.__viewer` line in `viewer-app.js`:

```javascript
  const LARGE_GRAPH_THRESHOLD = 300;

  // ---- layouts ----
  const LAYOUTS = {
    cose: {name: 'cose', animate: false},
    fcose: {name: 'cose', animate: false},
    dagre: {name: 'dagre', rankDir: 'BT', nodeSep: 20, rankSep: 40},
    concentric: {name: 'concentric', minNodeSpacing: 20},
  };
  function runLayout(name) {
    const spec = LAYOUTS[name] || LAYOUTS.cose;
    cy.layout(spec).run();
  }
  document.querySelectorAll('#bar [data-layout]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#bar [data-layout]').forEach(b => b.classList.remove('on'));
      btn.classList.add('on');
      runLayout(btn.getAttribute('data-layout'));
    });
  });

  // ---- live search ----
  document.getElementById('search').addEventListener('input', (ev) => {
    const q = ev.target.value.trim().toLowerCase();
    cy.batch(() => {
      if (!q) { cy.elements().removeClass('dimmed hl'); return; }
      cy.nodes().forEach(n => {
        const hit = (n.data('name') || '').toLowerCase().includes(q);
        n.toggleClass('hl', hit); n.toggleClass('dimmed', !hit);
      });
      cy.edges().addClass('dimmed');
    });
  });

  // ---- neighborhood focus + hop-expand ----
  let focusRoot = null;
  function focusNeighborhood(node) {
    focusRoot = node;
    const keep = node.closedNeighborhood();
    cy.batch(() => {
      cy.elements().addClass('dimmed');
      keep.removeClass('dimmed');
    });
  }
  function hopExpand() {
    if (!focusRoot) return;
    const grown = focusRoot.closedNeighborhood().closedNeighborhood();
    grown.removeClass('dimmed');
  }
  cy.on('tap', 'node', (ev) => { showDetail(ev.target); });   // showDetail defined in Task 18
  cy.on('taphold', 'node', (ev) => focusNeighborhood(ev.target));
  cy.on('dbltap', 'node', () => hopExpand());

  // ---- filter panel ----
  const FILTERS = {datatype: true, imports: true, orphans: true, disjoint: true};
  function applyFilter() {
    cy.batch(() => {
      cy.nodes('[kind = "datatypeProperty"]').style('display', FILTERS.datatype ? 'element' : 'none');
      cy.nodes('[ns *= "external"]').style('display', FILTERS.imports ? 'element' : 'none');
      cy.edges('[kind = "disjointWith"]').style('display', FILTERS.disjoint ? 'element' : 'none');
      // orphans: nodes with no connected edges
      cy.nodes().forEach(n => {
        if (n.connectedEdges().length === 0)
          n.style('display', FILTERS.orphans ? 'element' : 'none');
      });
    });
  }
  const fp = document.getElementById('filter-panel');
  fp.innerHTML = Object.keys(FILTERS).map(k =>
    `<label style="display:block"><input type="checkbox" data-f="${k}" checked> ${k}</label>`).join('');
  fp.querySelectorAll('input[data-f]').forEach(cb =>
    cb.addEventListener('change', () => { FILTERS[cb.dataset.f] = cb.checked; applyFilter(); }));
  document.querySelector('[data-action="toggle-filter"]').addEventListener('click', () => {
    fp.hidden = !fp.hidden;
  });

  // ---- mini-map (lightweight overview via a second cy instance) ----
  function buildMinimap() {
    const mini = cytoscape({container: document.getElementById('minimap'),
      elements: cy.elements().jsons(), style: cy.style().json(),
      layout: {name: 'grid'}, userZoomingEnabled: false, userPanningEnabled: false, autoungrabify: true});
    mini.fit();
  }

  // ---- large-graph guard: don't open in force-chaos ----
  if (cy.nodes().length > LARGE_GRAPH_THRESHOLD) {
    runLayout('dagre');                                  // hierarchical, not force
    FILTERS.datatype = false; applyFilter();
    document.getElementById('stats').insertAdjacentHTML('beforeend',
      ` · ⚠ ${cy.nodes().length} Knoten — Start gefiltert/hierarchisch`);
  } else {
    runLayout('cose');
  }
  buildMinimap();
```

- [ ] **Step 4: Run — verify PASS.**

Run: `python run.py -m pytest test_render.py -v`

- [ ] **Step 5: Commit**

```bash
git add skills/visualizing-ontologies/assets/viewer-app.js skills/visualizing-ontologies/scripts/test_render.py
git commit -m "feat(viz): layouts, search, filter panel, focus/hop-expand, large-graph guard, minimap"
```

---

## Task 18: Frontend — detail panel + tree navigator + CQ/reviewer overlays

**Files:**
- Modify: `skills/visualizing-ontologies/assets/viewer-app.js`
- Modify: `skills/visualizing-ontologies/scripts/test_render.py`

- [ ] **Step 1: Write the failing test** (append):

```python
def test_app_has_detail_and_overlays():
    html = render.render(MODEL, ASSETS)
    for token in ['function showDetail', 'function buildTree', 'cqs', 'findings',
                  'toggle-cq', 'toggle-findings']:
        assert token in html, f"missing: {token}"
```

- [ ] **Step 2: Run — verify FAIL.**

Run: `python run.py -m pytest test_render.py -k "detail_and_overlays" -v`

- [ ] **Step 3: Implement** — insert before `window.__viewer` in `viewer-app.js` (defines the `showDetail` referenced in Task 17):

```javascript
  // ---- detail panel ----
  const NODE_BY_ID = Object.fromEntries(M.nodes.map(n => [n.id, n]));
  function esc(s){return (s==null?'':String(s)).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
  function showDetail(node) {
    const n = NODE_BY_ID[node.id()]; if (!n) return;
    const labels = Object.entries(n.label||{}).map(([l,t])=>`„${esc(t)}"@${l}`).join(' · ') || '—';
    const outEdges = M.edges.filter(e => e.source === n.id);
    const ax = outEdges.map(e => {
      const t = (NODE_BY_ID[e.target]||{}).curie || e.target.split('#').pop();
      if (e.kind==='subClassOf') return `⊑ ${esc(t)}${e.inferred?' <i>(inferred)</i>':''}`;
      if (e.kind==='restriction') return `${esc(e.onProperty? e.onProperty.split('#').pop():'')} ${e.quantifier} ${esc(t)}`;
      if (e.kind==='disjointWith') return `⊘ disjointWith ${esc(t)}`;
      if (e.kind==='equivalentClass') return `≡ ${esc(t)}`;
      return `${e.kind} ${esc(t)}`;
    });
    const badge = n.defined ? '<span style="background:#3aa675;color:#fff;padding:1px 5px;border-radius:8px;font-size:9px">defined</span>'
                            : '<span style="background:#6f7890;color:#fff;padding:1px 5px;border-radius:8px;font-size:9px">primitive</span>';
    const cq = (n.cqs&&n.cqs.length) ? n.cqs.map(esc).join(', ') : '—';
    const find = (n.findings&&n.findings.length)
      ? n.findings.map(f=>`⚠ ${esc(f.code)} <small>(${esc(f.severity)})</small>`).join('<br>') : '—';
    document.getElementById('detail').innerHTML =
      `<h4 style="color:#D97757;margin:0 0 4px">${esc(n.curie)}</h4>${badge}
       <div class="row"><b>labels</b><br>${labels}</div>
       ${n.comment?`<div class="row"><b>comment</b><br>${esc(n.comment)}</div>`:''}
       <div class="row"><b>axioms</b><br>${ax.join('<br>')||'—'}</div>
       ${overlayCQ?`<div class="row"><b>CQ-coverage</b><br>${cq}</div>`:''}
       ${overlayFind?`<div class="row"><b>reviewer</b><br>${find}</div>`:''}`;
  }

  // ---- tree navigator (subClassOf) ----
  function buildTree() {
    const kids = {};
    M.edges.filter(e => e.kind === 'subClassOf').forEach(e => {
      (kids[e.target] = kids[e.target] || []).push(e.source);
    });
    const childIds = new Set(M.edges.filter(e=>e.kind==='subClassOf').map(e=>e.source));
    const roots = M.nodes.filter(n => n.kind==='class' && !childIds.has(n.id)).map(n=>n.id);
    const seen = new Set();
    function render(id, depth) {
      if (seen.has(id)) return ''; seen.add(id);
      const n = NODE_BY_ID[id]; if (!n) return '';
      const name = (n.label&&(n.label.en||Object.values(n.label)[0]))||n.curie;
      let html = `<div class="tree-node" data-id="${esc(id)}" style="padding-left:${depth*12}px">• ${esc(name)}</div>`;
      (kids[id]||[]).forEach(k => html += render(k, depth+1));
      return html;
    }
    document.getElementById('tree').innerHTML = roots.map(r => render(r, 0)).join('');
    document.querySelectorAll('#tree .tree-node').forEach(el =>
      el.addEventListener('click', () => {
        const node = cy.getElementById(el.dataset.id);
        if (node.nonempty()) { cy.animate({center:{eles:node}, zoom:1.5}); showDetail(node); }
      }));
  }

  // ---- overlay toggles ----
  let overlayCQ = true, overlayFind = true;
  function refreshOverlayMarks() {
    cy.batch(() => {
      cy.nodes().forEach(nd => {
        const n = NODE_BY_ID[nd.id()]; if (!n) return;
        const hasFind = overlayFind && n.findings && n.findings.length;
        nd.style('border-color', hasFind ? '#e05c6e' : (n.defined ? '#8effc8' : '#00000000'));
        nd.style('border-width', hasFind || n.defined ? 3 : 0);
      });
    });
  }
  document.querySelector('[data-action="toggle-cq"]').addEventListener('click', (ev)=>{
    overlayCQ=!overlayCQ; ev.target.classList.toggle('on',overlayCQ);
  });
  document.querySelector('[data-action="toggle-findings"]').addEventListener('click', (ev)=>{
    overlayFind=!overlayFind; ev.target.classList.toggle('on',overlayFind); refreshOverlayMarks();
  });

  buildTree();
  refreshOverlayMarks();
```

Move the `let overlayCQ`/`overlayFind` declarations ABOVE `showDetail` if your engine hoists strictly — declare them near the top of the IIFE to be safe (they're referenced in `showDetail`).

- [ ] **Step 4: Run — verify PASS.**

Run: `python run.py -m pytest test_render.py -v`

- [ ] **Step 5: Manual smoke** with overlays populated:

Run:
```bash
python run.py viz.py testdata/mini-tbox.ttl --slug pizza --project-root testdata-project --out /tmp/ov.html --no-reason
```
(Create `testdata-project/docs/ontocraft/{design,review}/2026-07-04-pizza-{design,review}.md` from the mini fixtures first, or accept "overlays off".) Open `/tmp/ov.html`: clicking a node fills the detail panel; the tree navigator lists the subclass hierarchy; reviewer marks show as red borders.

- [ ] **Step 6: Commit**

```bash
git add skills/visualizing-ontologies/assets/viewer-app.js skills/visualizing-ontologies/scripts/test_render.py
git commit -m "feat(viz): detail panel, subClassOf tree navigator, CQ/reviewer overlays"
```

---

## Task 19: Frontend polish — dark/light toggle, PNG/SVG export, path-explain

**Files:**
- Modify: `skills/visualizing-ontologies/assets/viewer-app.js`
- Modify: `skills/visualizing-ontologies/scripts/test_render.py`

- [ ] **Step 1: Write the failing test** (append):

```python
def test_app_has_polish_features():
    html = render.render(MODEL, ASSETS)
    for token in ['toggle-theme', 'function exportPng', 'function exportSvg', 'function explainPath']:
        assert token in html, f"missing polish: {token}"
```

- [ ] **Step 2: Run — verify FAIL.**

Run: `python run.py -m pytest test_render.py -k "polish" -v`

- [ ] **Step 3: Implement** — insert before `window.__viewer`:

```javascript
  // ---- theme toggle ----
  document.querySelector('[data-action="toggle-theme"]').addEventListener('click', () => {
    const app = document.getElementById('app');
    app.dataset.theme = app.dataset.theme === 'dark' ? 'light' : 'dark';
  });

  // ---- PNG export (Cytoscape built-in; no external lib) ----
  function exportPng() {
    const png = cy.png({full: true, scale: 2, bg: getComputedStyle(document.body).backgroundColor});
    const a = document.createElement('a');
    a.href = png; a.download = 'ontology-view.png'; a.click();
  }
  document.querySelector('[data-action="export"]').addEventListener('click', exportPng);

  // ---- SVG export (via vendored cytoscape-svg extension; registers cy.svg()) ----
  function exportSvg() {
    const svg = cy.svg({full: true, scale: 1});
    const blob = new Blob([svg], {type: 'image/svg+xml'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'ontology-view.svg'; a.click();
    URL.revokeObjectURL(a.href);
  }
  document.querySelector('[data-action="export-svg"]').addEventListener('click', exportSvg);

  // ---- path-explain: pick two nodes, highlight shortest path ----
  let pathPick = [];
  function explainPath(a, b) {
    const dijkstra = cy.elements().dijkstra({root: a, directed: false});
    const path = dijkstra.pathTo(b);
    cy.batch(() => { cy.elements().addClass('dimmed'); path.removeClass('dimmed').addClass('hl'); });
  }
  cy.on('cxttap', 'node', (ev) => {                 // right-click two nodes to explain a path
    pathPick.push(ev.target);
    if (pathPick.length === 2) { explainPath(pathPick[0], pathPick[1]); pathPick = []; }
  });
```

- [ ] **Step 4: Run — verify PASS**, then the full Python suite.

Run: `python run.py -m pytest -v`
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add skills/visualizing-ontologies/assets/viewer-app.js skills/visualizing-ontologies/scripts/test_render.py
git commit -m "feat(viz): theme toggle, PNG export, path-explain"
```

---

## Task 20: Chain integration — implementing-ontologies offers the viewer

**Files:**
- Modify: `skills/implementing-ontologies/SKILL.md`

- [ ] **Step 1: Add a post-gate offer step.** After the "Hand over" checklist item (line ~48), append a new item:

```markdown
12. **Offer the viewer (optional)** — once all three gates pass, offer to generate the
    interactive viewer with the `visualizing-ontologies` skill:
    *"Alle drei Gates sind grün. Soll ich einen interaktiven HTML-Viewer der Ontologie erzeugen? (a) ja / (b) nein"*
    On (a): invoke `visualizing-ontologies` with the produced `.ttl` and the shared `<date>-<slug>`
    (so CQ + reviewer overlays are auto-populated from the paired design.md/review.md).
    This is a pure add-on — it never gates or blocks handover.
```

- [ ] **Step 2: Verify the offer does not alter gate discipline.** Re-read the two `<HARD-GATE>` blocks — confirm the new step is numbered AFTER handover and framed as optional. No test (doc change); the check is manual reading.

- [ ] **Step 3: Commit**

```bash
git add skills/implementing-ontologies/SKILL.md
git commit -m "feat(viz): implementing-ontologies offers viewer after gates pass"
```

---

## Task 21: Plugin metadata, CLAUDE.md, .gitignore

**Files:**
- Modify: `.claude-plugin/plugin.json`
- Modify: `.claude-plugin/marketplace.json`
- Modify: `CLAUDE.md`
- Modify/Create: `.gitignore`

- [ ] **Step 1: Bump version + extend description in `plugin.json`.** Change `"version": "0.5.0"` → `"0.6.0"`, and append to the description (before the closing quote): ` visualizing-ontologies (optional 4th skill: rdflib→Cytoscape.js self-contained offline HTML viewer with CQ + reviewer overlays).`

- [ ] **Step 2: Sync `marketplace.json`.** Set the matching `version` to `0.6.0` and mirror the description addition (per CLAUDE.md "Version is in two places that must stay in sync").

- [ ] **Step 3: Verify the two versions match.**

Run: `grep -h '"version"' .claude-plugin/plugin.json .claude-plugin/marketplace.json`
Expected: both show `0.6.0`.

- [ ] **Step 4: Update `CLAUDE.md`.** Under "What this repo is" change "three chained skills" → "three chained skills plus an optional viewer skill". Add a short subsection:

```markdown
## Viewer skill (visualizing-ontologies)

Optional 4th skill. Turns a `.ttl` into one self-contained offline HTML viewer
(Cytoscape.js split-dashboard). Its Python lives under
`skills/visualizing-ontologies/scripts/` with its OWN `run.py` wrapper +
isolated `.venv` (pins rdflib/owlrl/pytest; no pyshacl). Vendored JS
(cytoscape 3.30.2, dagre 0.8.5, cytoscape-dagre 2.5.0, cytoscape-svg 0.4.0) is
committed under `assets/vendor/` — offline, no npm. Output path convention:
`docs/ontocraft/viz/<YYYY-MM-DD>-<slug>-viewer.html` (shares the design/plan/review slug).
```

- [ ] **Step 5: Add `.gitignore` entries** (append, creating the file if absent):

```
# Superflowers visual-companion mockups
.superflowers/
# Skill venvs
skills/*/scripts/.venv/
```

- [ ] **Step 6: Verify venvs and mockups are ignored.**

Run: `git status --porcelain | grep -E '\.venv|\.superflowers' || echo "clean — venv + mockups ignored"`
Expected: `clean — venv + mockups ignored`.

- [ ] **Step 7: Commit**

```bash
git add .claude-plugin/plugin.json .claude-plugin/marketplace.json CLAUDE.md .gitignore
git commit -m "chore(viz): bump to 0.6.0, document viewer skill, ignore venv + mockups"
```

---

## Task 22 (FINAL): Full acceptance — pytest + goldstandard viewers + §7 checklist

**Files:**
- None (verification only)

- [ ] **Step 1: Run the complete Python suite.**

Run: `cd skills/visualizing-ontologies/scripts && python run.py -m pytest -v`
Expected: ALL tests pass (extractor, reasoner, overlays, render, viz) — 0 failures.

- [ ] **Step 2: Generate viewers from the three goldstandards** (real ontologies, not just fixtures):

```bash
cd skills/visualizing-ontologies/scripts
GS=../../implementing-ontologies/evals/goldstandards
python run.py viz.py $GS/pizza.ttl --out /tmp/pizza-viewer.html
python run.py viz.py $GS/sosa.ttl  --out /tmp/sosa-viewer.html --no-reason
python run.py viz.py $GS/iso3166-countries.ttl --out /tmp/iso-viewer.html --no-reason
```
Expected: three `viewer written:` lines, exit 0 each. (sosa/iso use `--no-reason` to stay fast; pizza exercises the reasoner.)

- [ ] **Step 3: Verify each output is self-contained + within budget.**

Run:
```bash
for f in /tmp/pizza-viewer.html /tmp/sosa-viewer.html /tmp/iso-viewer.html; do
  bytes=$(wc -c <"$f")
  ext=$(grep -Eo 'src="https?://|href="https?://' "$f" | wc -l)
  echo "$f: ${bytes} bytes, ${ext} external refs"
done
```
Expected: each < 2,500,000 bytes and `0 external refs`.

- [ ] **Step 4: Manual acceptance checklist** — open each `/tmp/*-viewer.html` and confirm the spec §7 scenarios that are interactive (the automatable ones are covered by pytest above):

  - [ ] Restriction edges render dashed with a quantifier label (pizza: `hasTopping ∃`).
  - [ ] Inferred edges (pizza, reasoning on) render in the distinct purple dashed style; asserted ones don't.
  - [ ] Disjointness and equivalence render as distinct markers — four distinguishable edge styles total.
  - [ ] Large graph (iso3166 / sosa if >300) opens hierarchical/filtered, not force-chaos; node-count warning shown.
  - [ ] Neighborhood focus (tap-hold) narrows the graph; double-tap hop-expands.
  - [ ] Search highlights matching nodes and dims the rest.
  - [ ] Filter panel toggles datatype props / imports / orphans / disjointness.
  - [ ] Detail panel shows axioms + multilingual labels + defined/primitive badge on node click.
  - [ ] SKOS (iso3166): concepts + broader render as a hierarchy.
  - [ ] Dark/light toggle, PNG + SVG export, layout switcher, mini-map all function.
  - [ ] Restriction edge label reads e.g. `hasTopping ∃` (∃/∀ symbol, not the word "some"/"all").
  - [ ] With no paired design.md/review.md, CQ + reviewer overlays are absent and no error occurs.

- [ ] **Step 5: Verify graceful failure on broken input.**

Run: `python run.py viz.py testdata/broken.ttl --out /tmp/should-not-exist.html; echo "exit=$?"; test ! -f /tmp/should-not-exist.html && echo "no partial output ✔"`
Expected: non-zero exit, an `error:` message, `no partial output ✔`.

- [ ] **Step 6: Final commit** (any checklist doc updates, else skip).

```bash
git add -A
git commit -m "test(viz): full acceptance pass — goldstandard viewers + §7 checklist" --allow-empty
```

---

## Self-Review (author checklist — completed)

- **Spec coverage:** AC1 (Task 14 self-contained test + Task 22 step 3), AC2 (Task 14 size test + Task 22), AC3 (Tasks 5/7/10 + §7 checklist), AC4 (Task 17 large-graph/focus/filter), AC5 (Task 15 error handling). Feature set §6.6 → Tasks 16–19. Overlays → Tasks 12–13, 18. Chain integration → Task 20. Metadata → Task 21. All §7 scenarios mapped (automatable → pytest; interactive → Task 22 checklist). No gaps found.
- **Placeholder scan:** every code step contains runnable code; no "TBD/handle errors/similar to". Clean.
- **Type/name consistency:** `build_model(g, inferred)`, edge `kind` strings, node `cqs`/`findings`, `showDetail`/`focusNeighborhood`/`buildTree`/`exportPng`/`explainPath`, and the `/*{{APP_CSS}}*/`,`/*{{VENDOR_JS}}*/`,`/*{{APP_JS}}*/`,`/*{{DATA_JSON}}*/` placeholders are used identically across renderer, template, and tests. Consistent.
