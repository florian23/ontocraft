# Graph Model Schema

This is the JSON contract emitted by the extractor (`extract.py`, Task 2+) and
consumed by the renderer/frontend (later tasks). It is the sole handoff point
between the Python side (rdflib parsing + OWL-RL reasoning) and the
Cytoscape.js viewer embedded in the generated HTML: nothing else crosses that
boundary.

## Shape

```json
{
  "meta": {"source": "mini-tbox.ttl", "reasoned": true, "flavors": ["owl","skos","shacl"],
    "prefixes": {"": "http://ex.org/onto#"}, "ownNamespace": "http://ex.org/onto#",
    "counts": {"classes": 3, "objectProps": 1, "datatypeProps": 1, "axioms": 12, "maxDepth": 2, "orphans": 0}},
  "nodes": [{"id": "...#Pizza", "curie": ":Pizza", "label": {"en": "Pizza"}, "kind": "class",
    "namespace": "own", "defined": false, "primitive": true, "deprecated": false,
    "comment": "...", "hasShape": false, "cqs": [], "findings": []}],
  "edges": [{"source": "...", "target": "...", "kind": "subClassOf", "inferred": false}]
}
```

## `meta`

| Field | Meaning |
|---|---|
| `source` | Basename of the primary `.ttl` file that was extracted. |
| `reasoned` | Whether OWL-RL inference was run before extraction (`--no-reason` disables it). |
| `flavors` | Which ontology dialects were detected in the graph (`owl`, `skos`, `shacl`), driving which panels/legends the frontend shows. |
| `prefixes` | The prefix → namespace-IRI map declared in the source Turtle, used to render CURIEs and populate the legend. |
| `ownNamespace` | The namespace IRI treated as "this ontology's own" (vs. imported/reused vocabulary), used to color/group nodes. |
| `counts.classes` | Total number of OWL classes / SKOS concepts extracted. |
| `counts.objectProps` | Total number of object properties extracted. |
| `counts.datatypeProps` | Total number of datatype properties extracted. |
| `counts.axioms` | Total number of axioms (edges + node-level assertions) extracted, shown in vital-stats. |
| `counts.maxDepth` | Deepest `subClassOf` chain found, used to size the tree navigator. |
| `counts.orphans` | Count of classes with no super/sub-class relationship, surfaced as a quality signal. |

## `nodes[]`

| Field | Meaning |
|---|---|
| `id` | Full IRI of the entity; the stable identifier used for edge endpoints and cross-references. |
| `curie` | Prefixed-name rendering of `id` (e.g. `:Pizza`) for compact display. |
| `label` | Map of language tag → `rdfs:label`/`skos:prefLabel` text, so the frontend can pick a locale. |
| `kind` | Node type; one of `class`, `concept`, `datatypeProperty` (see Node kinds below). |
| `namespace` | `"own"` if under `ownNamespace`, otherwise `"imported"`, driving visual grouping/dimming. |
| `defined` | Whether the node is a fully-defined class (`owl:equivalentClass`-style necessary-and-sufficient conditions) vs. merely asserted. |
| `primitive` | Whether the node is a primitive (necessary-only) class, the OWL-modeling counterpart to `defined`. |
| `deprecated` | Whether the node is marked `owl:deprecated true` / analogous deprecation flag, for muted/struck-through rendering. |
| `comment` | The `rdfs:comment`/`skos:definition` text shown in the axiom detail panel. |
| `hasShape` | Whether a SHACL `NodeShape` targets this class, toggling the SHACL badge/overlay. |
| `cqs` | List of competency questions (from the paired `design.md`) that this node answers, populating the CQ-coverage overlay. |
| `findings` | List of reviewer findings (from the paired `review.md`) attached to this node, populating the reviewer-findings overlay. |

### Node `kind` values

- `class` — an OWL class.
- `concept` — a SKOS concept.
- `datatypeProperty` — an OWL datatype property (rendered as a node so its axioms/domain/range are inspectable, unlike object properties which render as edges).

## `edges[]`

| Field | Meaning |
|---|---|
| `source` | IRI of the edge's origin node (must match a `nodes[].id`). |
| `target` | IRI of the edge's destination node (must match a `nodes[].id`). |
| `kind` | Edge type; one of `subClassOf`, `restriction`, `disjointWith`, `equivalentClass`, `objectProperty`, `broader`, `attribute` (see Edge kinds below). |
| `inferred` | Whether the edge was only derivable after OWL-RL reasoning (vs. directly asserted in the source Turtle), driving the asserted-vs-inferred visual distinction (e.g. dashed vs. solid). |

### Edge `kind` values

- `subClassOf` — direct or inferred `rdfs:subClassOf` relationship; backbone of the tree navigator.
- `restriction` — an anonymous `owl:Restriction` (existential/universal/cardinality) attached to a class.
- `disjointWith` — `owl:disjointWith` assertion between two classes.
- `equivalentClass` — `owl:equivalentClass` assertion between two classes.
- `objectProperty` — an asserted object-property triple between two individuals/classes, rendered as a labeled relationship edge.
- `broader` — SKOS `skos:broader`/`skos:narrower` concept hierarchy edge.
- `attribute` — a datatype-property edge connecting a class/individual to its `datatypeProperty` node.

These exact strings (`meta`/`nodes`/`edges` keys, and the `kind` enums above)
are the contract between the extractor and the renderer/frontend — changing
them is a breaking change to both sides.

## Vendored assets

<!-- Filled in Task 2: exact pinned versions/checksums of Cytoscape.js and any
     other frontend libraries vendored into the generated HTML, once the
     renderer selects and bundles them. -->
