# SKOS Patterns

SKOS (Simple Knowledge Organization System) — W3C Recommendation, <https://www.w3.org/TR/skos-reference/>. Used for thesauri, controlled vocabularies, classification schemes, taxonomies of concepts.

**The crucial distinction:** SKOS Concepts are **individuals** (instances), not classes. A SKOS taxonomy of "subject categories" is a flat set of `skos:Concept` resources linked by `skos:broader` / `skos:narrower`. They are *not* OWL classes you would use as types.

When to use SKOS: any controlled vocabulary that is *referenced* but not *modeled into the schema*. Subject codes, language codes, document types, status enums, country lists, taxonomy tags.

When **not** to use SKOS: when you need to attach OWL axioms (restrictions, characteristics) to the things — those are classes/individuals in your domain ontology, not concepts in a SKOS scheme.

## Header

```turtle
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix : <https://example.org/myvocab/> .
@prefix dcterms: <http://purl.org/dc/terms/> .

:scheme a skos:ConceptScheme ;
    dcterms:title "My Subject Vocabulary"@en ;
    dcterms:creator "..." ;
    dcterms:license <https://creativecommons.org/licenses/by/4.0/> .
```

## Pattern 1 — Concept Scheme with a Hierarchy

```turtle
:Science a skos:Concept ;
    skos:inScheme :scheme ;
    skos:topConceptOf :scheme ;
    skos:prefLabel "Science"@en ;
    skos:prefLabel "Wissenschaft"@de .

:NaturalSciences a skos:Concept ;
    skos:inScheme :scheme ;
    skos:broader :Science ;
    skos:prefLabel "Natural Sciences"@en ;
    skos:altLabel "Hard Sciences"@en .

:Physics a skos:Concept ;
    skos:inScheme :scheme ;
    skos:broader :NaturalSciences ;
    skos:prefLabel "Physics"@en ;
    skos:definition "The natural science that studies matter, motion, energy, and force."@en .

:scheme skos:hasTopConcept :Science .
```

Key points:
- One `prefLabel` per language; many `altLabel` for synonyms; many `hiddenLabel` for misspellings/historical forms
- `skos:broader` and `skos:narrower` are inverse — declare one direction, both are usually included for navigation but inverse can be inferred
- `skos:topConceptOf` and `skos:hasTopConcept` are inverse; declare both for clarity

## Pattern 2 — Cross-Scheme Mapping

```turtle
:Physics skos:exactMatch <http://dewey.info/class/530/> .
:NaturalSciences skos:closeMatch <http://example.org/loc/qa> .
:Computing skos:relatedMatch <http://example.org/cidoc/E25> .
:Physics skos:broadMatch <http://example.org/some-other-vocab/Science> .
```

Mapping vocabulary:

| Property | Meaning |
|---|---|
| `skos:exactMatch` | Concepts are interchangeable for retrieval purposes |
| `skos:closeMatch` | Sufficiently similar to be used interchangeably in some applications |
| `skos:broadMatch` | Source has broader scope than target |
| `skos:narrowMatch` | Source has narrower scope than target |
| `skos:relatedMatch` | Associative, non-hierarchical relationship |

## Pattern 3 — Notation (Codes)

For taxonomies that have codes (Dewey, ISO 3166, ICD):

```turtle
:de a skos:Concept ;
    skos:inScheme :countries ;
    skos:notation "DE"^^xsd:string ;
    skos:prefLabel "Germany"@en ;
    skos:prefLabel "Deutschland"@de .
```

Notations are *not* labels — they're identifiers in their own classification system. Searchable but not localized.

## Pattern 4 — Polyhierarchy

A concept can have multiple `skos:broader` parents:

```turtle
:Biophysics a skos:Concept ;
    skos:inScheme :scheme ;
    skos:broader :Physics ;
    skos:broader :Biology ;
    skos:prefLabel "Biophysics"@en .
```

SKOS explicitly allows polyhierarchy. (OWL classes can too, but SKOS makes it natural.)

## Pattern 5 — Collection (a labelled grouping that is not itself a concept)

```turtle
:LifeSciences a skos:Collection ;
    skos:prefLabel "Life Sciences"@en ;
    skos:member :Biology, :Medicine, :Biochemistry .
```

A `skos:Collection` is a curated grouping of concepts that is not itself a hierarchical level. Useful for editorial groupings ("most-used categories", "deprecated terms").

## SKOS-XL — When you need annotated labels

SKOS-XL (eXtended Labels) lets you treat labels as resources with their own metadata (creator, date, source). Use when label provenance matters:

```turtle
@prefix skosxl: <http://www.w3.org/2008/05/skos-xl#> .

:Physics skosxl:prefLabel [
    a skosxl:Label ;
    skosxl:literalForm "Physics"@en ;
    dcterms:source <https://en.wikipedia.org/wiki/Physics> ;
    dcterms:created "2025-01-15"^^xsd:date ;
] .
```

## SKOS ↔ OWL — common confusions

| Wrong | Right |
|---|---|
| Modeling subject-areas as OWL subclasses of `Subject` | Model as `skos:Concept` instances in a `skos:ConceptScheme` |
| Using `skos:broader` to mean `rdfs:subClassOf` | They mean different things — `broader` is between concepts (individuals), `subClassOf` is between classes |
| Punning a `skos:Concept` as an `owl:Class` to attach restrictions | Either the thing is a Class (OWL) or a Concept (SKOS); pick one. If you really need both, OWL 2 punning is allowed but a sign you're conflating roles |
| `skos:exactMatch` between concepts in the same scheme | `exactMatch` is for cross-scheme alignment; within a scheme use `owl:sameAs` if needed (but it usually shouldn't be needed) |

## Validation Notes

The `skos:` namespace ships its own SKOS integrity rules (S14, S27, etc. — see the SKOS Reference). Common violations:

- A concept with both `skos:prefLabel` "X"@en and `skos:altLabel` "X"@en (same string in same language)
- Two concepts with the same `skos:prefLabel` in the same language and scheme
- A `skos:broader` cycle

`pyshacl` with the SKOS shapes (available separately) can check most of these. If you don't load the shapes, document the SKOS rules you're respecting.
