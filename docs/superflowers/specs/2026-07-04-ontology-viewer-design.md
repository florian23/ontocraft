# Design-Spec: `visualizing-ontologies` — lokaler Ontologie-Viewer

- **Datum:** 2026-07-04
- **Slug:** `ontology-viewer`
- **Status:** Entwurf → Review
- **Feature-Typ:** Neuer 4. Skill im ontocraft-Plugin (Tooling-Feature, kein Ontologie-Artefakt)
- **Autor der Idee:** florian23 · **Entwurf:** Brainstorming-Session

---

## 1. Zusammenfassung

Ein neuer ontocraft-Skill `visualizing-ontologies`, der aus einer `.ttl`-Ontologie **eine einzige, offline lauffähige HTML-Datei** erzeugt. Die Datei zeigt ein interaktives **Split-Dashboard** (Graph-Bühne · Baum-Navigator · Detail-Panel), das Ontologie-Designern hilft zu *verstehen, wie ihre Ontologie aussieht* — Struktur, Relationen, Restriktionen, erschlossene Axiome, und (ontocraft-nativ) CQ-Abdeckung sowie Reviewer-Befunde.

**Kernprinzip:** leichtgewichtiger Stack (keine neuen Python-Deps, keine npm/Node-Build, kein laufender Server), maximales Feature-Set („Begeisterungsstufe"), alles in einer doppelklickbaren Datei.

## 2. Problem & Motivation

`.ttl`-Turtle ist für Menschen schwer im Kopf zu einem Gesamtbild zusammenzusetzen: subClassOf-Hierarchie, Object-Property-Verknüpfungen, Restriktionen und erschlossene Subsumptionen sind über die Textdatei verstreut. ontocraft produziert validierte Artefakte, bietet aber bisher **kein visuelles Verständniswerkzeug**. Dieser Skill schließt die Lücke zwischen „validiert korrekt" und „ich sehe und verstehe die Form".

## 3. Ziele & Nicht-Ziele

**Ziele**
- G1: Aus einer (oder mehreren zusammengehörigen) `.ttl` eine self-contained HTML erzeugen — offline, kein externer Request.
- G2: Die logische Struktur *originalgetreu* darstellen (Restriktionen, Disjunktheit, Äquivalenz, asserted vs. inferred) — „what you see is what you meant".
- G3: Überladung bei wachsenden Ontologien beherrschbar halten (Fokus, Filter, Collapse, Mini-Map).
- G4: ontocraft-Artefakte anzapfen: CQ-Coverage aus `design.md`, Reviewer-Findings aus `review.md`.
- G5: Ohne neue Python-Runtime-Deps auskommen — **identische Pins** (`rdflib`/`owlrl`) wie das übrige Tooling. Der Skill bringt seinen **eigenen** `run.py`-Wrapper und ein eigenes, isoliertes `.venv` mit (analog jedem Skill; `run.py` ist verzeichnis-gescoped und bootstrappt nur sein eigenes `.venv`) — kein neues Paket, aber auch **kein** geteiltes venv mit `implementing-ontologies`.

**Nicht-Ziele (YAGNI)**
- Kein Ontologie-*Editor* (nur Lesen/Visualisieren).
- Kein 3D (OntoTrek-Stil), keine Server-/Cloud-Deployment-Variante.
- Keine automatisierte Browser-UI-Testautomatisierung (Headless-Snapshot der HTML-Struktur genügt).
- Keine vollständige DL-Reasoning-Abdeckung über OWL-RL hinaus (dokumentierte Profil-Lücke, siehe R3).
- Keine Live-Reload-Server-Variante (bewusst verworfen zugunsten single-file).

## 4. Marktkontext (Kurz-Recherche)

| Tool | Stärke | Schwäche |
|---|---|---|
| **WebVOWL** | VOWL-Notation (Standard-Sprache), Info-Panel, Filter, Export | Überladung bei Größe, Label-Überlappung, Knoten-Duplikate |
| **OntoGraf** (Protégé) | asserted vs. inferred, mehrere Layouts | steile Lernkurve, Protégé-gebunden |
| **OntView** (2025) | originalgetreue Bedeutungsdarstellung | fokussiert, jung |

**Erwartungen von Designern**, die wir übernehmen: VOWL-Wiedererkennbarkeit, Detail-Panel, Suche, Filter, asserted/inferred, Export. **Universelles Problem** = visuelle Überladung → unser Pflicht-Differenzierer (G3). **Unser Vorsprung** (kein Tool hat `design.md`/`review.md`): CQ- und Reviewer-Overlays.

## 5. Architektur-Charakteristika (die relevanten)

| # | Charakteristik | Messbares Ziel (Fitness) |
|---|---|---|
| AC1 | **Portabilität / Offline-first** | HTML öffnet via `file://` ohne *einen einzigen* Netzwerk-Request; keine `http(s)://`-Referenzen im Output. |
| AC2 | **Leichter Footprint** | Keine neuen `pip`-Deps; gevendorte JS-Assets gesamt < ~2,5 MB; Generierung < 5 s für eine ~100-Klassen-Ontologie. |
| AC3 | **Originaltreue / Korrektheit** | Restriktion/Disjunktheit/Äquivalenz/inferred werden korrekt und visuell unterscheidbar gerendert; kein asserted↔inferred-Vertauschen. |
| AC4 | **Verständlichkeit** | Große Graphen bleiben nutzbar (Filter/Fokus/Collapse/Mini-Map); Default-Ansicht überladet nicht. |
| AC5 | **Robustheit** | Fehlende `design.md`/`review.md` → Overlays still ausgeblendet; unparsebare `.ttl` → klare Fehlermeldung, kein halber Output. |

## 6. Lösungsarchitektur

### 6.1 Pipeline (Datenfluss)

```
.ttl (+ Imports)
   → [1] rdflib parse → merged Graph
   → [2] owlrl OWL-RL Reasoner → inferred triples (Diff gegen asserted)
   → [3] Extractor → Graph-Modell (Nodes/Edges/Metadata) als Python-Dict
   → [4] Overlay-Loader → CQ-Map (aus design.md), Findings-Map (aus review.md)
   → [5] Renderer → JSON in HTML-Template einbetten (inline Cytoscape.js + dagre)
   → viewer.html  (eine Datei, offline)
```

### 6.2 Komponenten (isoliert, je eine klare Aufgabe)

| Komponente | Aufgabe | Ein-/Ausgabe |
|---|---|---|
| `viz.py` (CLI-Orchestrator) | Argumente parsen, Pipeline steuern, Datei schreiben | `.ttl`-Pfad(e), Flags → `viewer.html` |
| `extractor.py` | rdflib-Graph → Graph-Modell (Klassen, Properties, Restriktionen, SKOS, SHACL-Marker) | `rdflib.Graph` → `dict` |
| `reasoner.py` | owlrl laufen lassen, inferred-Diff berechnen | `Graph` → Menge inferred Triples |
| `overlays.py` | `design.md`-CQ-Tabelle + `review.md`-Findings parsen, auf Terme mappen | Markdown → Maps |
| `render.py` | Graph-Modell-JSON in Template einsetzen | `dict` + Template → HTML-String |
| `assets/viewer-template.html` | UI-Gerüst + inline App-JS/CSS | statisch |
| `assets/vendor/` | gevendorte `cytoscape.min.js`, `cytoscape-dagre.min.js`, `dagre.min.js` | statisch, offline |

Jede Komponente ist einzeln testbar: `extractor` gegen Goldstandard-`.ttl`, `overlays` gegen Markdown-Fixtures, `render` als Snapshot.

### 6.3 Semantischer Abbildungs-Vertrag (RDF → Visual)

| RDF-Konstrukt | Visuelles Element |
|---|---|
| `owl:Class` | Knoten (Kreis); Farbe nach Namespace (eigen/importiert) |
| `rdfs:subClassOf` | gerichtete Kante (Hierarchie); im `dagre`-Layout vertikal |
| Object Property (`domain`/`range`) | benannte Kante zwischen Klassen |
| `owl:Restriction` (`someValuesFrom`/`allValuesFrom`) | gestrichelte Kante mit Quantor-Label (`∃`/`∀`) |
| Datatype Property | gelbes „Attribut"-Element am Klassenknoten |
| `owl:disjointWith` | rot gestrichelter Disjunktheits-Marker |
| `owl:equivalentClass` | Äquivalenz-Kante; Klasse als *defined* markiert |
| erschlossene (nur inferred) Subsumption | eigener, distinkter (heller/gestrichelter) Stil |
| `skos:Concept` / `skos:broader` | Konzept-Knoten / Hierarchie-Kante (Flavor SKOS) |
| `sh:NodeShape` → `sh:targetClass` | Marker „hat Shape" am Zielklassen-Knoten; Constraints im Detail-Panel |

### 6.4 CLI-Schnittstelle

```bash
python skills/visualizing-ontologies/scripts/run.py viz.py <onto.ttl> [<import.ttl> ...] \
  [--out docs/ontocraft/viz/<date>-<slug>-viewer.html] \
  [--slug <slug>] [--no-reason] [--open]
```

- `--no-reason`: OWL-RL-Schritt überspringen (schnellerer, rein asserted Output).
- `--open`: Datei nach Erzeugung im Standardbrowser öffnen.
- Auto-Discovery des `<slug>`: (1) explizites `--slug` gewinnt; sonst (2) aus dem `.ttl`-Dateinamen abgeleitet (Basisname ohne `-tbox`/`.ttl`); damit wird in `docs/ontocraft/{design,review}/` nach `*-<slug>-design.md`/`*-<slug>-review.md` gesucht. Genau ein Treffer → Overlay gespeist; kein/mehrdeutiger Treffer → Overlay still aus (kein Fehler).

### 6.5 Abhängigkeiten

- **Python:** keine neuen Pakete — der skill-eigene `requirements.txt` pinnt `rdflib==7.1.4` und `owlrl==7.1.4` identisch zum übrigen Tooling; sie werden ins skill-eigene `.venv` gebootstrappt (nicht das von `implementing-ontologies` mitbenutzt). SHACL-Shapes werden über `rdflib`-Tripel gelesen (kein `pyshacl`-Lauf nötig, daher hier nicht gepinnt).
- **JS (gevendort, offline):** `cytoscape`, `cytoscape-dagre`, `dagre` als committete Minified-Files unter `assets/vendor/` — **kein npm, kein Build**. Versionen gepinnt und dokumentiert.

### 6.6 Feature-Set (Zusammenfassung)

Navigation: Live-Suche · Layout-Umschalter (Force / Hierarchie-`dagre` / Concentric) · Neighborhood-Fokus & Hop-Expand · „Pfad erklären".
Semantische Tiefe: Restriktionskanten · Detail-Panel (Axiome, `@de`/`@en`-Labels, Kommentar, defined/primitive-Badge) · Namespace-Farben + Legende · flavor-aware (OWL/SKOS/SHACL) · Vital-Stats.
Erwartungs-Features: VOWL-Stil-Modus · asserted vs. inferred · Filter-Panel · Disjunktheit/Äquivalenz.
Politur: Dark/Light · PNG/SVG-Export · Mini-Map.
ontocraft-nativ: CQ-Coverage-Overlay · Reviewer-Findings-Overlay.

## 7. Akzeptanzkriterien (BDD)

```gherkin
Feature: Ontologie-Viewer erzeugen

  Scenario: Self-contained HTML aus einer TBox
    Given eine gültige Datei "pizza.ttl"
    When ich "viz.py pizza.ttl" ausführe
    Then wird eine einzelne HTML-Datei erzeugt
    And die Datei enthält keine "http://"- oder "https://"-Ressourcen-Referenz
    And das Öffnen via file:// löst keinen Netzwerk-Request aus

  Scenario: Restriktionen werden als eigene Kanten dargestellt
    Given "pizza.ttl" mit "Pizza ⊑ hasTopping some PizzaTopping"
    When der Viewer erzeugt wird
    Then existiert eine gestrichelte Kante von "Pizza" zu "PizzaTopping"
    And ihr Label enthält den Existenzquantor "∃"

  Scenario: Disjunktheit und Äquivalenz visuell distinkt rendern
    Given "pizza.ttl" mit "VegetarianPizza owl:equivalentClass ..." und "Pizza owl:disjointWith Country"
    When der Viewer erzeugt wird
    Then trägt "VegetarianPizza" das defined-class-Badge und eine Äquivalenz-Darstellung
    And zwischen "Pizza" und "Country" existiert ein distinkter Disjunktheits-Marker
    And Disjunktheit, Äquivalenz, Restriktion und inferred sind vier unterscheidbare Stile

  Scenario: Große Ontologie startet nicht im Force-Chaos
    Given eine Ontologie mit mehr als 300 Klassen
    When der Viewer erzeugt wird
    Then startet die Ansicht gefiltert/hierarchisch statt im ungefilterten Force-Layout
    And es wird ein Hinweis auf die Knotenzahl angezeigt

  Scenario: Neighborhood-Fokus reduziert die sichtbare Menge
    Given ein erzeugter Viewer mit vielen Knoten
    When ich einen Knoten fokussiere
    Then werden nur er und seine direkten Nachbarn angezeigt
    And ein Hop-Expand blendet die nächste Nachbarschaftsebene ein

  Scenario: Asserted vs. inferred unterscheiden
    Given "pizza.ttl" mit einer nur vom OWL-RL-Reasoner erschlossenen Subsumption
    When der Viewer mit aktivem Reasoning erzeugt wird
    Then wird die erschlossene Kante in einem visuell distinkten Stil markiert
    And eine behauptete Kante wird nicht als inferred markiert

  Scenario: Reasoning abschaltbar
    Given "pizza.ttl"
    When ich "viz.py pizza.ttl --no-reason" ausführe
    Then enthält der Output keine inferred-Kanten

  Scenario: CQ-Overlay bei vorhandener design.md
    Given "pizza-tbox.ttl" und eine paarige "design.md" mit einer CQ zu "VegetarianPizza"
    When der Viewer erzeugt wird
    Then zeigt das Detail-Panel von "VegetarianPizza" die abgedeckte CQ
    And das CQ-Overlay ist einschaltbar

  Scenario: Reviewer-Overlay bei vorhandener review.md
    Given eine paarige "review.md" mit einem OOPS-Befund zu "Pizza"
    When der Viewer erzeugt wird
    Then trägt der Knoten "Pizza" einen Reviewer-Warnungsmarker

  Scenario: Graceful Degradation ohne Begleitdokumente
    Given "onto.ttl" ohne paarige design.md/review.md
    When der Viewer erzeugt wird
    Then werden CQ- und Reviewer-Overlay ausgeblendet
    And es tritt kein Fehler auf

  Scenario: SKOS-Flavor
    Given "iso3166-countries.ttl" mit skos:Concept und skos:broader
    When der Viewer erzeugt wird
    Then werden Konzepte als Knoten und skos:broader als Hierarchie-Kanten dargestellt

  Scenario: Ungültiges Turtle
    Given eine syntaktisch defekte "broken.ttl"
    When ich "viz.py broken.ttl" ausführe
    Then bricht das Skript mit klarer Fehlermeldung ab
    And es wird keine unvollständige HTML-Datei geschrieben
```

## 8. Fehlerbehandlung & Edge Cases

- Parse-Fehler → Exit ≠ 0, präzise Meldung (Zeile/Grund), **kein** Teil-Output (AC5).
- Leere Ontologie / nur Prefixes → Hinweis statt leerem Graphen.
- Sehr großer Graph (> N Knoten, Default z.B. 300) → Warnung + Start in gefilterter/hierarchischer Ansicht statt Force-Chaos (AC4).
- `owlrl`-Timeout/Fehler → Fallback auf rein asserted Output + Warnung (statt Abbruch).
- Overlay-Markdown im unerwarteten Format → Overlay still deaktivieren, Warnung ins stderr (nicht in HTML).

## 9. Risiken

| # | Risiko | Mitigation |
|---|---|---|
| R1 | Überladung/Performance bei großen Ontologien | Fokus/Filter/Collapse/Mini-Map; Knoten-Cap-Warnung; hierarchischer Default bei Größe |
| R2 | CQ→Klasse-Mapping ist heuristisch → Fehlzuordnung | Nur bei expliziter Term-Referenz mappen; „nicht zugeordnete CQs" separat listen; konservativ |
| R3 | OWL-RL-Unvollständigkeit (DL jenseits OWL-RL, z.B. komplementbasierte `VegetarianPizza`) | inferred-Kanten als „OWL-RL inferred" labeln; Profil-Lücke dokumentieren (analog bestehendem `run_tests.py`-`[INFO]`); optionaler `robot`-Hook = out of scope |
| R4 | Gevendorte JS veralten / Sicherheits-CVEs | Versionen pinnen + dokumentieren; offline-Nutzung senkt Angriffsfläche; Update-Notiz in CONTRIBUTING |

## 10. Teststrategie

- **Unit (pytest):** `extractor` gegen Goldstandards (`pizza.ttl`, `sosa.ttl`, `iso3166-countries.ttl`) → erwartete Node/Edge-Zahlen, inferred-Erkennung, SKOS-Handling. `overlays` gegen Markdown-Fixtures.
- **Snapshot/Contract:** generierte HTML → Assertions: „self-contained" (kein `http(s)://`-Ressourcen-Ref), eingebettetes JSON vorhanden, wohlgeformt, **und** Output-Größe innerhalb AC2-Budget (Bundle < ~2,5 MB). Generierungszeit (AC2: < 5 s für ~100 Klassen) als Smoke-Timing über einen Goldstandard geprüft; verfehlt sie das Budget → Warnung statt hartem Fail (Design-Ziel, nicht Blocker).
- **Läuft durch denselben `run.py`-Wrapper** wie das übrige Tooling (`python scripts/run.py -m pytest ...`).
- **Interaktive UI:** BDD-Szenarien (Abschnitt 7) als dokumentierte manuelle Abnahme; keine Headless-Browser-Automatisierung (Nicht-Ziel).

## 11. Integration in ontocraft

- **Neuer Skill-Ordner:** `skills/visualizing-ontologies/` mit `SKILL.md` (+ `<HARD-GATE>` one-question-per-turn analog den anderen Skills), `references/`, `scripts/` (eigener `run.py`-Wrapper + `requirements.txt`, gepinnt identisch), `assets/`.
- **Kettenanschluss:** `implementing-ontologies` bietet **nach** bestandenen drei Gates optional an, den Viewer zu erzeugen (ein Angebot, kein Zwang; ändert die bestehende Gate-Disziplin nicht).
- **Standalone:** direkt auf jede `.ttl` anwendbar, unabhängig von der Kette.
- **Output-Pfad-Konvention (v0.5-konform):** `docs/ontocraft/viz/<YYYY-MM-DD>-<feature-slug>-viewer.html`; `<slug>` wird von Design/Plan/Review geerbt → Quadrupel paart per Präfix.
- **Plugin-Metadaten:** `version` in `.claude-plugin/plugin.json` **und** `marketplace.json` synchron erhöhen (minor: neue Skill-Fähigkeit). Description um den 4. Skill ergänzen.
- **CLAUDE.md:** neuen Skill + `docs/ontocraft/viz/`-Konvention + gevendorte-JS-Hinweis ergänzen.
- **`.gitignore`:** `.superflowers/` ergänzen (Brainstorm-Mockups).

## 12. Offene Entscheidungen (Decision Log)

| Entscheidung | Gewählt | Begründung |
|---|---|---|
| Hero-Ansicht | C · Split-Dashboard | kombiniert Wow-Graph + Tiefe (Axiome/Labels/Restriktionen) |
| Stack | Self-contained HTML via Python-Skript | leichtgewichtig, offline, ontocraft-Ethos |
| Graph-Engine | Cytoscape.js (+ dagre) | Best-in-Class für Ontologie-Graphen, Compound-Nodes, Hierarchie-Layout |
| Erwartungs-Features | alle vier (VOWL, inferred, Filter, Disjunktheit) | Standard-Erwartung, single-file-leicht |
| Overlays | CQ + Reviewer fest dabei | einzigartiger ontocraft-Vorsprung |
| Lieferform | neuer 4. Skill (nicht Skript-Anhängsel) | eigenständig triggerbar + Kettenanschluss |

## 13. Bewusst nicht durchlaufene Framework-Artefakte (für den Reviewer)

- **Constraint-Repo / `constraints/`**: existiert im Projekt nicht → Constraint-Selection entfällt (dokumentierte Auto-Skip-Bedingung).
- **`context-map.md` (Bounded Context)**: Single-Domain-Tooling → Auto-Skip.
- **Separate `architecture.md` / `quality-scenarios.md` / `risk-assessment.md` / `.feature`-Dateien**: für ein einzelnes Self-contained-Artefakt zusammengeführt in die Abschnitte 5, 7, 9, 10 dieser Spec. Kein Hinweis auf fehlende Abdeckung — die Inhalte sind vorhanden, nur nicht in separate Dateien fragmentiert.
- **UX-Prozess**: durch Visual-Companion-Wireframes (Hero-Auswahl + vollständiges Viewer-Mockup) abgedeckt.

## 14. Referenzen

- WebVOWL / VOWL-Notation — <https://www.semantic-web-journal.net/system/files/swj1114.pdf>
- OntView (2025), „What you See is What you Meant" — <https://arxiv.org/html/2507.13759v1>
- Feature-Analyse Ontologie-Visualisierung — ResearchGate 342604911
- Cytoscape.js — <https://js.cytoscape.org>
- Bestehende ontocraft-Konventionen — `CLAUDE.md`, `skills/implementing-ontologies/SKILL.md`
