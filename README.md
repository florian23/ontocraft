<div align="center">

<img src="assets/ontocraft-logo.svg" alt="ontocraft — ontologies validated twice" width="500" />

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Latest tag](https://img.shields.io/github/v/tag/florian23/ontocraft?label=version&color=brightgreen)](https://github.com/florian23/ontocraft/tags)
[![GitHub Issues](https://img.shields.io/github/issues/florian23/ontocraft)](https://github.com/florian23/ontocraft/issues)
[![Claude Code Plugin](https://img.shields.io/badge/Claude_Code-Plugin-D97757?logo=anthropic)](https://docs.claude.com/en/docs/claude-code/plugins)

</div>

A Claude Code plugin for **professional ontology design**. Brings methodology, validation discipline, and independent review to OWL, RDF/Turtle, SHACL, and SKOS modeling sessions.

Works as a collaborator: discusses scope and competency questions, looks for existing vocabularies to reuse, models classes and properties, and refuses to declare an artifact "done" until both a four-layer validator (parser + OWL-RL reasoner + SHACL + lint) and an independent reviewer agent (OOPS pitfall catalog, Gruber principles, FAIR, OQuaRE, CQ coverage) sign off on the same artifact version.

## Installation

In Claude Code:

```
/plugin marketplace add florian23/ontocraft
/plugin install ontocraft@ontocraft
```

After install, the skill auto-triggers on ontology / knowledge-graph / taxonomy / controlled-vocabulary tasks — even when the user doesn't say "ontology" explicitly.

## What it gives you

- **Methodology** — Ontology Development 101 (Noy & McGuinness 2001), competency questions as scope + acceptance test, vocabulary-reuse before coining, Content Ontology Design Patterns
- **A two-gate validation harness** that loops until clean:
  - **Gate 1** — `validate.py` runs four layers: Turtle syntax (`rdflib`), OWL-RL consistency (`owlrl`), SHACL conformance (`pyshacl`), and an advisory lint layer (declared-but-unused prefixes)
  - **Gate 2** — an independent reviewer agent applies five lenses: OOPS! pitfall catalog (41 modeling antipatterns), Gruber's five design principles, FAIR for ontologies (15 subprinciples), OQuaRE (ISO 25000-style 1–5 score per quality subcharacteristic), and competency-question coverage
- **Reference material** the reviewer cites and the designer reads on demand: full OOPS catalog, Ontology 101 walkthrough, competency-question patterns, reusable-vocabularies lookup table, OWL/Turtle cheat sheet, SHACL patterns, SKOS patterns
- **Self-bootstrapping Python tooling** — `scripts/run.py` creates an isolated `.venv` on first invocation and installs pinned dependencies. No system pollution.
- **Eval framework** with a comparator agent that scores outputs against known goldstandard ontologies (Manchester Pizza, W3C SOSA, ISO 3166 SKOS) plus three greenfield briefs

## Usage example

Just describe the domain in natural language:

> "Wir betreiben eine Pizzeria und brauchen ein formales Modell unserer Speisekarte, das automatisch erkennen kann, ob eine Pizza vegetarisch ist..."

The skill will:
1. Derive competency questions from your brief
2. Search for reusable vocabularies (`scripts/lov_search.py` queries Linked Open Vocabularies)
3. Model classes, properties, and restrictions in Turtle
4. Run Gate 1 → fix anything that fails → re-run
5. Dispatch the reviewer agent (Gate 2) → fix critical/important findings → loop back to Gate 1
6. Hand you a validated, reviewer-approved `.ttl` plus working notes documenting the design decisions and remaining open questions

## Quality evidence

In a 12-run benchmark across 6 domains (3 with established goldstandards, 3 greenfield):

| Configuration | Auto pass-rate | Comparator coverage vs. goldstandards (mean) |
|---|---|---|
| with skill | **96.7%** | **88.7 / 100** |
| without skill | 80.0% | 66.0 / 100 |

The skill's main lifts come from validation discipline (one baseline run produced an artifact that didn't even parse), enforced vocabulary reuse (skos:broader instead of dct:subject), and production-ready hygiene (license, multilingual labels, declared-but-actually-used imports).

## Requirements

- **Claude Code** with plugin support
- **Python 3.10+** anywhere on PATH — `scripts/run.py` does the rest (creates an isolated venv, pins `rdflib`, `owlrl`, `pyshacl`)
- Optional but recommended for full DL reasoning: `robot reason` (Java-based; the skill notes when DL goes beyond what `owlrl` can verify)

## Repository layout

```
ontocraft/
├── .claude-plugin/
│   ├── plugin.json
│   └── marketplace.json
└── skills/
    └── ontology-designer/
        ├── SKILL.md
        ├── agents/         # ontology-reviewer, ontology-comparator
        ├── references/     # 7 reference docs (OOPS, ontology-101, ...)
        ├── scripts/        # run.py, validate.py, compare_ontologies.py, lov_search.py
        ├── assets/templates/   # OWL, SHACL, SKOS skeletons
        └── evals/          # eval suite with goldstandards
```

## Contributing

See [`CONTRIBUTING.md`](./CONTRIBUTING.md). Pull requests welcome, especially:
- New entries in `references/reusable-vocabularies.md` for domains the lookup table doesn't yet cover
- Additional pitfall checks in `scripts/validate.py`'s lint layer
- Improvements to the reviewer agent's calibration

## License

MIT — see [`LICENSE`](./LICENSE).

## Acknowledgments

This skill leans heavily on:
- Noy & McGuinness, *Ontology Development 101: A Guide to Creating Your First Ontology* (Stanford KSL, 2001)
- Poveda-Villalón, Suárez-Figueroa & Gómez-Pérez, *OOPS! (OntOlogy Pitfall Scanner!)* — IJSWIS 2014, with the 41-pitfall catalog at <https://oops.linkeddata.es>
- Gruber, *Toward Principles for the Design of Ontologies Used for Knowledge Sharing* (1995)
- The W3C SOSA/SSN, OWL-Time, SKOS, and SHACL specifications
- The semantic-anchor design pattern (<https://github.com/LLM-Coding/Semantic-Anchors>)
