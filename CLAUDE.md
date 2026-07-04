# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

`ontocraft` — a Claude Code plugin (published as `florian23/ontocraft`) of three chained skills plus an optional viewer skill for OWL/SHACL/SKOS ontology engineering. The skills themselves are Markdown (`SKILL.md` + `references/`); the only Python lives under `skills/implementing-ontologies/scripts/`.

## Viewer skill (visualizing-ontologies)

Optional 4th skill. Turns a `.ttl` into one self-contained offline HTML viewer
with **two switchable views** in a shared "paper" editorial aesthetic: a **Codex
reader** (default — reads the ontology one class at a time: typeset entry, gloss,
axioms as readable sentences, multilingual labels, relationship figure, CQ +
reviewer overlays) and an **interactive graph** (Cytoscape.js, restyled; layouts
incl. a tunable non-overlapping force layout with a spacing slider, overview-first
depth limit, filter, focus, PNG/SVG export). Its Python lives under
`skills/visualizing-ontologies/scripts/` with its OWN `run.py` wrapper +
isolated `.venv` (pins rdflib/owlrl/pytest; no pyshacl). Vendored, offline, no npm:
JS (cytoscape 3.30.2, dagre 0.8.5, cytoscape-dagre 2.5.0, cytoscape-svg 0.4.0) and
web fonts (Fraunces / Newsreader / IBM Plex Mono, base64-embedded as `@font-face`)
under `assets/vendor/`. The renderer (`render.py`) inlines everything — CSS, JS,
fonts, and the model JSON — into one file; the frontend lives in
`assets/viewer-{template.html,app.css,app.js}`. Output path convention:
`docs/ontocraft/viz/<YYYY-MM-DD>-<slug>-viewer.html` (shares the design/plan/review slug).

## Common commands

All Python tooling runs through the **bootstrap wrapper** which manages an isolated `.venv` at `skills/implementing-ontologies/scripts/.venv/`. Never `pip install` directly into your system Python.

```bash
# Gate 1 — 4-layer validator (parser + OWL-RL + SHACL + lint)
python skills/implementing-ontologies/scripts/run.py validate.py path/to/ontology.ttl

# Gate 2 — goldstandard test runner (added in v0.4)
python skills/implementing-ontologies/scripts/run.py run_tests.py \
  --class <ClassName> --tbox <onto>-tbox.ttl --tests-dir tests/<onto>/
python skills/implementing-ontologies/scripts/run.py run_tests.py --all --tbox ... --tests-dir ...

# Pytest unit tests for run_tests.py itself (the -m form goes through the same wrapper)
python skills/implementing-ontologies/scripts/run.py -m pytest \
  skills/implementing-ontologies/scripts/test_run_tests.py -v

# Single test by name
python skills/implementing-ontologies/scripts/run.py -m pytest \
  skills/implementing-ontologies/scripts/test_run_tests.py::test_red_pre_impl -v

# Force venv re-bootstrap (after editing requirements.txt)
rm -f skills/implementing-ontologies/scripts/.venv/.requirements.stamp
```

The wrapper also delegates to `lov_search.py` (Linked Open Vocabularies query) and `compare_ontologies.py` (eval-only goldstandard comparator).

## Three-gate validation model

The `implementing-ontologies` skill is not done until **all three** gates pass on the **same artifact version**:

1. `validate.py` — zero errors across syntax + OWL-RL + SHACL layers; lint warnings addressed
2. `run_tests.py --all` — `[GREEN]` on every `[RGR]`-tagged class in `plan.md`
3. `ontology-reviewer` agent — no Critical or Important findings, full CQ coverage

Each fix re-enters at Gate 1 because semantic edits can break syntax/constraints. Gate 2 catches refactor regressions — a class that was GREEN in isolation may go RED after later classes change shared restrictions.

## Skill output path convention (v0.5)

The three skills write into Superpowers-style dated/named paths:

```
docs/ontocraft/design/<YYYY-MM-DD>-<feature-slug>-design.md
docs/ontocraft/plan/<YYYY-MM-DD>-<feature-slug>-plan.md
docs/ontocraft/review/<YYYY-MM-DD>-<feature-slug>-review.md
```

The `<feature-slug>` (kebab-case) is set at design time and **inherited** by plan + review so the triplet pairs by filename prefix. Don't introduce a different slug at planning or implementing — that breaks the pairing.

## Test fixture layout (Gate 2)

Production tbox and test fixtures are deliberately separate files; `run_tests.py` merges them at runtime so the published `.ttl` stays clean.

```
<onto>-tbox.ttl                                # production
tests/<onto>/<ClassName>-fixtures.ttl          # test individuals (separate from production A-Box)
tests/<onto>/<ClassName>-asks.sparql           # ASK queries with `# expected: true|false` markers
tests/<onto>/<ClassName>-expected.ttl          # optional: expected-inferred for diff mode (P31 detection)
```

The `# expected:` marker is the test oracle. A missing marker is a hard error (ValueError) — not a runtime edge case.

## plan.md task taxonomy

Each modeling task in `plan.md` is tagged:

- **`[RGR]`** — defined class, restriction, or classification CQ. Five steps: write fixture (RED) → verify RED → implement OWL → verify GREEN → commit. Gate 2 checks RGR completion.
- **`[PLAIN]`** — structural (header, prefixes, `rdfs:label`, `owl:imports`, primitive class). Bite-sized steps without test gates.

Default is `[PLAIN]`; promotion to `[RGR]` requires an `equivalentClass`/`Restriction` axiom or a CQ marked `Klassifikation: ✅` in `design.md`. See `skills/planning-ontologies/references/tdd-task-schema.md` for the rule.

## Subagent dispatch + model tiers

`implementing-ontologies` executes plan.md tasks via fresh subagents (Superpowers `subagent-driven-development` pattern). Tier signals are in `skills/implementing-ontologies/references/model-dispatch.md`:

- `[PLAIN]` and simple `[RGR]` → cheap (Haiku)
- `[RGR]` with defined class / multiple restrictions → standard (Sonnet)
- Reviewer-agent dispatch → most capable (Opus)
- On `BLOCKED`: re-dispatch one tier up before assuming plan is wrong

The plan does **not** carry tier annotations; the orchestrator picks at dispatch time.

## HARD-GATE discipline (non-negotiable)

Each `SKILL.md` has a `<HARD-GATE>` block enforcing **one substantive question per turn, multiple-choice preferred, preamble max 1–2 sentences**. This is the single most important behavior of the skill — adding crowding to it dilutes the user experience. When editing skills: don't pile new behaviors into the HARD-GATE; add them as separate process notes.

## Reference-file conventions (from CONTRIBUTING.md)

- Methodology-driven, not template-driven: prefer named patterns + the *why*, not numbered step-lists
- `references/oops-pitfalls.md`: `Pxx` for official OOPS, `Lxx` for local additions; if automatable, also add a check to `validate.py`'s lint layer
- New reference files: keep under ~300 lines; split if larger (progressive disclosure)
- Reviewer-agent severity (`agents/ontology-reviewer.md`): Critical = wrong/unusable, Important = a competent reviewer blocks, Minor = preference, Nitpick = bikeshed. Don't soften.
- CQ coverage trumps all other lenses — an artifact failing CQs is FIX-CRITICAL even with high OQuaRE/FAIR scores

## Pinned runtime dependencies

`scripts/requirements.txt` is intentionally minimal:

```
rdflib==7.1.4
owlrl==7.1.4
pyshacl==0.30.1
pytest==8.3.4
```

Adding deps requires strong justification. The lint layer must use already-loaded `rdflib` graphs or stdlib regex.

## Eval suite

`skills/implementing-ontologies/evals/evals.json` has 9 scenarios:
- ids 1–3: goldstandard-backed (Pizza, SOSA, ISO 3166)
- ids 4–6: greenfield
- ids 7–9: TDD-path scenarios (id 7 happy-path on Pizza; ids 8–9 adversarial — no-classification-CQs and decomposition-trigger)

Goldstandards live at `evals/goldstandards/`. Pizza has companion `pizza-tests/` with P14 (vacuous-truth) + P31 (wrong-equivalent-class) detection fixtures. The Manchester Pizza goldstandard's `VegetarianPizza` definition uses complement (DL beyond OWL-RL) — `[INFO]` line in `run_tests.py` documents this; the inference-diff result for margherita is the documented OWL-RL profile-gap, not a bug.

## Plugin metadata

Version is in **two** places that must stay in sync:
- `.claude-plugin/plugin.json`
- `.claude-plugin/marketplace.json`

Bumping is a deliberate release decision — minor for new chained-skill behavior, patch for fixes within an existing surface.

## Git push policy

**Never `git push` without explicit per-push user consent**, even mid-session and even when prior pushes were authorized. Subagent prompts must end at `git commit`; surface the SHA and ask before pushing. (See `~/.claude/projects/.../memory/feedback_git_push.md` for the durable rule.)
