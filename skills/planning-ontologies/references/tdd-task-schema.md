# TDD Task Schema for plan.md

## `[RGR]` vs `[PLAIN]` rule

A task is **`[RGR]`** if either condition holds:

1. The class being modeled has an `owl:equivalentClass`, `owl:intersectionOf`,
   or `owl:Restriction` axiom whose effect is testable through reasoning
   (i.e., a defined class), OR
2. The class is referenced by a CQ in `design.md` whose
   `Klassifikation?` column is YES.

Otherwise the task is **`[PLAIN]`**:

- Ontology-Header, prefix declarations
- `rdfs:label`, `rdfs:comment`, annotation-only edits
- `owl:imports` declarations
- Primitive classes used only as genus (e.g. `:Topping` with hand-curated subclasses)
- Property declarations without restriction effect

**Default:** `[PLAIN]`. Promotion to `[RGR]` requires one of the two conditions
above. This avoids the failure mode "every class gets a fake test that proves
nothing".

## Why two task shapes?

- `[RGR]` enforces the Red-Green-Refactor discipline: write the failing test,
  see it fail, write the code, see it pass. The Step-2 RED requirement is the
  guarantee that the test actually exercises classification -- if Step 2 already
  shows GREEN, the test is trivial and proves nothing.
- `[PLAIN]` keeps mechanical edits short -- adding a `rdfs:label` does not need
  a test gate, because there is no classification behavior to verify. Forcing
  a 5-step pattern there would create cargo-cult fake tests.

## Decomposition trigger

If `design.md` lists >= 15 top-level classes, `planning-ontologies` should
**suggest decomposition into sub-ontologies** before generating plan.md.
Each sub-ontology gets its own design.md -> plan.md -> impl cycle, with
inter-ontology relationships expressed through `owl:imports` declared
during the design phase.

The threshold is a **soft trigger**: the user decides. Tightly-coupled
domains may legitimately stay monolithic at 18-20 classes; loosely-coupled
domains might benefit from decomposition at 12.

## Model dispatch hint

`plan.md` does **not** carry a model-tier annotation. Tier selection
happens at dispatch time in `implementing-ontologies` based on task
type (`[PLAIN]`/`[RGR]`) and class-axiom complexity. See
`skills/implementing-ontologies/references/model-dispatch.md`.
