# Contributing to ontocraft

Thanks for considering a contribution. This document covers what we value in changes, how to test them, and the small handful of conventions that keep the skill cohesive.

## Philosophy

The skill is **methodology-driven**, not template-driven. Its value is that it makes Claude behave like a senior ontology engineer: opinionated about reuse, disciplined about validation, skeptical of its own work. Contributions should reinforce that — additions that help Claude make *better judgment calls* are valued more than additions that hand it more rigid steps to follow.

Concretely, prefer:

- **Loose chapter headings + bullets** with the *why* explained, over numbered step-lists
- **Semantic anchors** (named methodologies, standards, established patterns) over bespoke explanations
- **One non-negotiable behavior at a time** — the `<HARD-GATE>` in `SKILL.md` is precious; don't crowd it

## Testing your changes

Anything that touches `SKILL.md`, `agents/*.md`, or `references/*.md` should be sanity-checked by *running the skill on at least one eval case* and seeing that the output still passes both gates.

```bash
# 1. Run the validator on the templates (should all pass cleanly)
python skills/ontology-designer/scripts/run.py validate.py skills/ontology-designer/assets/templates/owl-skeleton.ttl
python skills/ontology-designer/scripts/run.py validate.py skills/ontology-designer/assets/templates/shacl-skeleton.ttl
python skills/ontology-designer/scripts/run.py validate.py skills/ontology-designer/assets/templates/skos-skeleton.ttl

# 2. Validate the goldstandards (sanity check the validator itself)
python skills/ontology-designer/scripts/run.py validate.py skills/ontology-designer/evals/goldstandards/pizza.ttl
python skills/ontology-designer/scripts/run.py validate.py skills/ontology-designer/evals/goldstandards/sosa.ttl
python skills/ontology-designer/scripts/run.py validate.py skills/ontology-designer/evals/goldstandards/iso3166-countries.ttl
```

For larger changes, run the full eval suite (6 evals × 2 configurations) and compare the comparator coverage scores against the iter-2 baseline (88.7/100 mean for `with_skill`). The eval framework expects subagent dispatch — see the in-skill SKILL.md for how it's wired.

## Adding entries to the reference files

### `references/oops-pitfalls.md`

If OOPS! adds new pitfalls (or you find a frequently-missed antipattern that fits the same shape), add a row to the table with:

- ID (use `Pxx` if it's an official OOPS pitfall, or `Lxx` for local additions)
- Severity (Critical / Important / Minor) following OOPS conventions
- One-sentence "what it is"
- One-sentence "how to spot it"

If the pitfall is automatable, also add a check to the lint layer in `scripts/validate.py` and update the pitfall row to note that the lint catches it.

### `references/reusable-vocabularies.md`

This is a curated lookup table, not a kitchen-sink list. Add a vocabulary only if it meets all of these:

- Stable, dereferenceable namespace
- Active or stable maintenance (not abandoned)
- Distinct enough from existing entries that it's not just a duplicate
- A clear "use for" statement that helps Claude decide *when* to reach for it

Group it under the right section (Foundational / Time, Space, Sensors / Domains).

### `references/competency-questions.md`, `references/owl-turtle-reference.md`, `references/shacl-patterns.md`, `references/skos-patterns.md`

If you add a new pattern, include:

- The pattern name (the **anchor**)
- A short prose explanation of when to reach for it
- A minimal Turtle example
- A note about common mistakes / what *not* to do (anti-pattern)

## Extending the lint layer (`scripts/validate.py`)

The lint layer is for **advisory checks** — things that don't make the artifact wrong but signal sloppy modeling. New lints should:

- Be **non-blocking** (return `LayerResult(passed=True, details={"severity": "warning"})`)
- Have a **clear remediation message** explaining both *what* the warning means and *how* to fix it
- Be **regex-based** or use already-loaded `rdflib` graphs — don't add new heavy dependencies for a single lint

Add the new check as a function called from `lint_artifact()`. Put a representative example in `assets/templates/` (positive case) and a counter-example in this PR's description (negative case demonstrating the lint fires).

## Reviewer agent (`agents/ontology-reviewer.md`)

The reviewer applies five lenses (OOPS, Gruber, FAIR, OQuaRE, CQ-Coverage) and produces a structured report. When tweaking it:

- **Severity discipline**: Critical = artifact is wrong/unusable. Important = competent reviewer would block. Minor = preference. Nitpick = bikeshed. Don't soften this.
- **CQ coverage trumps everything**: an artifact that scores high on the other lenses but can't answer its own competency questions is still FIX-CRITICAL. The agent's calibration notes already say this — don't dilute it.
- **Self-review bias is real**: the calibration explicitly warns the agent to be more skeptical when reviewing its own work. Keep that.

## Comparator agent (`agents/ontology-comparator.md`)

This is **eval-only**. It compares a candidate against a known goldstandard ontology. Don't extend it to non-eval workflows (we don't have goldstandards in production). If you want to add a new goldstandard for the eval suite, see "Adding a new eval" below.

## Adding a new eval

1. Pick a real public ontology with a clear underlying brief (or write a brief that legitimately leads to it)
2. Save the goldstandard as `skills/ontology-designer/evals/goldstandards/<name>.ttl` (Turtle, validated)
3. Add an entry to `skills/ontology-designer/evals/evals.json` with:
   - `id`, `name`, `category` (`goldstandard` or `greenfield`)
   - The full prose `prompt` (in the language the user would actually write)
   - `expected_output` (1–2 sentences for human readers)
   - `goldstandard` path (only for `goldstandard` category)
   - `assertions` — automated where possible (regex-checkable), manual for the qualitative ones
4. Document any unique characteristics in the assertion's `evidence` notes

## Pull request expectations

- All `.ttl` files added or modified must pass `validate.py` cleanly (Gate 1)
- New `.md` reference files should not exceed ~300 lines (use sub-files if needed)
- Don't introduce new runtime dependencies in `scripts/requirements.txt` without strong justification — `rdflib`, `owlrl`, `pyshacl` are it
- Update `references/oops-pitfalls.md` if you discover a new common modeling failure
- One concern per PR — don't bundle "improve OOPS table" with "rewrite SKOS patterns"

## Reporting issues

Open a GitHub issue with:

- The user-facing brief (or scenario) that triggered the problem
- The artifact the skill produced
- Both gate outputs (`validate.py` text + reviewer report) if available
- What you expected vs. what happened

Bug reports for the skill itself are most useful when they can be reproduced from a brief — that lets us add the case to the eval suite as a regression test.
