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

1. **Read `design.md`** — load CQs, reuse decisions, output flavor
2. **Map files** — which `.ttl` files will exist (T-Box, A-Box, SHACL shapes, SKOS scheme), what goes where
3. **Draw the high-level class diagram** — Mermaid `classDiagram` with top-level classes + main relations + cardinalities
4. **Decompose into bite-sized modeling tasks** — each 2–10 minutes of modeling work, each citing the CQ it serves
5. **Write `plan.md`** to `docs/ontologies/<name>/plan.md`
6. **Self-review** the plan against the design
7. **User reviews** the plan
8. **Invoke `implementing-ontologies`** as terminal state

## plan.md structure

```markdown
# Plan: <ontology-name>

> **For agentic workers:** this plan is consumed by the `implementing-ontologies` skill, which executes tasks sequentially with the validate.py + reviewer-agent loops.

**Goal:** [one sentence — restate from design.md]

**Output flavor:** [from design.md]

**Source spec:** `<path>/design.md`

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

### Task 1: Ontology header + prefix declarations

**File:** Create `recipes-tbox.ttl`

**What to write:**
\`\`\`turtle
@prefix : <https://example.org/recipes/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix schema: <https://schema.org/> .

<https://example.org/recipes/> a owl:Ontology ;
    dcterms:title "Recipe & Allergen Ontology"@en ;
    dcterms:license <https://creativecommons.org/licenses/by/4.0/> ;
    owl:versionInfo "0.1.0" .
\`\`\`

**CQ served:** none directly (foundational)
**Pitfalls avoided:** OOPS-P38 (no ontology declaration), OOPS-P41 (no license)

---

### Task 2: Top-level Recipe class with required properties

**File:** Modify `recipes-tbox.ttl`

**What to write:**
\`\`\`turtle
:Recipe a owl:Class ;
    rdfs:subClassOf schema:Recipe ;
    rdfs:label "Recipe"@en, "Rezept"@de .

:hasIngredientUse a owl:ObjectProperty ;
    rdfs:domain :Recipe ;
    rdfs:range :IngredientUse .
\`\`\`

**CQ served:** CQ1 (which ingredients does recipe X have?)
**Pitfalls avoided:** OOPS-P11 (missing domain/range), OOPS-P34 (untyped class)

---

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

Fix any issues inline. No need to re-review.

## User Review Gate

> "plan.md geschrieben unter `<path>`. Bitte den Mermaid-Diagramm + Task-Liste durchgehen. Wenn du grünes Licht gibst, rufe ich `implementing-ontologies` auf, das schreibt das Turtle und fährt die Validierung."

Wait for explicit approval.

## Reference files

- `references/owl-turtle-reference.md` — OWL 2 + Turtle constructs cheat sheet
- `references/shacl-patterns.md` — common shape patterns
- `references/skos-patterns.md` — concept-scheme patterns
- `references/ontology-101.md` — Noy & McGuinness 7-step methodology
- `references/box-terminology.md` — T/A/R/C-Box conventions

## Terminal state

The only thing this skill invokes after `plan.md` is approved is **`implementing-ontologies`**. Do not write `.ttl` files here.
