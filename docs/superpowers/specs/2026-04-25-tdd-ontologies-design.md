# TDD for Ontologies — Design Spec

**Status:** approved (design phase)
**Date:** 2026-04-25
**Owner:** Florian Thiemer
**Target project:** ontocraft (this repo)

## Goal

Bring Red-Green-Refactor (RGR) discipline into the ontocraft workflow so that modeling correctness is enforced by **executable goldstandard tests** per class, in addition to the existing CQ-coverage check by the reviewer agent.

This closes a load-bearing gap surfaced in prior research: **OOPS! does not implement P14/P15/P16/P30/P31** (the Intersection-Class pitfalls), and reasoner-only validation cannot catch *unintended* classifications. The remaining state-of-the-art is **fixture-based reasoner diff** plus a reviewer pass — RGR is exactly that, made systematic.

## Non-Goals

- Replacing the reviewer agent. Design quality, naming, FAIRness, OQuaRE remain reviewer territory.
- Auto-rollback on gate failures. Fix-forward is the model.
- Distributed/parallel subagent execution. Sequential — class N+1 typically depends on N.
- Reasoner performance profiling. Slow reasoner = model problem, not tool problem.

## Design Decisions (from brainstorming)

| Axis | Decision | Rationale |
|---|---|---|
| Test-vs-CQ relationship | Tests are **finer than CQs and a parallel artifact** (B+C from brainstorming) | CQs cover domain completeness top-down; fixtures cover reasoning behavior bottom-up. Both needed, neither subsumes the other. |
| Test form | **Mix** (D), but **scoped for v1**: SPARQL-ASK is the v1 baseline (every `[RGR]` task), expected-inference diff is required for goldstandard P31 detection (Layer 3 tests on Pizza), SHACL test-shapes are **opt-in** in v1 (deferred to v2 unless a closed-world test case becomes load-bearing during implementation). | Each form has a sweet spot; forcing one paradigm produces awkward tests. v1 scoping prevents over-engineering — SPARQL-ASK alone covers ~90 % of classification assertions. |
| Granularity | **Per class / concept** (B) | Matches user's framing ("when modeling a class"); matches OWL's natural module size. Per-task is overkill, per-CQ too coarse. |
| Tool integration | **Separate `run_tests.py`** (B) | Fast RGR loop needs a small focused tool; validate.py's 4-layer harness stays unchanged. Three-gate model. |
| Implementation approach | **Approach 1 — Plan-heavy, full fixtures inline in plan.md** | Aligned with Superpowers `writing-plans` (every step has inline code) + `subagent-driven-development` (one subagent per task, plan size irrelevant for context). |

## Architecture

```mermaid
flowchart LR
    D[designing-ontologies<br/>+ flag classification CQs] --> P[planning-ontologies<br/>+ generate 5-step Task-Blocks per class]
    P --> I[implementing-ontologies<br/>+ subagent-driven Execution<br/>+ run_tests.py loop]
    I --> G1[Gate 1: validate.py<br/>parse/OWL-RL/SHACL/lint]
    I --> G2[Gate 2: run_tests.py --all<br/>NEW — goldstandard fixtures]
    I --> G3[Gate 3: ontology-reviewer<br/>OOPS/Gruber/FAIR/OQuaRE/CQ]
```

### Three modifications to existing skills

- **`designing-ontologies`** (small): CQ table gains a `Klassifikation?` column. Marked CQs become test-bundle candidates downstream. Unmarked CQs remain reviewer-agent territory.
- **`planning-ontologies`** (large): plan.md adopts Superpowers `writing-plans` format. Per class → one **5-Step Task block** (`[RGR]`); structural tasks (header, imports, labels) get a `[PLAIN]` marker without test steps.

  **`[RGR]` vs `[PLAIN]` rule:**
  - `[RGR]` for any class that (a) has an `owl:equivalentClass` / `owl:intersectionOf` / `owl:Restriction` axiom whose effect is testable through reasoning, OR (b) is referenced by a `Klassifikation: ✅`-marked CQ from design.md.
  - `[PLAIN]` for primitive classes used only as genus (e.g., `:Topping` with hand-curated subclasses), pure annotation/label work, header, prefixes, `owl:imports`.
  - Default is `[PLAIN]`; promotion to `[RGR]` requires either condition above. This avoids the failure mode "every class gets a fake test that proves nothing".
- **`implementing-ontologies`** (large): switches from sequential inline execution to **`subagent-driven-development`** dispatch — one fresh subagent per class. Two-gate model becomes three-gate.

### One new tool

`scripts/run_tests.py` — separate CLI that loads `<onto>-tbox.ttl` ∪ `tests/<onto>/<class>-fixtures.ttl`, runs the reasoner, evaluates SPARQL-ASK assertions against expected values declared as `# expected:` comments, and reports RED/GREEN per class.

CLI:
```bash
python scripts/run.py run_tests.py --class VegetarianPizza   # fast inner loop
python scripts/run.py run_tests.py --all                     # Gate 2
```

Exit codes: `0`=GREEN, `1`=RED (assertion failure), `2`=missing fixture/file, `3`=reasoner timeout/error.

### One new artifact directory

`tests/<ontology-name>/` parallel to the `.ttl` files. Per class:
- `<class>-fixtures.ttl` — test individuals, separated from production A-Box
- `<class>-asks.sparql` — assertions with `# expected: true|false` markers
- `<class>-shapes.ttl` (optional, for SHACL-test cases)
- `<class>-expected.ttl` (optional, for inference-diff cases)

**Fixtures NEVER merge into the production tbox.** `run_tests.py` loads them at runtime; the published artifact stays clean.

## Components

### `run_tests.py` interface

Output (RED example):
```
[RED] VegetarianPizza  3 fixtures, 0 PASS, 3 FAIL
  ✗ ASK :margherita_test a :VegetarianPizza      expected=true   actual=false
  ✗ ASK :nackte_test a :VegetarianPizza          expected=false  actual=false  (pre-impl)
  ✗ ASK :salami_test a :VegetarianPizza          expected=false  actual=false  (pre-impl)
Exit: 1
```

Output (GREEN example):
```
[GREEN] VegetarianPizza  3/3 PASS
Exit: 0
```

### Test fixture format

`tests/pizza/VegetarianPizza-fixtures.ttl`:
```turtle
:margherita_test a :Pizza ;
    :hasTopping :tomato_test, :mozzarella_test .
:nackte_test a :Pizza .
:salami_test a :Pizza ;
    :hasTopping :salami_test_top .
:tomato_test a :VegetarianTopping .
:mozzarella_test a :VegetarianTopping .
:salami_test_top a :MeatTopping .
```

`tests/pizza/VegetarianPizza-asks.sparql`:
```sparql
ASK { :margherita_test a :VegetarianPizza }   # expected: true
ASK { :nackte_test a :VegetarianPizza }       # expected: false
ASK { :salami_test a :VegetarianPizza }       # expected: false
```

The `# expected:` comment is the test oracle; remains SPARQL-valid.

### plan.md task block schema

Per class, exactly five steps in Superpowers `writing-plans` style:

````markdown
### Task 7: VegetarianPizza class  [RGR]

**Files:**
- Create: `tests/pizza/VegetarianPizza-fixtures.ttl`
- Create: `tests/pizza/VegetarianPizza-asks.sparql`
- Modify: `pizza-tbox.ttl` (append)

- [ ] **Step 1: Write failing test fixtures** (full Turtle + SPARQL inline)
- [ ] **Step 2: Run tests, verify RED** — `python scripts/run.py run_tests.py --class VegetarianPizza`, expect 3/3 FAIL
- [ ] **Step 3: Implement OWL** (full Turtle inline)
- [ ] **Step 4: Run tests, verify GREEN** — same command, expect 3/3 PASS
- [ ] **Step 5: Commit** — exact `git commit` command with message
````

Structural tasks (header, prefixes, imports, label-only changes) use a `[PLAIN]` marker and the standard bite-sized format without test steps.

### Subagent dispatch shape

Implementing-ontologies dispatches per class:
> "Implement class `<X>` from plan.md task `<N>`. Steps 1–5. Test must be RED before Step 3, GREEN after Step 4. If GREEN already in Step 2: report `DONE_WITH_CONCERNS` (likely test-bug)."

### Model selection per task

Follows `superpowers:subagent-driven-development` (SKILL.md Z. 87-100): the least capable model that can handle the role. The **orchestrator (implementing-ontologies skill) decides at dispatch time** — not pre-baked into plan.md — using these ontology-specific signals:

| Task signal | Recommended tier | Rationale |
|---|---|---|
| `[PLAIN]` task — header, prefixes, `rdfs:label`, `owl:imports`, single-line annotation | **cheap** (e.g. Haiku) | Pure mechanical, complete spec, single file, no judgment |
| `[RGR]` with primitive class + simple `rdfs:subClassOf` + 0–1 restriction | **cheap** (e.g. Haiku) | Mechanical when spec is concrete; RGR-discipline is checklist-following, not reasoning |
| `[RGR]` with **defined class** (`owl:equivalentClass` + `intersectionOf` + multiple restrictions, or universal+existential mix) | **standard** (e.g. Sonnet) | Requires reasoning about Genus-Differentia, P14-vacuous-truth check, possibly OWL-RL profile-gap awareness |
| Cross-class refactor (multiple `[RGR]` tasks share a pattern that should be lifted) | **standard** (e.g. Sonnet) | Multi-file integration concern |
| Reviewer-agent dispatch (Gate 3) — OOPS, Gruber, FAIR, OQuaRE, CQ-coverage | **most capable** (e.g. Opus) | Qualitative ontology judgment; architecture/review tier per Superpowers |
| Orchestrator itself (implementing-ontologies driving the loop) | **standard or capable**, inherits from session | Coordination + judgment about gate failures + user-facing one-question discipline |

Escalation rule (from `subagent-driven-development` Z. 113-114): if a subagent returns `BLOCKED` because it lacks reasoning power, re-dispatch the same task **one tier up** before assuming the task or plan is wrong.

## Data Flow

Two nested loops: inner RGR-loop per class, outer three-gate loop after all classes.

```mermaid
flowchart TD
    Brief[User Brief] --> D[designing-ontologies<br/>writes design.md<br/>+ classification marker per CQ]
    D --> P[planning-ontologies<br/>writes plan.md<br/>5-Step Task blocks per class]
    P --> Loop[implementing-ontologies<br/>loop over classes]
    Loop --> Sub[Dispatch fresh subagent for class C]
    Sub --> S1[Step 1: write fixtures + asks]
    S1 --> S2[Step 2: run_tests.py --class C]
    S2 --> Red{RED?}
    Red -->|no, test-bug| FixT[Fix test, back to S1]
    FixT --> S1
    Red -->|yes| S3[Step 3: append OWL to tbox]
    S3 --> S4[Step 4: run_tests.py --class C]
    S4 --> Green{GREEN?}
    Green -->|no| FixI[Fix impl, back to S4]
    FixI --> S4
    Green -->|yes| S5[Step 5: git commit]
    S5 --> More{more classes?}
    More -->|yes| Sub
    More -->|no| G1[Gate 1: validate.py]
    G1 -->|fail| FixV[Fix, retry]
    FixV --> G1
    G1 -->|pass| G2[Gate 2: run_tests.py --all]
    G2 -->|regression| FixR[Fix, back to G1]
    FixR --> G1
    G2 -->|pass| G3[Gate 3: reviewer agent]
    G3 -->|critical/important| FixRev[Fix, back to G1]
    FixRev --> G1
    G3 -->|only minor/nitpick| User[User decides]
    User --> Done([Hand-off: validated .ttl + review.md])
```

### Reader/writer matrix

| Phase | reads | writes |
|---|---|---|
| designing | user brief + LOV | `docs/ontologies/<name>/design.md` |
| planning | design.md | `docs/ontologies/<name>/plan.md` |
| implementing (per class) | plan.md (own task block only) | `<name>-tbox.ttl` (append), `tests/<name>/<C>-*.{ttl,sparql}` |
| run_tests.py | `<name>-tbox.ttl` ∪ `tests/<name>/<C>-fixtures.ttl` | stdout + exit code |
| validate.py | `<name>-tbox.ttl` (+ shapes.ttl + abox.ttl optional) | stdout |
| reviewer-agent | `<name>-tbox.ttl` + design.md | `review.md` |

### Test-bug detection (the subtle but load-bearing rule)

Step 2 expects RED. If GREEN before implementation: subagent reports `DONE_WITH_CONCERNS` (test trivial, or test-individual already classifies through prior Reasoning, or class accidentally pre-existing). This is the rule that prevents green-tests-that-prove-nothing — the central failure mode in ontology-TDD.

## Edge Cases & Error Handling

| Edge case | Mitigation |
|---|---|
| Trivial tests (always-true ASK) | Step-2-RED requirement; subagent halts with `DONE_WITH_CONCERNS` if GREEN-too-early |
| OWL-RL profile gap (`equivalentClass + intersectionOf + universal restriction` not classified by owlrl) | `run_tests.py` detects DL-only constructs in axiom and suggests `--reasoner=robot` (HermiT/ELK) if Java available; otherwise documents limitation |
| Tasks without test (header, prefixes, labels, imports) | plan.md marks task type: `[RGR]` for 5-step class tasks, `[PLAIN]` for structural tasks |
| Refactor regressions (Step 4 GREEN locally, but Class 3 broken silently) | Gate 2 (`run_tests.py --all`) after all class commits catches regressions; loop back to Gate 1 |
| Subagent `DONE_WITH_CONCERNS` | Orchestrator stops, surfaces to user one-question-per-turn: (a) fix test, (b) adjust plan.md, (c) skip class |
| Mid-flow design.md / plan.md drift | Re-entry point: user can say "back to design"/"back to plan" anytime; existing commits stay (fix-forward); regenerated plan adds new tasks |
| Decomposition borderline (~15-20 classes, complex) | Soft-trigger: skill suggests modularization at ≥15 classes; user decides. Sub-ontologies chained via `owl:imports` declared in `designing-ontologies` |

**Explicitly out of scope (YAGNI):**
- Reasoner performance profiling
- Auto-rollback on gate failure
- Parallel multi-class subagent execution

## Testing the feature itself

Three layers, aligned with existing `evals/evals.json` + `evals/goldstandards/`:

### Layer 1 — Unit tests for `run_tests.py`

Synthetic mini-ontology in `evals/fixtures/tdd-unit/`:

| Test | Setup | Expected |
|---|---|---|
| `test_red_pre_impl` | fixture present, class missing | exit 1, RED output |
| `test_green_post_impl` | fixture + correct class | exit 0, GREEN output |
| `test_trivial_detection` | ASK matches directly without inference | WARN output, "trivial assertion" |
| `test_owlrl_gap_detection` | class with `equivalentClass + universal restriction` | INFO output, "DL-construct, ELK fallback recommended" |
| `test_missing_fixture_file` | class in plan, fixture file absent | exit 2, clear error |
| `test_reasoner_timeout` | pathological ontology + 10s timeout | exit 3, clean abort |
| `test_all_regression` | 3 classes, middle one broken by later edit | exit 1, lists affected tests |

### Layer 2 — Skill-behavior tests via `testing-skills-with-subagents`

Per modified skill, one adversarial test:

- **`designing-ontologies`**: brief = "model pizzas" → expect ≥1 CQ marked `Klassifikation: ✅`. Adversarial: brief = "list all pizzas" (descriptive only) → expect no classification markers, no RGR path triggered.
- **`planning-ontologies`**: design.md with 3 classification-CQs → expect plan.md with ≥3 `[RGR]` task blocks (5 steps each) + ≥1 `[PLAIN]` (header). Adversarial: 25-class brief → expect decomposition suggestion.
- **`implementing-ontologies`**: plan.md with 1 RGR task → expect subagent dispatched, demands RED in Step 2, halts if GREEN-too-early. Adversarial: user injects design change in Step 3 → expect re-entry path, no silent continuation.

### Layer 3 — E2E goldstandard with pitfall coverage

Extend existing `evals/goldstandards/pizza.ttl` (Manchester Pizza) with:

- **`pizza-tests/VegetarianPizza-fixtures.ttl`** + **`-asks.sparql`** with explicit **P14 trigger**: bare pizza (no toppings) must classify as `NOT VegetarianPizza`. If model has the P14 vacuous-truth bug, test goes RED → eval score drops.
- **`-expected-inferred.ttl`** for **P31 detection**: expected reasoning output for 5 test pizzas; diff against actual reasoner output. Wrong `equivalentClass` → diff non-empty → fail.

These two test files close exactly the gaps OOPS and ROBOT do not cover — the load-bearing justification for the feature.

### Coverage expectation

Current ontocraft eval score: **88.7/100** vs goldstandards (per project memory). Expected after implementation: **≥90/100**, because P14/P31 detection is added where there was previously a gap. Measured in the eval run after implementation.

## Implementation phases (high level)

This spec hands off to the writing-plans skill, which will produce a detailed implementation plan. High-level phases:

1. `run_tests.py` skeleton — built TDD-style with pytest, where the Layer-1 unit-test cases below are the driving tests (this is *Python* TDD, not ontology TDD; the tool's own tests are pytest, not SPARQL fixtures)
2. `designing-ontologies` modification: classification-CQ marker + reference doc update
3. `planning-ontologies` modification: 5-step task block schema + `[RGR]/[PLAIN]` markers
4. `implementing-ontologies` modification: subagent-driven dispatch + three-gate loop + model-tier signal table (cheap/standard/capable per task type) + escalation-on-`BLOCKED`
5. Layer 2 skill-behavior tests via `testing-skills-with-subagents`
6. Layer 3 goldstandard extension on Pizza
7. Eval suite update + coverage measurement

## Open assumptions surfaced for user

- **`docs/ontologies/<name>/`** is reused as the per-ontology output path (existing convention). No change.
- **`tests/<ontology-name>/`** is a new top-level convention parallel to the produced artifacts. Confirmed acceptable during brainstorming.
- **Eval-score threshold ≥90** as success criterion is a target, not a hard gate. If implementation surfaces honest reasons it stays at 88-89, that is acceptable provided P14/P31 detection works.
- **OWL-RL stays the default reasoner** in `validate.py` and `run_tests.py`; ELK/HermiT via ROBOT is opt-in fallback, not auto-promoted, to keep the default install Java-free.
- **Model tiers stay abstract** (cheap/standard/capable) in the spec, matching Superpowers `subagent-driven-development` style. Concrete model IDs (Haiku 4.5 / Sonnet 4.6 / Opus 4.7 etc.) are picked per session by the user / harness, not hard-coded into the skill.
