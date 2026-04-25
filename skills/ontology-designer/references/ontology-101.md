# Ontology Development 101 — Quick Reference

Source: Noy, N. F., & McGuinness, D. L. (2001). *Ontology Development 101: A Guide to Creating Your First Ontology*. Stanford KSL Technical Report KSL-01-05.

The seven steps. Read this when you need a refresher on the methodology — but don't run it as a rigid script. The SKILL.md process flow is what governs the actual session.

## Three Iron Rules (the authors' framing)

1. **There is no one correct way.** Modeling alternatives are nearly always present; the right one depends on the application.
2. **Ontology development is iterative.** You will revisit every step.
3. **Concepts in the ontology should be close to objects (physical or logical) and relationships in your domain of interest.** They are most likely nouns (objects) or verbs (relationships) in sentences that describe your domain.

## Step 1 — Determine the domain and scope

Three questions to anchor the work:

- *What is the domain the ontology will cover?*
- *What is its purpose? Who will use it?* (browsing, classification, reasoning, integration, NLP grounding, ...)
- *What types of questions should it answer?* → these become the **competency questions** (see `competency-questions.md`)

Watch for: too-broad scope ("model the company"), no purpose articulated, no eventual user identified. These predict failed ontologies.

## Step 2 — Consider reusing existing ontologies

The single highest-leverage step. Before defining anything, look for:

- **Vocabulary registries**: LOV (Linked Open Vocabularies), BioPortal, prefix.cc
- **Foundational ontologies** (when integration is the goal): BFO, DOLCE, SUMO, UFO
- **Top-level vocabularies**: Dublin Core Terms, FOAF, SKOS, schema.org, PROV-O
- **Domain standards**: CIDOC CRM (cultural heritage), FIBO (finance), SOSA/SSN (sensors), SNOMED CT / OBO Foundry (biomedicine)

Reuse modes (lightest first):
- **Adopt** — use the external IRI directly
- **Align** — your class `rdfs:subClassOf` / `owl:equivalentClass` theirs
- **Extend** — subclass for your specifics
- **Import** — `owl:imports` for the whole ontology (heavyweight; consider carefully)

See `reusable-vocabularies.md` for the lookup table.

## Step 3 — Enumerate important terms

Brainstorm a flat, unstructured list. Don't worry about classes vs. properties vs. instances yet. Don't worry about overlap. The goal is coverage of the vocabulary the user actually uses to talk about the domain.

Two helpful techniques:
- Read the competency questions and underline every noun and verb
- Ask the user to narrate a typical scenario; transcribe the salient terms

Aim for breadth here; pruning happens in Step 4.

## Step 4 — Define the classes and the class hierarchy

Three approaches; mix them as needed:

- **Top-down** — start with most general concepts, then specialize. Good when the domain has clear high-level categories.
- **Bottom-up** — start with most specific concepts, then group. Good when the domain is data-driven.
- **Combined** — start with the most prominent concepts and grow up and down. Most common in practice.

Ask of every prospective subclass A of B:
- Is A *necessarily* also a B? (otherwise it's not a subclass)
- Is every instance of A also an instance of B? (subclass-of, not part-of)
- Are there meaningful instances of A that aren't worth distinguishing further? (otherwise sub-divide)

Heuristics:
- Aim for hierarchies 3–6 levels deep at the leaves; deeper is suspect
- A class with one direct subclass usually wants either another sibling or to be flattened
- If sibling classes "feel different in kind", they probably want disjointness (see P10)

## Step 5 — Define the properties of classes (slots)

For each class, ask: what are the things one would want to say about its instances? Categorize loosely:

- **Intrinsic** — properties of the thing itself (color, weight, ISBN)
- **Extrinsic** — properties relative to context (price, role, location)
- **Parts** — components (engine of a car)
- **Relations to other things** — links (author of a book, employee of a company)

A property attached to class A applies to A and all its subclasses. So attach as high in the hierarchy as is correct — no higher.

## Step 6 — Define the facets of the slots

For each property, decide:
- **Domain** — which classes can have this property? (intersection if multiple `rdfs:domain`!)
- **Range** — what values are allowed? (class for object properties, datatype for data properties)
- **Cardinality** — how many values? (`owl:minCardinality`, `owl:maxCardinality`, `owl:cardinality`, `owl:hasValue`)
- **Characteristics** — `owl:FunctionalProperty`, `owl:InverseFunctionalProperty`, `owl:SymmetricProperty`, `owl:TransitiveProperty`, `owl:ReflexiveProperty`, `owl:IrreflexiveProperty`, `owl:AsymmetricProperty`
- **Inverse** — `owl:inverseOf` if a useful navigation in both directions exists
- **Default values** — OWL itself doesn't support defaults; encode at the application layer or via SHACL

Be careful with characteristic declarations — wrong ones are critical pitfalls (P28/P29).

## Step 7 — Create instances

Three steps to add an individual:
1. Choose its class (most specific class it belongs to)
2. Mint an IRI following the project's naming convention
3. Fill in property values, respecting the facets from Step 6

**Important architectural choice:** keep T-Box (schema) and A-Box (instances) in separate files unless there's a clear reason not to. Mixing them complicates reuse and reasoning.

### Box terminology — what's standard, what's contested

Standard Description-Logic convention: **T-Box** (schema — classes, properties, hierarchies, restrictions), **A-Box** (instances — individuals and their property values), **R-Box** (property-level axioms — characteristics like transitive/symmetric, role hierarchies; often subsumed into the T-Box informally).

Two newer **C-Box** usages exist and mean different things:

- **Constraint Box** — SHACL shapes treated as a separate validation layer alongside T/A/R. Useful when distinguishing inference (T-Box, open world) from enforcement (constraints, closed world).
- **Contextual Box** — provenance, time, location, confidence, validity conditions on assertions; gaining traction with RDF-Star + SHACL 1.2's `sh:reifierShape` ([Cagle 2024](https://ontologist.substack.com/p/a-box-t-box-r-box-c-box)).

If the user mentions "C-Box", clarify which sense they intend (one question, multiple choice) before modeling.

## Common Tar-Pits — quick reference

- **Class vs. instance confusion** — "Persian cat" subclass of `Cat` (it's a kind), or instance of `Breed` (it's a specific breed)? The right answer depends on whether the application talks *about* breeds or just *uses* them. If you'll have axioms whose subject is "Persian cat", it's an instance of Breed. If you'll have axioms about *all Persian cats*, it's a subclass of Cat.
- **Property vs. attribute drift** — modeling `hasColor` as a class hierarchy of colors. Usually wrong; colors are values.
- **Single-child branches** — almost always either flatten or generalize.
- **Disjointness amnesia** — sibling classes that *should* be disjoint must say so explicitly (Open World Assumption means non-asserted things are unknown, not false).
