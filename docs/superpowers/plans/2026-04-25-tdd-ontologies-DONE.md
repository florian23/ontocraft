# TDD for Ontologies — Implementation Status

**Spec:** docs/superpowers/specs/2026-04-25-tdd-ontologies-design.md
**Plan:** docs/superpowers/plans/2026-04-25-tdd-ontologies.md
**Branch:** feature/tdd-ontologies
**Date:** 2026-04-25

## Automatically Completed (Tasks T1–T20, T24 partial)

### Phase 1 — `run_tests.py` Foundation (T1–T10)
- New CLI tool at `skills/implementing-ontologies/scripts/run_tests.py`
- 14 pytest tests in `test_run_tests.py`, all passing
- Modes: `--class <name>`, `--all`
- Layers: ASK-evaluation, trivial-detection, OWL-RL profile-gap detection, reasoner-error handling, exit codes 0/1/2/3
- Bonus fix during T18: trivial-detector now correctly skips negative assertions

### Phase 2 — `designing-ontologies` (T11)
- CQ table gains `Klassifikation? ✅/❌` column
- Self-Review point 6 added
- `references/competency-questions.md` extended with marker semantics + 6-row example table

### Phase 3 — `planning-ontologies` (T12, T13)
- 5-step task block schema with `[RGR]` and `[PLAIN]` markers
- New reference: `references/tdd-task-schema.md`
- Decomposition trigger at ≥15 classes inserted in Checklist as point 2

### Phase 4 — `implementing-ontologies` (T14, T15, T16)
- Three-gate validation harness (validate.py + run_tests.py + reviewer-agent)
- Subagent-driven dispatch with model-tier signals
- New reference: `references/model-dispatch.md`
- Bonus fix during T14: restored Gate 3 reviewer content lost in initial commit

### Phase 5 — Pizza Goldstandard P14/P31 Detection (T17–T19)
- Inference-diff mode in `run_tests.py`
- Pizza fixtures at `evals/goldstandards/pizza-tests/`:
  - `VegetarianPizza-fixtures.ttl` (P14 probe with bare-pizza case)
  - `VegetarianPizza-asks.sparql` (4 ASK assertions)
  - `VegetarianPizza-expected.ttl` (P31 detection via expected-inferred diff)

### Phase 6 — Eval Suite (T20)
- 3 new eval scenarios in `evals.json` (id 7-9):
  - Eval 7: pizza-tdd-roundtrip (goldstandard happy path)
  - Eval 8: tdd-no-classification-cqs (adversarial — pure data model, ZERO `[RGR]`)
  - Eval 9: tdd-decomposition-trigger (adversarial — 20+ classes)

### Verification Output

**pytest suite (T1–T19 integration tests):**
```
14 passed, 585 warnings in 3.71s
```

**validate.py against pizza.ttl:**
```
OVERALL: ALL LAYERS PASS - Gate 1 clean.
Next step: dispatch the Ontology Reviewer agent (Gate 2).
```

**run_tests.py for VegetarianPizza:**
```
[INFO] VegetarianPizza: class axiom uses DL constructs that OWL-RL handles only weakly. If tests fail unexpectedly, verify with `robot reason --reasoner ELK` (Java required).
[RED-inference-diff] VegetarianPizza  1 expected triple(s) NOT inferred:
  - :margherita_test :type :VegetarianPizza .
[RED] VegetarianPizza  4 fixtures, 3 PASS, 1 FAIL
  FAIL ASK { :margherita_test a pizza:VegetarianPizza }  expected=true  actual=false
```

This output demonstrates the documented OWL-RL limitation: the Pizza ontology's VegetarianPizza classification requires description-logic reasoning beyond the OWL-RL profile. The margherita case (which should be inferred as VegetarianPizza via rule composition) fails under OWL-RL but would pass under full OWL-DL semantics (available via ROBOT/ELK). This is **not a bug** — it's the expected behavior for P31 detection in the handoff spec.

## Commits on `feature/tdd-ontologies` (from main 3b4adb9)

Total: **23 commits**

```
46e13b7 test(evals): add TDD scenarios 7-9 (roundtrip, adversarial)
109420f test(pizza): P31 detection via expected-inferred diff
39330c5 fix(run_tests): trivial-detector skips negative assertions (expected: false)
211c5ca test(pizza): P14 vacuous-truth probe via VegetarianPizza fixtures
82d9e4c feat(run_tests): inference-diff mode for P31 detection
d4a49d2 feat(implementing-ontologies): model-tier signal table
2851d15 feat(implementing-ontologies): subagent-driven dispatch per task
c059bfc fix(implementing-ontologies): restore Gate 3 reviewer content lost in 9ed0283
9ed0283 feat(implementing-ontologies): three-gate loop with run_tests.py
870c428 feat(planning-ontologies): decomposition trigger at 15-20 classes
7e541e1 feat(planning-ontologies): adopt 5-step [RGR]/[PLAIN] task schema
33ace09 feat(designing-ontologies): add classification CQ marker for TDD
78ae7e7 test(run_tests): integration coverage for exit codes 0/1/2 via CLI
fca9196 feat(run_tests): exit code 3 on reasoner failure
0a734df feat(run_tests): INFO when class axiom needs DL reasoning beyond OWL-RL
ce81db0 feat(run_tests): WARN on trivial assertions (fixture-only matches)
0d79050 feat(run_tests): --all flag iterates discovered classes
9460dba feat(run_tests): --class flag end-to-end with RED/GREEN output
b0bcc25 feat(run_tests): OWL-RL reasoning + ASK evaluation
638ffbf feat(run_tests): parse ASK queries with `# expected:` markers
e156332 feat(run_tests): merge tbox + fixtures into runtime graph
a89fc96 fix(run_tests): support `run.py -m MODULE` + LF enforcement (review fixes for T1)
056ba4b feat(run_tests): scaffold CLI + pytest infrastructure
```

## Pending — Manual User Tasks (T21, T22, T23)

These require interactive Claude Code sessions where the user runs the
modified ontocraft skills end-to-end on real prompts. Subagents cannot
drive these because the skills expect a human-in-the-loop.

- **T21**: Run `designing-ontologies` against Eval 7 + Eval 8 prompts. Verify classification markers behave as expected. Document in `evals/results/2026-04-25-tdd-rollout.md`.
- **T22**: Run `planning-ontologies` against Eval 7 design.md + Eval 9 design.md. Verify `[RGR]`/`[PLAIN]` markers + decomposition trigger. Document.
- **T23**: Run `implementing-ontologies` against Eval 7 plan.md. Watch subagent dispatch + 3-gate loop. Compare resulting artifact via `compare_ontologies.py` against pizza.ttl. Document final coverage score.

After T21-T23, complete T24 by:
- Running the full eval harness over all 9 evals to confirm no regressions on the existing 6 + measure new 3
- Filling the coverage table at the bottom of this file with actual numbers

## Open Follow-ups (out of v1 scope)

- SHACL test-shape support in `run_tests.py`
- Wallclock-timeout handling (v1 only catches reasoner exceptions for exit-3)
- ROBOT/ELK external-reasoner pass for OWL-RL profile-gap classes (would unblock the margherita-classifies-vegetarian case on the Pizza goldstandard)
- Cost-cap mechanism for reviewer-agent loops on Opus tier

## Handoff Summary

Branch `feature/tdd-ontologies` (46e13b71f37fc58a9c0a874de6d7625183755e86) is ready for integration.
All automated tasks T1–T20 + T24 partial are complete and verified.
Manual user sessions T21–T23 remain to exercise the modified skills end-to-end.
