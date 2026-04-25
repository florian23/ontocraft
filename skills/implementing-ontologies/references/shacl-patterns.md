# SHACL Patterns

SHACL (Shapes Constraint Language) — W3C Recommendation, <https://www.w3.org/TR/shacl/>. Used to validate RDF data against shape constraints. Coexists with OWL: OWL describes what *can* be inferred, SHACL describes what *must* hold.

When to use SHACL: instance-level data validation, ETL contracts, pre-publish gates, closed-world checks (OWL is open-world by default — SHACL gives you closure where you actually need it).

## Header

```turtle
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix : <https://example.org/myonto/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
```

## Pattern 1 — Class Targeting

Validate every instance of a class:

```turtle
:PersonShape a sh:NodeShape ;
    sh:targetClass :Person ;
    sh:property [
        sh:path :hasName ;
        sh:minCount 1 ;
        sh:maxCount 1 ;
        sh:datatype xsd:string ;
    ] ;
    sh:property [
        sh:path :hasAge ;
        sh:datatype xsd:integer ;
        sh:minInclusive 0 ;
        sh:maxInclusive 150 ;
    ] .
```

Every Person must have exactly one name (string) and an integer age between 0 and 150 (or no age at all — `sh:minCount` defaults to 0).

## Pattern 2 — Required Object Property

```turtle
:BookShape a sh:NodeShape ;
    sh:targetClass :Book ;
    sh:property [
        sh:path :hasAuthor ;
        sh:minCount 1 ;
        sh:class :Person ;
        sh:nodeKind sh:IRI ;  # not a literal, must be an IRI
    ] .
```

Every Book must have at least one author, who is a Person (typed instance, not a string).

## Pattern 3 — Pattern / Regex Validation

```turtle
:ISBNShape a sh:PropertyShape ;
    sh:path :isbn ;
    sh:datatype xsd:string ;
    sh:pattern "^[0-9]{13}$" ;  # ISBN-13
    sh:message "ISBN must be 13 digits"@en .
```

## Pattern 4 — Allowed Values (sh:in)

```turtle
:GenderShape a sh:PropertyShape ;
    sh:path :gender ;
    sh:in ( "female" "male" "other" "unknown" ) .
```

Note: enumerations of strings are easy this way; for first-class concepts, use SKOS instead and validate the IRI is in a `skos:ConceptScheme`.

## Pattern 5 — Conditional Constraints (sh:and / sh:or / sh:xone / sh:not)

```turtle
:OrderShape a sh:NodeShape ;
    sh:targetClass :Order ;
    sh:xone (
        [ sh:property [ sh:path :paidWithCard ; sh:minCount 1 ] ]
        [ sh:property [ sh:path :paidWithCash ; sh:minCount 1 ] ]
    ) .
```

Exactly one payment method.

## Pattern 6 — SPARQL-Based Constraints (when shape language isn't enough)

```turtle
:NoSelfReferenceShape a sh:NodeShape ;
    sh:targetClass :Person ;
    sh:sparql [
        sh:select """
            SELECT $this WHERE {
                $this :knows $this .
            }
        """ ;
        sh:message "A Person cannot know themselves directly"@en ;
    ] .
```

Use sparingly — SPARQL constraints are harder to read and debug than declarative shapes.

## Pattern 7 — Closed Shapes

By default SHACL is open: extra properties don't fail. To require that *only* declared properties exist:

```turtle
:StrictPersonShape a sh:NodeShape ;
    sh:targetClass :Person ;
    sh:closed true ;
    sh:ignoredProperties ( rdf:type rdfs:label ) ;
    sh:property [ sh:path :hasName ; sh:minCount 1 ] ;
    sh:property [ sh:path :hasAge ] .
```

## Severity

Default severity is `sh:Violation`. Two lighter levels for advisory checks:

```turtle
:OptionalEmailShape a sh:PropertyShape ;
    sh:path :hasEmail ;
    sh:minCount 1 ;
    sh:severity sh:Warning ;
    sh:message "Person should have an email"@en .
```

Severities: `sh:Info` < `sh:Warning` < `sh:Violation`. `validate.py` will surface all three but only Violation blocks the gate.

## SHACL ↔ OWL — division of responsibility

| Use OWL when... | Use SHACL when... |
|---|---|
| You want the reasoner to **classify** instances | You want to **validate** instances against rules |
| Open-world assumption is fine | You need closed-world checks |
| You're describing what *can be inferred* | You're describing what *must be true* |
| You're modeling at the schema level | You're contracting on data quality |

A real ontology often ships both: OWL T-Box for inference, SHACL for instance contracts.

## Anti-Patterns

- **Reinventing OWL in SHACL.** Don't model class hierarchy via SHACL — use OWL.
- **Closed shapes by default.** Most ontologies should be open; reach for `sh:closed true` only when you have a specific reason (data exchange contracts, regulatory submissions).
- **Mixing constraint and inference vocabularies in the same shape.** Keep `:isbn sh:pattern ...` and `:isbn rdfs:range xsd:string` aligned but expressed in their respective languages.
