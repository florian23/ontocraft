# Ontocraft Dated/Named Output Paths — Spec Record

**Status:** implemented (v0.5.0)
**Date:** 2026-04-25
**Owner:** Florian Thiemer
**Target project:** ontocraft (this repo)

## Goal

Migrate the three chained skills' default output paths from the opaque
`docs/ontologies/<name>/{design,plan,review}.md` convention to Superpowers-style
**dated, feature-named** filenames that are immediately identifiable in a flat
directory listing.

## New Path Convention

```
docs/ontocraft/design/<YYYY-MM-DD>-<feature-slug>-design.md
docs/ontocraft/plan/<YYYY-MM-DD>-<feature-slug>-plan.md
docs/ontocraft/review/<YYYY-MM-DD>-<feature-slug>-review.md
```

All three files in a design→plan→review triplet **share the same `<YYYY-MM-DD>-<feature-slug>` prefix**, making it trivial to pair them.

## Slug-Derivation Rule

1. Take the ontology name (or domain noun) from the brief.
2. Lower-case, replace spaces and underscores with hyphens, remove special characters → kebab-case.
3. Keep it short (2–4 words max). Examples: `recipe-allergen`, `pizza-tdd-roundtrip`, `sensor-observations`.
4. If the name is ambiguous or too long, ask the user exactly one MC question:
   *"Kurzer Feature-Name für den Dateinamen? (kebab-case, z.B. `recipe-allergen` oder `pizza-tdd-roundtrip`)"*

## Why

Superpowers-convention files sort by date in any file manager, carry their purpose in their name, and pair across phases without needing to inspect content — same ergonomic benefit as dated Superpowers specs.

## Affected Files (v0.5.0)

- `skills/designing-ontologies/SKILL.md` — added "Determine feature-slug" step (8), updated write path (step 9) and review gate message
- `skills/planning-ontologies/SKILL.md` — updated read step (1), write path (step 6), `Source spec:` template line, and review gate message
- `skills/implementing-ontologies/SKILL.md` — updated read steps (1–2) and hand-over step (11) + terminal state
- `.claude-plugin/plugin.json` — bumped to v0.5.0, added mention of dated/named paths
- `.claude-plugin/marketplace.json` — bumped to v0.5.0, added mention of dated/named paths
