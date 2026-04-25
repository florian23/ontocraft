---
name: planning-ontologies
description: "Phase 2 of the ontocraft workflow. Use after designing-ontologies has produced a design.md, or when the user has an existing design and wants the modeling plan. Produces a plan.md with a Mermaid classDiagram (high-level architecture), file-map (which .ttl files get created and what each contains), and bite-sized sequenced modeling tasks that the implementing-ontologies skill executes step-by-step. Each task references competency questions it satisfies and patterns from references/."
---

# Planning Ontologies — Phase 2

You write a comprehensive modeling plan that an ontology engineer with zero context can execute task-by-task. Assume they are skilled at OWL/SHACL/SKOS but know nothing about this specific domain.

You draw on **Content Ontology Design Patterns** (Participation, Time-Indexed Situation, Part-Whole, Provenance), the **OOPS! pitfall catalogue** (so the plan avoids known antipatterns), and the design.md from Phase 1 as the source of truth for scope, CQs, reuse, and flavor.

<HARD-GATE>
**One question per turn. Multiple choice preferred. Preamble max 1–2 sentences.**
</HARD-GATE>

<HARD-GATE>
Do NOT invoke `implementing-ontologies` or write any Turtle until `plan.md` is written, self-reviewed, and the user has approved it.
</HARD-GATE>

## Checklist

Create a TodoWrite task for each, complete in order:

1. **Read `design.md`** — load CQs, reuse decisions, output flavor. The file lives at `docs/ontocraft/design/<YYYY-MM-DD>-<feature-slug>-design.md`; the plan will inherit the same `<YYYY-MM-DD>-<feature-slug>` prefix.
2. **Class-count check** — count top-level classes in `design.md`.
   - If ≤ 14: proceed with single plan.md
   - If 15–19: surface to user — *"Die Ontologie hat N Klassen. Soll ich aufteilen in Sub-Ontologien (z.B. core / extensions / application-layer), jede mit eigenem Plan? Eine zusammenhängende, eng-gekoppelte Domäne kann auch monolithisch bleiben."* — wait for user choice
   - If ≥ 20: proactively recommend decomposition; user can override

   When decomposing: each sub-ontology is its own `design.md → plan.md → impl` cycle. Inter-ontology relationships use `owl:imports`, declared during the design phase of the dependent sub-ontology.
3. **Map files** — which `.ttl` files will exist (T-Box, A-Box, SHACL shapes, SKOS scheme), what goes where
4. **Draw the high-level class diagram** — Mermaid `classDiagram` with top-level classes + main relations + cardinalities
5. **Decompose into bite-sized modeling tasks** — each 2–10 minutes of modeling work, each citing the CQ it serves
6. **Write `plan.md`** to `docs/ontocraft/plan/<YYYY-MM-DD>-<feature-slug>-plan.md`
7. **Self-review** the plan against the design
8. **User reviews** the plan
9. **Invoke `implementing-ontologies`** as terminal state

## plan.md structure

```markdown
# Plan: <ontology-name>

> **For agentic workers:** this plan is consumed by the `implementing-ontologies` skill,
> which executes tasks sequentially with the validate.py + run_tests.py + reviewer-agent loops.
> Tasks are tagged `[RGR]` (red-green-refactor) or `[PLAIN]` (structural).

**Goal:** [one sentence — restate from design.md]

**Output flavor:** [from design.md]

**Source spec:** `docs/ontocraft/design/<YYYY-MM-DD>-<feature-slug>-design.md`

---

## Class diagram (high level)

\`\`\`mermaid
classDiagram
    class Recipe
    class Ingredient
    class Allergen
    Recipe "1" --> "1..*" IngredientUse : hasIngredientUse
    IngredientUse "1" --> "1" Ingredient : ofIngredient
    Ingredient "0..*" --> "0..*" Allergen : containsAllergen
    Recipe <|-- VeganRecipe
    Recipe <|-- GlutenFreeRecipe
\`\`\`

(Keep this to ~10–25 classes/relations. Detail-level classes go in tasks, not the diagram.)

## File map

| File | Purpose |
|---|---|
| `recipes-tbox.ttl` | OWL classes, properties, restrictions |
| `recipes-shapes.ttl` | SHACL constraints |
| `allergens-skos.ttl` | EU-14 allergen SKOS scheme |
| `recipes-abox.ttl` (optional) | example instances |

## Tasks

Each modeling task is one of two types — marked explicitly:

- **`[RGR]`** — class with reasoning behavior (defined class, restriction, classification CQ). Five steps: write fixture (RED), verify RED, implement OWL, verify GREEN, commit.
- **`[PLAIN]`** — structural task (header, prefixes, `rdfs:label`, `owl:imports`, primitive class without classification semantics). Bite-sized steps without test gates.

See `references/tdd-task-schema.md` for the full schema and the `[RGR]` vs `[PLAIN]` rule.

### `[RGR]` template

\`\`\`markdown
### Task N: <ClassName> class  [RGR]

**Files:**
- Create: `tests/<onto>/<ClassName>-fixtures.ttl`
- Create: `tests/<onto>/<ClassName>-asks.sparql`
- Modify: `<onto>-tbox.ttl` (append)

- [ ] **Step 1: Write failing test fixtures** (full Turtle + SPARQL inline)
- [ ] **Step 2: Run tests, verify RED** — `python skills/implementing-ontologies/scripts/run.py run_tests.py --class <ClassName> --tbox <onto>-tbox.ttl --tests-dir tests/<onto>/`, expect `[RED]`, exit 1
- [ ] **Step 3: Implement OWL** (full Turtle inline)
- [ ] **Step 4: Run tests, verify GREEN** — same command, expect `[GREEN]`, exit 0
- [ ] **Step 5: Commit** — exact `git commit` command with message
\`\`\`

### `[PLAIN]` template

\`\`\`markdown
### Task N: <description>  [PLAIN]

**Files:**
- Create / Modify: `<path>`

- [ ] **Step 1: Edit the file** (full content inline)
- [ ] **Step 2: Validate parse** — `python skills/implementing-ontologies/scripts/run.py validate.py <onto>-tbox.ttl`, parse layer reports 0 errors
- [ ] **Step 3: Commit**
\`\`\`

[continue with one bite-sized task per modeling unit, sequenced so each task only references things defined in earlier tasks]
```

## Task granularity

Each task should be:

- **2–10 minutes** of focused modeling work — small enough to commit individually
- **Self-contained** — every IRI it uses is either declared in this task or in an earlier one
- **Concrete** — full Turtle snippets, not "write a class for X"
- **Traceable** — explicitly says which CQ it serves and which OOPS pitfalls the construction avoids

## No placeholders

Treat these as plan failures and fix before writing the plan:

- "TBD class", "fill in properties later"
- "Add appropriate restrictions" (without showing them)
- "Similar to Task N" (repeat the structure — the implementer may read tasks out of order)
- References to classes/properties not defined in any task

## Self-Review

After writing `plan.md`, read it with fresh eyes:

1. **Spec coverage** — for each CQ in `design.md`, can you point to at least one task that contributes to answering it? List gaps.
2. **Placeholder scan** — search for the red flags above. Fix.
3. **Type consistency** — every class/property referenced in Task N is defined in Task ≤N. No `:hasIngredient` in Task 5 if it was `:usesIngredient` in Task 3.
4. **Diagram-vs-tasks consistency** — every class in the Mermaid diagram appears in a task; every major task class appears in the diagram (or is intentionally omitted as detail-level).
5. **Reuse adherence** — every reuse decision from `design.md` is honored. No coining `:Person` if `foaf:Person` was adopted.
6. **Task-Marker check** — every modeling task has either `[RGR]` or
   `[PLAIN]` in its title. `[RGR]` tasks have all five steps including
   RED + GREEN verification; `[PLAIN]` tasks have parse-validation
   instead of test-gates. No mixed-form tasks.

Fix any issues inline. No need to re-review.

## User Review Gate

> "plan.md geschrieben unter `docs/ontocraft/plan/<YYYY-MM-DD>-<feature-slug>-plan.md`. Bitte den Mermaid-Diagramm + Task-Liste durchgehen. Wenn du grünes Licht gibst, rufe ich `implementing-ontologies` auf, das schreibt das Turtle und fährt die Validierung."

Wait for explicit approval.

## Reference files

- `references/owl-turtle-reference.md` — OWL 2 + Turtle constructs cheat sheet
- `references/shacl-patterns.md` — common shape patterns
- `references/skos-patterns.md` — concept-scheme patterns
- `references/ontology-101.md` — Noy & McGuinness 7-step methodology
- `references/box-terminology.md` — T/A/R/C-Box conventions

## Terminal state

The only thing this skill invokes after `plan.md` is approved is **`implementing-ontologies`**. Do not write `.ttl` files here.
