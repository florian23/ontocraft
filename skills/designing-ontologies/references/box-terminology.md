# Box Terminology — what's standard, what's contested

Standard Description-Logic convention organizes a knowledge base into three "boxes":

- **T-Box** (Terminology) — the schema: classes, properties, hierarchies, restrictions
- **A-Box** (Assertional) — the instances: individuals and their property values
- **R-Box** (Role) — property-level axioms: characteristics like transitive/symmetric, role hierarchies; often subsumed into the T-Box informally

Two newer **C-Box** usages exist and mean different things to different authors:

- **Constraint Box** — SHACL shapes treated as a separate validation layer alongside T/A/R. Useful when distinguishing inference (T-Box, open world) from enforcement (constraints, closed world).
- **Contextual Box** — provenance, time, location, confidence, validity conditions on assertions; gaining traction with RDF-Star + SHACL 1.2's `sh:reifierShape` ([Cagle 2024](https://ontologist.substack.com/p/a-box-t-box-r-box-c-box)).

When the user mentions "C-Box", clarify which sense they intend (one question, multiple choice) before modeling.

## Architectural implications

| Box | File-system convention |
|---|---|
| T-Box | `<name>-tbox.ttl` or just `<name>.ttl` if instances live elsewhere |
| A-Box | `<name>-abox.ttl` or per-tenant `instances-<id>.ttl` |
| R-Box | typically inside `<name>-tbox.ttl`; split out only when role reasoning is intricate |
| Constraint Box (SHACL sense) | `<name>-shapes.ttl` |
| Contextual Box (Cagle sense) | `<name>-context.ttl` or named graphs with reifier shapes |

Keep T-Box and A-Box separate unless there's a clear reason to mix — mixing complicates reuse and reasoning.
