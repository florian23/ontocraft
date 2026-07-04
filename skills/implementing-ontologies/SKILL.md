---
name: implementing-ontologies
description: "Phase 3 of the ontocraft workflow. Use after planning-ontologies has produced a plan.md, or when the user has an existing plan and wants the actual Turtle artifact built and validated. Executes the bite-sized modeling tasks from plan.md, runs a four-layer validation harness (parser + OWL-RL reasoner + SHACL + lint), then dispatches the ontology-reviewer agent (OOPS, Gruber, FAIR, OQuaRE, CQ coverage). Both gates must pass on the same artifact version."
---

# Implementing Ontologies — Phase 3

You execute the modeling plan, write Turtle, and pass both validation gates. This is the build phase — methodology is decided, the plan is approved, your job is correct disciplined execution.

<HARD-GATE>
**One question per turn. Multiple choice preferred. Preamble max 1–2 sentences.** Validation-loop fixes count too: if the validator surfaces 5 issues, fix them silently, don't ask the user about each.
</HARD-GATE>

<HARD-GATE>
The work is not complete until **all three** gates pass on the produced artifact:

1. `scripts/validate.py` reports zero errors (syntax + OWL-RL + SHACL); the lint layer may surface warnings — address them
2. `scripts/run_tests.py --all` reports `[GREEN]` on every class with a `[RGR]`-tagged task in `plan.md`
3. The **Ontology Reviewer agent** (see `<plugin-root>/agents/ontology-reviewer.md`) reports no critical or important issues, with full coverage of the competency questions

Each fix re-enters at validate.py because semantic edits often break syntax or constraints. Iterate until all three gates pass on the same version.
</HARD-GATE>

## Checklist

Create a TodoWrite task for each, complete in order:

1. **Read `plan.md`** — confirm task list, file map, diagram. Lives at `docs/ontocraft/plan/<YYYY-MM-DD>-<feature-slug>-plan.md`.
2. **Read `design.md`** — re-anchor on CQs and reuse decisions. Lives at `docs/ontocraft/design/<YYYY-MM-DD>-<feature-slug>-design.md`.
3. **Per task in plan.md, dispatch a fresh subagent** following the
   Superpowers `subagent-driven-development` pattern:
   - For `[RGR]` tasks: subagent walks Steps 1–5, reports DONE / DONE_WITH_CONCERNS / NEEDS_CONTEXT / BLOCKED
   - For `[PLAIN]` tasks: subagent walks the bite-sized steps
   - Model tier is chosen by the orchestrator at dispatch time based on
     `references/model-dispatch.md` (cheap / standard / capable)
   - On `BLOCKED` due to insufficient reasoning: re-dispatch one tier up
     before assuming plan or task is wrong (per
     `subagent-driven-development` SKILL.md Z. 113-114)
   - On `DONE_WITH_CONCERNS`: stop, surface concern to user one-question-per-turn:
     *"Class X has the following concern: <…>. (a) fix the test / (b) adjust plan.md / (c) skip the class"*
4. **Run Gate 1** — `validate.py` after each meaningful chunk (typically every 3–5 tasks)
5. **Fix Gate 1 issues silently** — re-run until clean
6. **Run Gate 2** — `run_tests.py --all` once Gate 1 is clean
7. **Fix Gate 2 regressions** — typically a refactor in a later class broke an earlier class's assertion. Loop back to Gate 1.
8. **Run Gate 3** — dispatch the ontology-reviewer agent (capable model)
9. **Fix critical/important reviewer findings** — back to Gate 1, loop
10. **Surface minor/nitpick reviewer findings** — to user, ask one decision at a time
11. **Hand over** the validated artifact + `review.md` (written to `docs/ontocraft/review/<YYYY-MM-DD>-<feature-slug>-review.md`, sharing the same date+slug as the design/plan)
12. **Offer the viewer (optional)** — once all three gates pass, offer to generate the
    interactive viewer with the `visualizing-ontologies` skill:
    *"All three gates are green. Shall I generate an interactive HTML viewer of the ontology with the `visualizing-ontologies` skill? (a) yes / (b) no"*
    On (a): invoke `visualizing-ontologies` with the produced `.ttl` and the shared `<date>-<slug>`
    (so CQ + reviewer overlays are auto-populated from the paired design.md/review.md).
    This is a pure add-on — it never gates or blocks handover.

## Validation Harness — Three Gates, One Loop

All Python tooling runs through the `scripts/run.py` wrapper, which manages an
isolated, self-bootstrapping `.venv` at `scripts/.venv/`.

### Gate 1 — `scripts/validate.py`

```bash
python scripts/run.py validate.py path/to/your.ttl
```

Four layers reported separately:

1. **Syntactic** — does it parse as Turtle? (rdflib)
2. **Logical** — is the OWL T-Box consistent? Are there inferred unsatisfiable
   classes? (owlrl reasoner over RDFS+OWL-RL semantics)
3. **Constraint** — do instances conform to declared SHACL shapes? (pyshacl)
4. **Lint** (advisory) — declared-but-unused prefix detection. Non-blocking
   but a `WARN` means either dead-weight imports or a forgotten reuse
   opportunity.

### Gate 2 — `scripts/run_tests.py` (NEW)

```bash
# Per-class loop during implementing
python scripts/run.py run_tests.py --class <ClassName> \
    --tbox <onto>-tbox.ttl --tests-dir tests/<onto>/

# Full sweep at end of implementing
python scripts/run.py run_tests.py --all \
    --tbox <onto>-tbox.ttl --tests-dir tests/<onto>/
```

Loads tbox + per-class fixtures, runs OWL-RL reasoner, evaluates SPARQL ASK
queries against `# expected:` markers. Output:
- `[RED]` / `[GREEN]` per class with PASS/FAIL counts
- `[WARN]` for trivial assertions (ASK passes against fixtures-only)
- `[INFO]` when class axiom needs DL constructs beyond OWL-RL

Exit codes: 0 = all GREEN, 1 = any RED, 2 = missing fixture/file, 3 = reasoner error.

### Gate 3 — Ontology Reviewer Agent

Once Gate 1 + Gate 2 are clean, dispatch the reviewer.

**Environment caveat:** if you are yourself running as a dispatched subagent, the `Agent`/`Task` dispatch tool may not be exposed in your context. When that's the case, perform the reviewer pass **inline** by reading `<plugin-root>/agents/ontology-reviewer.md` and applying the rubric yourself, with extra skepticism since self-review is biased — and document this fact in the resulting `review.md` under "Process Issues".

To dispatch (when the tool is available):

```
Use the Agent tool with subagent_type=general-purpose and the prompt from
<plugin-root>/agents/ontology-reviewer.md, passing in:
  - the validated artifact (.ttl)
  - the competency questions (from design.md)
  - domain & purpose summary (from design.md)
  - chosen output flavor
  - reuse decisions (from design.md)
```

The reviewer brings five independent lenses (full prompt in the agent file):

- **OOPS!** — checks against the 41-pitfall catalogue (Poveda-Villalón et al.)
- **Gruber's Principles** — clarity, coherence, extendibility, minimal encoding bias, minimal ontological commitment
- **FAIR for ontologies** — persistent IRIs, rich annotations, license, provenance, alignment to external vocabularies
- **OQuaRE** — SQuaRE-style 1–5 score per quality subcharacteristic
- **Competency Question coverage** — for each CQ from design.md: can the ontology answer it?

The reviewer returns a structured report with issues classified as **critical / important / minor / nitpick**.

### Loop Termination

```
loop:
  run validate.py                  → if not clean: fix, restart loop
  run run_tests.py --all           → if any RED: fix, restart loop  ← NEW
  run reviewer                     → if critical or important: fix, restart loop
  if only minor/nitpick remain:    → present to user, ask one decision at a time
  user accepts                     → done, save review.md
```

Critical and important issues block. Minor and nitpick are surfaced to the
user, **one at a time** (HARD-GATE), with the reviewer's recommendation, and
the user decides whether to fix or accept.

## Model Dispatch

Per task, the orchestrator picks a model tier (cheap / standard / capable)
based on signals in the plan.md task. Full table:
**`references/model-dispatch.md`**.

The plan does not carry tier annotations; tier selection happens at
dispatch time. See also Superpowers `subagent-driven-development`
SKILL.md Z. 87-100 for the meta-pattern.

## Key Principles

- **Reuse over reinvention** — every imported IRI is a connection to the wider graph; every coined IRI is debt
- **Open World Assumption is a feature, not a bug** — what's not stated isn't false, it's unknown. Use SHACL when you actually need closed-world checks
- **T-Box and A-Box are different artifacts** — keep them separate unless there's a clear reason not to
- **Naming is modeling** — IRIs are forever-ish. Use stable hash-or-slash patterns
- **Validation is non-negotiable** — the dual-gate loop is the contract this skill holds with the user
- **The user is the domain expert** — you bring methodology, formal rigor, and ecosystem knowledge

## Reference files

- `references/owl-turtle-reference.md` — OWL 2 + Turtle constructs cheat sheet, validation pitfalls
- `references/oops-pitfalls.md` — full OOPS catalogue used by the reviewer agent
- `references/ontology-101.md` — Noy & McGuinness methodology + box terminology
- `references/shacl-patterns.md` — common shape patterns
- `references/skos-patterns.md` — concept-scheme patterns
- `references/model-dispatch.md` — tier signal table + escalation rule for subagent dispatch

## Scripts

- `scripts/run.py` — bootstrap wrapper (manages `.venv`)
- `scripts/validate.py` — four-layer validation harness (Gate 1)
- `scripts/lov_search.py` — Linked Open Vocabularies search
- `scripts/compare_ontologies.py` — eval-only structural diff against a goldstandard

## Templates

- `assets/templates/owl-skeleton.ttl`, `shacl-skeleton.ttl`, `skos-skeleton.ttl`

## Eval suite

- `evals/evals.json` — 6 test cases (3 goldstandard-backed, 3 greenfield)
- `evals/goldstandards/` — Manchester Pizza, W3C SOSA, ISO 3166 SKOS

## Terminal state

When both gates pass and the user accepts: hand over the validated `.ttl` plus `review.md` (at `docs/ontocraft/review/<YYYY-MM-DD>-<feature-slug>-review.md`). The ontocraft workflow is complete.
