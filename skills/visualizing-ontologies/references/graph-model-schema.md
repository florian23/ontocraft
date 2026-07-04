# Graph Model Schema

This is the JSON contract emitted by the extractor (`extractor.py`) and consumed
by the frontend (`assets/viewer-app.js`) — both the Codex reader and the
interactive Cytoscape.js graph render from this one model. It is the sole handoff
point between the Python side (rdflib parsing + OWL-RL reasoning) and the viewer
embedded in the generated HTML: nothing else crosses that boundary.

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
| `counts.classes` | Number of `owl:Class` nodes extracted (SKOS concepts are counted separately, not included here). |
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
| `namespace` | `"own"` if under `ownNamespace`, otherwise `"external:<prefix>"` (e.g. `"external:sosa"`), driving visual grouping/dimming. |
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

The offline viewer bundles the following pinned, minified builds under
`skills/visualizing-ontologies/assets/vendor/`. Each was fetched once from
unpkg and is committed to the repo so the generated HTML works with no
network access. To update a version, re-run the `curl` commands below with a
new version pin, re-verify with the checks in Task 2 of the implementation
plan, and update this table.

| File | Package | Version | Source URL |
|---|---|---|---|
| `dagre.min.js` | `dagre` | 0.8.5 | https://unpkg.com/dagre@0.8.5/dist/dagre.min.js |
| `cytoscape.min.js` | `cytoscape` | 3.30.2 | https://unpkg.com/cytoscape@3.30.2/dist/cytoscape.min.js |
| `cytoscape-dagre.min.js` | `cytoscape-dagre` | 2.5.0 | https://unpkg.com/cytoscape-dagre@2.5.0/cytoscape-dagre.js |
| `cytoscape-svg.min.js` | `cytoscape-svg` | 0.4.0 | https://unpkg.com/cytoscape-svg@0.4.0/cytoscape-svg.js |

Note: `cytoscape-dagre` and `cytoscape-svg` publish only an unminified
`dist`-less build on unpkg (no separate `.min.js` artifact), so the
`.min.js` filename here reflects local convention/loading order, not an
extra minification pass. All four files were verified non-empty and free of
external (`http`) `//# sourceMappingURL=` references.
