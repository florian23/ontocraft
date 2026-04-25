# OOPS! Pitfall Catalogue

The 41 ontology pitfalls catalogued by Poveda-Villalón, Suárez-Figueroa & Gómez-Pérez (UPM Madrid, Ontology Engineering Group). Source: <https://oops.linkeddata.es/catalogue.jsp> — paper: *OOPS! (OntOlogy Pitfall Scanner!): An On-line Tool for Ontology Evaluation*, IJSWIS 10(2), 2014.

This file is the reference the **Ontology Reviewer agent** uses to ground its findings. When the reviewer cites a pitfall, it must use the OOPS-ID (Pxx) so the designer can look it up here.

## Severity Levels

- **Critical** — the ontology is logically wrong, will produce bad inferences, or breaks lookup. Must fix.
- **Important** — the ontology works but a competent reviewer would block it (missing types, missing license, overspecialization). Must fix unless explicitly accepted.
- **Minor** — preference / polish; designer + user decide.

## The 41 Pitfalls

| ID | Name | Severity | What it is | How to spot it |
|---|---|---|---|---|
| P01 | Creating polysemous elements | Critical | One IRI is used to mean two distinct concepts in different contexts. | The same class/property is used inconsistently across axioms; rdfs:label and usage diverge. |
| P02 | Creating synonyms as classes | Minor | Multiple classes named for synonyms of the same concept, declared `owl:equivalentClass`. | Two or more classes that always co-occur and share the same definition. |
| P03 | Creating the relationship "is" | Critical | A property literally named `is`/`isA` instead of using `rdfs:subClassOf` or `rdf:type`. | Custom property whose name suggests subsumption or instantiation. |
| P04 | Creating unconnected ontology elements | Minor | Classes/properties exist but are never linked to anything else. | Orphan IRIs with no triples beyond their declaration. |
| P05 | Defining wrong inverse relationships | Critical | Two properties declared `owl:inverseOf` but they are not actually inverse. | Reasoner permits or infers triples that contradict intended semantics. |
| P06 | Including cycles in a class hierarchy | Critical | A subclass chain loops back to itself. | A `rdfs:subClassOf*` B and B `rdfs:subClassOf*` A. |
| P07 | Merging different concepts in the same class | Minor | One class label/definition spans two distinct ideas (e.g., "Author or Editor"). | Class definition uses "or" / "and"; instances are heterogeneous. |
| P08 | Missing annotations | Minor | No `rdfs:label`, `rdfs:comment`, `dcterms:description`. | Class/property without human-readable metadata. |
| P09 | Missing domain information | Minor | Domain knowledge is implied but not encoded. | Comments or external docs mention concepts the ontology doesn't represent. |
| P10 | Missing disjointness | Important | Sibling classes that should be `owl:disjointWith` aren't. | E.g., `Person` and `Organization` are disjoint in the domain but no axiom asserts it; instances could be both. |
| P11 | Missing domain or range in properties | Important | `rdfs:domain` or `rdfs:range` not declared for an object/data property. | Property has no domain/range axiom. |
| P12 | Equivalent properties not explicitly declared | Important | Two properties have identical semantics but no `owl:equivalentProperty`. | Documentation calls them aliases; users expect interchangeability. |
| P13 | Inverse relationships not explicitly declared | Minor | An inverse exists conceptually but not via `owl:inverseOf`. | Properties `hasParent` and `hasChild` both defined but not linked. |
| P14 | Misusing `owl:allValuesFrom` | Critical | Universal restriction (`only`) used where existential (`some`) was meant. | "All values must be X" is *vacuously true* for instances with no values — almost always a bug. |
| P15 | Using "some not" in place of "not some" | Critical | Quantifier scope error: `some not X` vs. `not (some X)` mean different things. | Restriction reads as "has some non-X" when designer meant "has no X". |
| P16 | Using a primitive class in place of a defined one | Critical | Class declared without necessary+sufficient conditions where automatic classification is needed. | Reasoner cannot infer subsumption that the designer expected. |
| P17 | Overspecializing a hierarchy | Important | Hierarchy leaves are classes that should have been instances. | Leaves never get instances, only further subclasses; class explosion. |
| P18 | Overspecializing the domain or range | Important | Domain/range declared too narrowly, blocking legitimate use. | Property unusable in scenarios the user actually needs. |
| P19 | Defining multiple domains or ranges in properties | Critical | Multiple `rdfs:domain` statements — interpreted as **intersection** by RDFS, not union. | Two `rdfs:domain` axioms; designer expected "Person OR Organization" but got "Person AND Organization" (i.e., nothing). |
| P20 | Misusing ontology annotations | Minor | Wrong annotation property used (e.g., `rdfs:label` for description, `rdfs:comment` for label). | Long prose in `rdfs:label`; one-word `rdfs:comment`. |
| P21 | Using a miscellaneous class | Minor | "Other" / "Misc" catch-all class. | Class named `Other`, `Misc`, `Unclassified`. |
| P22 | Using different naming conventions | Minor | Mix of camelCase, snake_case, kebab-case, PascalCase across IRIs. | Inconsistent local-name conventions in the artifact. |
| P23 | Duplicating a datatype | Important | Custom class for a built-in XSD type (e.g., `:Integer`). | Class whose instances are literally numbers/strings/dates. |
| P24 | Using recursive definitions | Important | A term references itself in its definition. | Definition of A mentions A. |
| P25 | Defining a relationship as inverse to itself | Important | Should have been `owl:SymmetricProperty`. | `owl:inverseOf :p :p`. |
| P26 | Defining inverse relationships for a symmetric one | Important | Symmetric property additionally declared `owl:inverseOf` of itself or another. | Both `owl:SymmetricProperty` and `owl:inverseOf`. |
| P27 | Defining wrong equivalent properties | Critical | Two properties declared equivalent but their semantics differ. | Inferred triples are nonsense after equivalence applied. |
| P28 | Defining wrong symmetric relationships | Critical | Property declared symmetric that isn't (e.g., `hasParent`). | Reasoner produces wrong inferences. |
| P29 | Defining wrong transitive relationships | Critical | Property declared transitive that isn't (e.g., `knows`). | Counter-example: A knows B, B knows C, but A does not know C. |
| P30 | Equivalent classes not explicitly declared | Important | Two classes co-extensive but no `owl:equivalentClass`. | Both classes share identical defining axioms. |
| P31 | Defining wrong equivalent classes | Critical | `owl:equivalentClass` between classes that aren't actually co-extensive. | Reasoner collapses them; instance counts behave wrong. |
| P32 | Several classes with the same label | Minor | Two `rdfs:label` "Person" on different classes. | Label collision in same language. |
| P33 | Creating a property chain with just one property | Minor | `owl:propertyChainAxiom` with a single element — pointless. | Chain length 1. |
| P34 | Untyped class | Important | Used as a class but no `owl:Class` / `rdfs:Class` declaration. | Class referenced in restrictions but has no `rdf:type owl:Class`. |
| P35 | Untyped property | Important | Used as a property but no `owl:ObjectProperty` / `owl:DatatypeProperty` / `rdf:Property`. | Property used in triples but has no type declaration. |
| P36 | URI contains file extension | Minor | `http://example.org/onto.owl#Person` — includes `.owl`. | File extension visible in IRI. |
| P37 | Ontology not available on the Web | Critical | Ontology IRI doesn't dereference. | HTTP GET on ontology IRI returns 4xx/5xx or unrelated content. |
| P38 | No OWL ontology declaration | Important | Missing `<URI> a owl:Ontology` triple. | No `owl:Ontology` instance. |
| P39 | Ambiguous namespace | Critical | Neither ontology IRI nor `xml:base` declared; relative IRIs ambiguous. | Prefix declarations missing or contradictory. |
| P40 | Namespace hijacking | Critical | Using `foaf:` or `dcterms:` IRIs with definitions different from the originals. | Triple asserts new axioms about an external IRI without `owl:imports`. |
| P41 | No license declared | Important | No `dcterms:license` or equivalent on the ontology. | Cannot legally reuse. |

## Dimensional Classification

OOPS! also classifies pitfalls along three dimensions; useful when prioritizing fixes:

- **Structural** — affect the ontology's logical/topological correctness (P01, P03, P05, P06, P14, P15, P16, P19, P25, P26, P27, P28, P29, P31, P40)
- **Functional** — affect the ontology's ability to serve its purpose (P04, P07, P09, P10, P11, P12, P13, P17, P18, P30, P34, P35)
- **Usability-Profiling** — affect adoption and reuse (P02, P08, P20, P21, P22, P32, P33, P36, P37, P38, P41)

## Why Some Critical Pitfalls Aren't Caught by Reasoners

A reasoner can detect inconsistency and unsatisfiability but cannot detect *intent*. P05 (wrong inverses), P14/P15 (quantifier mistakes), P28/P29 (wrong characteristic declarations), and P31 (wrong equivalence) all produce a logically consistent ontology that infers *wrong things*. That's why a human-grade reviewer pass is non-negotiable.
