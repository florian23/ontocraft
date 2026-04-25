# Competency Questions

A competency question (CQ) is a question the ontology must be able to answer. CQs serve three roles simultaneously:

1. **Scope boundary** — anything outside the CQs is out of scope; resists feature creep
2. **Acceptance test** — the ontology is "done" when every CQ is answerable (typically as a SPARQL query, sometimes by inspection)
3. **Conversation tool** — drafting CQs with the user surfaces hidden requirements they didn't articulate as such

CQs originate in the **NeOn methodology** (Suárez-Figueroa, Gómez-Pérez, Fernández-López, eds., *The NeOn Methodology for Ontology Engineering*, Springer 2012) and are formalized as the **OntoLog Pattern**: each CQ should map to a SPARQL query template that the ontology must support.

## What makes a good CQ

A good CQ:

- **Names entities and relations from the domain.** Not "what is in the system?" but "which authors collaborated with X between 2010 and 2020?"
- **Is answerable.** A finite, knowable answer exists in principle from the ontology populated with realistic data.
- **Is parametric.** Variables marked `?x`, `?year`, `<author>` — so the same CQ shape covers many concrete questions.
- **Is at the right granularity.** "Tell me everything about books" is too broad; "is the title of book ?b unique?" is too narrow (it's a constraint, not a question).
- **Implies the vocabulary it needs.** If you can't underline the nouns and verbs to extract candidate classes/properties, the CQ is too vague.

## What makes a bad CQ — anti-patterns

- **Constraint masquerading as a question.** "Are all books assigned to an author?" — that's a SHACL shape, not a CQ. Move it to constraints.
- **Implementation question.** "How fast can the ontology answer X?" — performance, not competency.
- **Yes/no questions with no entity load.** "Does the ontology support multilingual labels?" — meta-question; about the ontology, not askable of it.
- **Open-ended exploration.** "What can we learn about X?" — not a question with an answer, more a research goal.
- **Single-instance lookups.** "What is Marie Curie's nationality?" — fine as a *test instance* of a parametric CQ, but the CQ itself should be "what is the nationality of person ?p?"

## Pattern Templates

Most CQs fit one of these patterns. Use them as scaffolding when eliciting from the user:

| Pattern | Template | Example |
|---|---|---|
| Lookup | "What is the ?attribute of ?entity?" | "What is the ISBN of book ?b?" |
| Filter | "Which ?type satisfy ?condition?" | "Which authors were active before 1900?" |
| Aggregation | "How many ?type related to ?entity?" | "How many books did author ?a publish?" |
| Path / Navigation | "What ?type is connected to ?entity via ?relation?" | "What organizations did person ?p work for?" |
| Classification | "Is ?instance a ?class?" | "Is dataset ?d a personal-data dataset?" |
| Comparison | "Which ?type has the most/least ?attribute?" | "Which publisher has published most books in genre ?g?" |
| Temporal | "What ?type happened in ?period / before X / after Y?" | "Which collaborations started after 2015?" |
| Provenance | "Who created / when was created / how was created ?entity?" | "Who annotated dataset ?d, and when?" |

## Number and Scope

A useful working range is **8–20 CQs per ontology of moderate scope**.

- Fewer than 6: probably too coarse; the CQs aren't pinning down enough requirements
- More than 25: scope is probably too large — consider decomposition into sub-ontologies

## Working with the User

Eliciting CQs is half-art. Two reliable techniques:

1. **Scenario narration.** Ask the user to describe a typical workflow: "Walk me through what you do on a Monday morning when you sit down with this data." Transcribe; convert each *question they implicitly ask of the data* into a CQ.
2. **Reverse-from-output.** Show them sample reports, screens, or dashboards (real or mocked) and ask "what does the system have to know to produce this?" Each datum on the screen implies one or more CQs.

Pushback from the user that "I'm not sure what questions to ask" usually means they need scenario narration, not more abstract questions.

## CQ → SPARQL Roundtrip

For each CQ, the artifact should support a SPARQL query that returns the answer when the ontology is populated with realistic data. The reviewer agent uses this as Lens 5 (CQ Coverage). When you (the designer) walk through the CQs at the end of the loop, sketch the SPARQL — even informally — for each one.

A CQ that requires more than a half-page SPARQL query, or requires UNIONs over many disjoint patterns, is a signal that the model is *misshaped for the question* even if technically capable. Flag such CQs for re-modeling, not just re-querying.

## Klassifikations-Marker (TDD-Erweiterung)

Eine CQ ist **klassifikations-relevant** (✅), wenn ihre Beantwortung erfordert,
dass ein Reasoner Instanzen anhand ihrer Eigenschaften in eine Klasse einsortiert,
ohne dass dieser Klassen-Bezug direkt im Datensatz steht.

### Marker-Beispiele

| CQ | Marker | Begründung |
|---|---|---|
| Welche Pizzen sind vegetarisch? | ✅ | Reasoner muss aus Toppings inferieren |
| Welche Rezepte sind glutenfrei? | ✅ | Inferenz aus Zutat→Allergen-Beziehung |
| Liste alle Pizzen mit Topping X | ❌ | Reines SPARQL-Lookup |
| Liste alle Allergene | ❌ | Direktes SKOS-Lookup |
| Welche Mitarbeiter sind Cloud-Experten? | ✅ | Inferenz aus Skill-Hierarchie + Level |
| Welche Bücher gehören zur Foundation-Reihe? | ❌ | Direkte Property `:partOfSeries` |

### Faustregel

Wenn die Antwort durch **Hinschauen auf den Datensatz** kommt → ❌.
Wenn die Antwort durch **Schlussfolgern aus dem Datensatz + dem TBox-Schema** kommt → ✅.

Markierte CQs werden in `planning-ontologies` zu `[RGR]`-Tasks pro Klasse;
nicht-markierte CQs deckt der Reviewer-Agent in der CQ-Coverage-Lens ab
(unverändert gegenüber v0.3).
