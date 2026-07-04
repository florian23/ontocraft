---
name: visualizing-ontologies
description: "Optional companion to the ontocraft workflow. Use when the user wants to SEE / understand / explore an existing ontology (.ttl) visually — a picture, a graph, 'how does my ontology look'. Generates ONE self-contained, offline HTML viewer with two switchable views: a 'Codex' reader (default) that reads the ontology one class at a time — editorial typography, plain-language gloss, axioms rendered as readable sentences (⊑ ≡ ⊘ ∃ ∀), multilingual labels, a small relationship figure — and an interactive graph (layouts incl. a tunable non-overlapping force layout, filter, overview-first depth limit, neighborhood focus, PNG/SVG export). Fonts are embedded; no server, no npm. Works standalone on any OWL/SKOS/SHACL Turtle file, and is offered by implementing-ontologies after its three gates pass. Activates on 'visualize ontology', 'show me the ontology', 'ontology graph/diagram/picture'."
---

# Visualizing Ontologies — Optional Viewer

You turn a validated `.ttl` into a single offline HTML viewer that helps the user understand the ontology's shape. The viewer leads with **reading**, not graph-staring: the "Codex" reader is the default; the interactive graph is the second view.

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

See `references/graph-model-schema.md` for the RDF→visual contract. The single HTML file offers two switchable views (top-bar toggle **Lesen | Graph**), both in one warm "paper" editorial aesthetic with embedded Fraunces / Newsreader / IBM Plex Mono fonts and a light/dark toggle:

**Codex reader (default).** Reads the ontology one class at a time. A collapsible `subClassOf` index on the left; the selected class as a typeset "entry": display-serif title, identifier line, a plain-language gloss (the class `rdfs:comment`, or a generated fallback), its **axioms rendered as readable sentences** — `⊑ ist eine …`, `⊑ <property> ∃/∀ …`, `≡ …`, `⊘ disjunkt mit …`, with inferred axioms tagged — multilingual labels, related-class chips, and (when a paired `design.md`/`review.md` was found) CQ-coverage and reviewer-finding lines. A small relationship figure and vital-stats sit on the right. Axiom links and chips navigate between entries.

**Graph (second view).** The interactive relationship graph, restyled to the same palette: layout switcher (hierarchy / **tunable non-overlapping force** with a spacing slider / concentric), overview-first depth limit with an escape hatch, filter panel (datatype props / imports / orphans / disjointness), neighborhood focus + hop-expand, VOWL style mode, asserted-vs-inferred distinction, disjointness/equivalence rendering, CQ + reviewer overlays, mini-map, PNG/SVG export.
