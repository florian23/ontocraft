# Model Dispatch — Tier Signal Table

Inherits from Superpowers `subagent-driven-development/SKILL.md` Z. 87-100:
*"Use the least powerful model that can handle each role."*

## Signal table

| Task signal | Recommended tier | Rationale |
|---|---|---|
| `[PLAIN]` task — header, prefixes, `rdfs:label`, `owl:imports`, single-line annotation | **cheap** (e.g. Haiku) | Pure mechanical, complete spec, single file, no judgment |
| `[RGR]` with primitive class + simple `rdfs:subClassOf` + 0–1 restriction | **cheap** (e.g. Haiku) | Mechanical when spec is concrete; RGR-discipline is checklist-following, not reasoning |
| `[RGR]` with **defined class** (`owl:equivalentClass` + `intersectionOf` + multiple restrictions, or universal+existential mix) | **standard** (e.g. Sonnet) | Requires reasoning about Genus-Differentia, P14 vacuous-truth check, OWL-RL profile-gap awareness |
| Cross-class refactor (multiple `[RGR]` tasks share a pattern that should be lifted) | **standard** (e.g. Sonnet) | Multi-file integration concern |
| Reviewer-agent dispatch (Gate 3) — OOPS, Gruber, FAIR, OQuaRE, CQ-coverage | **most capable** (e.g. Opus) | Qualitative ontology judgment; architecture/review tier |
| Orchestrator (implementing-ontologies driving the loop) | **standard or capable**, inherits from session | Coordination + judgment about gate failures + user-facing one-question discipline |

## Escalation rule

When a subagent returns `BLOCKED`:

1. **Context problem** (subagent missing info) → provide more context, re-dispatch **same tier**
2. **Reasoning problem** (subagent says it can't figure out the modeling) → re-dispatch **one tier up**
3. **Plan problem** (subagent says the plan itself is wrong) → escalate to user

Never force the same tier to retry without changes (Superpowers
`subagent-driven-development` SKILL.md Z. 118).

## Tier abstraction

The skill uses **tier names**, not concrete model IDs. Concrete model IDs
(Haiku 4.5 / Sonnet 4.6 / Opus 4.7 etc.) are picked per session by the user
or the harness, not hard-coded. This keeps the skill stable as new model
generations land.
