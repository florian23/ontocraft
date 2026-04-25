# Reusable Vocabularies — Lookup Table

When you reach for a class or property, check here first. *Reuse-before-coining* is the single highest-leverage move in ontology design — every adopted IRI is a connection to the wider linked-data graph; every coined IRI is debt.

For domain coverage beyond this table, query **LOV (Linked Open Vocabularies)** at <https://lov.linkeddata.es> via `scripts/lov_search.py`.

## Foundational / Cross-Cutting

| Prefix | Namespace | Use for | Notes |
|---|---|---|---|
| `rdf` | `http://www.w3.org/1999/02/22-rdf-syntax-ns#` | Core RDF (`rdf:type`, `rdf:Property`, RDF lists) | Always loaded |
| `rdfs` | `http://www.w3.org/2000/01/rdf-schema#` | Class/subclass hierarchy, label, comment, domain, range | Always loaded |
| `owl` | `http://www.w3.org/2002/07/owl#` | OWL classes, properties, restrictions, axioms | Use OWL 2 |
| `xsd` | `http://www.w3.org/2001/XMLSchema#` | Data types (string, integer, dateTime, decimal, ...) | Don't redefine — see P23 |
| `dcterms` | `http://purl.org/dc/terms/` | Title, creator, description, license, date, language, identifier, source | The default for metadata |
| `dc` | `http://purl.org/dc/elements/1.1/` | Older Dublin Core 11 properties | Prefer `dcterms`; `dc` is legacy |
| `prov` | `http://www.w3.org/ns/prov#` | Provenance: who/what/when generated, derived, used | W3C Recommendation; pair with `dcterms` |
| `skos` | `http://www.w3.org/2004/02/skos/core#` | Concept schemes, broader/narrower, prefLabel/altLabel | For thesauri, code lists, taxonomies |
| `foaf` | `http://xmlns.com/foaf/0.1/` | People, organizations, accounts, social relations | Light, widely understood |
| `schema` | `https://schema.org/` | Web-publishing-flavored vocabulary; covers products, events, places, persons, creative works | Pragmatic, search-engine-blessed |
| `void` | `http://rdfs.org/ns/void#` | Dataset metadata (Vocabulary of Interlinked Datasets) | For describing the dataset itself |
| `dcat` | `http://www.w3.org/ns/dcat#` | Data catalog metadata | W3C; used by data portals |

## Time, Space, Sensors

| Prefix | Namespace | Use for | Notes |
|---|---|---|---|
| `time` | `http://www.w3.org/2006/time#` | Instants, intervals, durations, temporal relations | OWL-Time; W3C Recommendation |
| `geo` | `http://www.w3.org/2003/01/geo/wgs84_pos#` | Lat/long point coordinates (WGS84) | Light, ubiquitous |
| `geosparql` | `http://www.opengis.net/ont/geosparql#` | Full geospatial: features, geometries, topology | OGC standard |
| `sosa` | `http://www.w3.org/ns/sosa/` | Sensors, observations, samples, actuators | Lightweight subset of SSN |
| `ssn` | `http://www.w3.org/ns/ssn/` | Full Semantic Sensor Network ontology | Full, heavyweight |

## Domains

### Cultural Heritage
- **CIDOC CRM** (`http://www.cidoc-crm.org/cidoc-crm/`) — museums, archives, history events, the de-facto standard

### Biomedicine
- **OBO Foundry** (<https://obofoundry.org/>) — coordinated biomedical ontologies (GO, ChEBI, HPO, ...)
- **SNOMED CT** — clinical terminology (license required)
- **BioTop** — top-level for biomedical ontologies
- **BFO** (`http://purl.obolibrary.org/obo/bfo.owl`) — Basic Formal Ontology, used as upper-level by OBO

### Finance
- **FIBO** (Financial Industry Business Ontology) — `https://spec.edmcouncil.org/fibo/`

### Industry / Manufacturing
- **schema.org** has decent product coverage
- **GoodRelations** (now folded into schema.org) for product offerings
- **IEC 62264** / ISA-95 — for production hierarchies (less common in pure ontology form)

### Bibliography / Publishing
- **BIBO** (Bibliographic Ontology) — `http://purl.org/ontology/bibo/`
- **FRBR / FRBRoo** — entity-relationship model for bibliographic records
- **FaBiO / SPAR** — semantic publishing ontologies

### Government / Public Data
- **ORG** (`http://www.w3.org/ns/org#`) — organizations
- **REG-ORG** — registered organizations (companies, NGOs)
- **DCAT-AP** — DCAT application profile for European public-sector data

### Foundational Ontologies (when alignment to a top-level matters)
- **BFO** — Basic Formal Ontology (most widely used, especially in biomedicine)
- **DOLCE** — Descriptive Ontology for Linguistic and Cognitive Engineering
- **SUMO** — Suggested Upper Merged Ontology
- **UFO** — Unified Foundational Ontology (popular in conceptual modeling)

## Reuse Modes — Decision Cheat-Sheet

| Mode | When | Cost |
|---|---|---|
| **Adopt** the external IRI directly | The external term means exactly what you mean | None |
| **Align** with `rdfs:subClassOf` or `owl:equivalentClass` | Your concept is a specialization or co-extensive | Single axiom |
| **Extend** as subclass | You need additional restrictions/properties on top | A few axioms in your namespace |
| **Import** the whole ontology with `owl:imports` | You depend on many of its terms and want closure | The full ontology is loaded by reasoners |

Default to the lightest mode that holds. **Don't `owl:imports` something just to use one class** — adopt the IRI alone.

## Anti-Patterns

- **Forced fit.** Don't `foaf:Person` for a legal entity, `schema:Event` for a database transaction. Wrong reuse is worse than a new term.
- **Vocabulary salad.** Mixing FOAF + schema.org + your own + DBpedia for the same concept type. Pick one per concept and align.
- **Namespace hijacking.** Asserting new axioms about external IRIs without `owl:imports` (OOPS P40). It looks like you've extended the vocabulary; you've actually created an inconsistency between local and global semantics.
- **Outdated vocabularies.** Some old vocabularies (DCAT v1, early FOAF properties) have been superseded. Check the vocabulary's homepage for current recommendations.

## Lookup Workflow

1. Check this table first
2. If nothing fits exactly, run `scripts/lov_search.py <term>`
3. Check prefix.cc (`https://prefix.cc/<prefix>`) to confirm canonical namespace
4. Dereference the candidate IRI in a browser — if you get useful HTML/RDF docs, the vocabulary is live and reusable; if you get 404, treat with caution (OOPS P37)
