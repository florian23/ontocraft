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
