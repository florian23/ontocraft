# Turtle + OWL 2 Cheat Sheet

Quick reference for the constructs you reach for most. The full spec is at <https://www.w3.org/TR/owl2-primer/> and <https://www.w3.org/TR/turtle/>.

## Turtle Header — every artifact starts like this

```turtle
@prefix : <https://example.org/myonto/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix dcterms: <http://purl.org/dc/terms/> .

<https://example.org/myonto/> a owl:Ontology ;
    dcterms:title "My Ontology"@en ;
    dcterms:description "What this ontology is for."@en ;
    dcterms:creator "..." ;
    dcterms:license <https://creativecommons.org/licenses/by/4.0/> ;
    owl:versionInfo "0.1.0" .
```

The `owl:Ontology` declaration is what avoids OOPS P38; the license avoids P41.

## Classes & Hierarchy

```turtle
:Person a owl:Class ;
    rdfs:label "Person"@en ;
    rdfs:comment "A human being."@en .

:Author a owl:Class ;
    rdfs:label "Author"@en ;
    rdfs:subClassOf :Person .

# Disjointness — assert when siblings can never overlap
:Person owl:disjointWith :Organization .

# Or for many siblings:
[ a owl:AllDisjointClasses ;
  owl:members ( :Person :Organization :Place ) ] .
```

## Object & Datatype Properties

```turtle
:authorOf a owl:ObjectProperty ;
    rdfs:label "author of"@en ;
    rdfs:domain :Author ;
    rdfs:range :Book ;
    owl:inverseOf :hasAuthor .

:hasAuthor a owl:ObjectProperty ;
    rdfs:domain :Book ;
    rdfs:range :Author .

:isbn a owl:DatatypeProperty ;
    rdfs:domain :Book ;
    rdfs:range xsd:string ;
    a owl:FunctionalProperty .  # at most one ISBN per book
```

**P19 watch:** if a property's domain is "Author OR Editor", you cannot use two `rdfs:domain` triples (RDFS reads them as intersection). Use a class union:

```turtle
:authorOf rdfs:domain [
    a owl:Class ;
    owl:unionOf ( :Author :Editor )
] .
```

## Property Characteristics

| Characteristic | Type | Example |
|---|---|---|
| `owl:FunctionalProperty` | At most one value per subject | `hasISBN` |
| `owl:InverseFunctionalProperty` | Subject is unique by value | `hasEmail` |
| `owl:TransitiveProperty` | A→B, B→C ⇒ A→C | `ancestorOf` |
| `owl:SymmetricProperty` | A→B ⇒ B→A | `siblingOf` |
| `owl:AsymmetricProperty` | A→B ⇒ ¬(B→A) | `parentOf` |
| `owl:ReflexiveProperty` | A→A always | `partOfSelf` |
| `owl:IrreflexiveProperty` | ¬(A→A) | `nextSibling` |

Wrong characteristic declarations are critical pitfalls (P28/P29). Test mentally with two or three concrete instance pairs before committing.

## Restrictions — `someValuesFrom`, `allValuesFrom`, cardinality

```turtle
# Every Book HAS SOME author
:Book rdfs:subClassOf [
    a owl:Restriction ;
    owl:onProperty :hasAuthor ;
    owl:someValuesFrom :Person
] .

# Every Book has AT MOST 5 authors
:Book rdfs:subClassOf [
    a owl:Restriction ;
    owl:onProperty :hasAuthor ;
    owl:maxCardinality "5"^^xsd:nonNegativeInteger
] .
```

**P14 watch:** `owl:allValuesFrom` is *vacuously true* when there are no values — it does **not** require any. To require *at least one* of a type, combine `someValuesFrom` with `allValuesFrom` or just use `someValuesFrom`.

**P15 watch:** `owl:complementOf` and `owl:someValuesFrom` interact subtly:
- "has some non-X" → `someValuesFrom (complementOf X)`
- "has no X" → `complementOf (someValuesFrom X)`

These mean different things — be explicit which you want.

## Equivalence

```turtle
# Co-extensive classes
:Author owl:equivalentClass [
    a owl:Class ;
    owl:intersectionOf (
        :Person
        [ a owl:Restriction ;
          owl:onProperty :authorOf ;
          owl:someValuesFrom :Book ]
    )
] .
```

This makes `Author` a **defined class** — the reasoner will classify any Person who is the author of some Book as an Author. That's classification (avoids P16).

**P31 watch:** equivalent-class declarations are reasoner-amplified. Wrong ones cause silent collapse of class extensions.

## SKOS Concepts (when modeling vocabularies, not classes)

See `skos-patterns.md`. Short version: SKOS concepts are individuals (`a skos:Concept`), not classes. Don't confuse the two.

## Naming Conventions

Pick one and document it once (avoids P22):

- **Hash IRIs** — `https://example.org/myonto#Person`. Easy fragment-based lookup; whole ontology must load to follow a link.
- **Slash IRIs** — `https://example.org/myonto/Person`. Each term dereferenceable independently; preferred for large vocabularies.

Local names typically:
- **Classes** — UpperCamelCase (`Person`, `BookSeries`)
- **Properties** — lowerCamelCase (`hasAuthor`, `dateOfBirth`)
- **Individuals** — lowerCamelCase or descriptive identifier (`marieCurie`, `book/9780321125217`)

## Validation Pitfalls — common fixes

| Symptom | Likely cause | Fix |
|---|---|---|
| `pyshacl` reports "node X conforms to none of these shapes" | Class targeted by shape doesn't have any instances yet, or instances missing required property | Add instances or relax shape to `sh:minCount 0` |
| Reasoner makes everything inconsistent | Probably a wrong equivalence (P31) or disjointness asserted between classes that share an instance | Inspect `owl:equivalentClass` and `owl:disjointWith` axioms |
| "Class is unsatisfiable" | Restrictions contradict each other or contradict superclass | Inspect `rdfs:subClassOf` chain for contradictory cardinalities or restrictions |
| `rdflib` ParserError at column N | Bad Turtle syntax — usually missing `.` between triples or missing `;` between predicate-objects | Check the line preceding column N |
| Inferred triples that don't match intent | Wrong characteristic (Symmetric/Transitive/InverseFunctional), wrong domain/range, or hijacked external IRI (P40) | Audit characteristic axioms; never assert on external IRIs without `owl:imports` |
| Lint layer warns about unused prefix `X` | `@prefix X:` declared but no `X:` token referenced in the body | Either drop the `@prefix` line, or actually use the vocabulary (e.g., if you imported `skos:` then use `skos:prefLabel` / `skos:definition`, not `rdfs:label` alone). An imported namespace signals intent — leaving it unused is either dead weight or a forgotten reuse opportunity. |

## Anti-Pattern: Imported but unused vocabulary

A common subtle bug: you `@prefix skos: <…>` thinking you'll use SKOS for richer labels and definitions, then habitually fall back to `rdfs:label` and forget. The `skos:` import sits there, declaring intent that the artifact doesn't fulfil.

The Lint layer in `validate.py` catches this. When it warns, **fix it deliberately**:
- If you actually wanted SKOS richness → switch your labels/definitions to `skos:prefLabel` / `skos:altLabel` / `skos:definition`
- If you didn't really need it → delete the `@prefix` line

Don't suppress the warning by adding a token reference somewhere just to silence the linter. The point is whether the vocabulary is **functionally used**, not whether the linter is satisfied.

## OWL 2 Profiles — when to constrain

The full OWL 2 DL is what most reasoners support. Subprofiles trade expressivity for performance:

- **OWL EL** — polynomial reasoning, no inverse properties or universal restrictions; used by SNOMED CT and most large biomedical ontologies
- **OWL QL** — supports query rewriting over relational data; used for ontology-based data access (OBDA)
- **OWL RL** — supports rule-based implementation; what `owlrl` in our `validate.py` covers
- **OWL DL** — full description-logic expressivity; needs HermiT/Pellet (Java) for full reasoning

Default to **OWL DL**. Constrain to a profile only when there's a concrete reason (scale, query rewriting, deployment target).
