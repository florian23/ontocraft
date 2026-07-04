(function () {
  const M = window.__ONTO__ || {nodes: [], edges: [], meta: {counts: {}}};

  // Declared up front (not just before use) so showDetail — referenced by the
  // graph tap handler and defined below — never hits a temporal-dead-zone
  // access on these `let` bindings.
  let overlayCQ = true, overlayFind = true;

  // ---- shared helpers ----
  function esc(s){return (s==null?'':String(s)).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
  const NODE_BY_ID = Object.fromEntries(M.nodes.map(n => [n.id, n]));
  const local = (iri) => (iri == null ? '' : String(iri).split(/[#/]/).pop());
  function nameOf(id){
    const n = NODE_BY_ID[id];
    return n ? ((n.label && (n.label.en || Object.values(n.label)[0])) || n.curie) : local(id);
  }
  const QSYM = {some: '∃', all: '∀'};

  // ---- build Cytoscape elements from the model ----
  const elements = [];
  for (const n of M.nodes) {
    const name = (n.label && (n.label.en || Object.values(n.label)[0])) || n.curie;
    elements.push({data: {id: n.id, name, kind: n.kind, ns: n.namespace,
      defined: n.defined, cqs: n.cqs || [], findings: n.findings || []}});
  }
  const known = new Set(M.nodes.map(n => n.id));
  for (const e of M.edges) {
    if (!known.has(e.source) || !known.has(e.target)) continue;   // skip dangling
    // restriction label = "<property> ∃"/"∀"
    const prop = e.onProperty ? local(e.onProperty) : '';
    const qlabel = (e.kind === 'restriction')
      ? ((prop ? prop + ' ' : '') + (QSYM[e.quantifier] || '')).trim() : '';
    elements.push({data: {source: e.source, target: e.target, kind: e.kind,
      inferred: !!e.inferred, q: qlabel, label: e.label || ''}});
  }

  // ---- hierarchy depth: shortest # of subClassOf hops from each class to a root.
  const INITIAL_DEPTH = 2;
  let showAllDepths = false;
  function computeDepths() {
    const childrenOf = {};
    const hasParent = new Set();
    M.edges.forEach(e => {
      // Skip reasoner-inferred subClassOf edges: the reasoner materializes the
      // transitive closure, so a 1-hop shortcut would win the shortest-path and
      // collapse nearly every node to depth 1. Only asserted immediate-parent
      // edges reflect real nesting depth.
      if (e.kind !== 'subClassOf' || e.inferred || !known.has(e.source) || !known.has(e.target)) return;
      (childrenOf[e.target] = childrenOf[e.target] || []).push(e.source);
      hasParent.add(e.source);
    });
    const roots = M.nodes.filter(n => n.kind === 'class' && !hasParent.has(n.id)).map(n => n.id);
    const depth = {};
    roots.forEach(id => { depth[id] = 0; });
    let frontier = roots, level = 0;
    while (frontier.length) {
      const next = [];
      for (const id of frontier) {
        for (const child of (childrenOf[id] || [])) {
          if (!(child in depth)) { depth[child] = level + 1; next.push(child); }
        }
      }
      frontier = next; level++;
    }
    M.nodes.forEach(n => { if (n.kind === 'class' && !(n.id in depth)) depth[n.id] = 0; });
    return depth;
  }
  const NODE_DEPTH = computeDepths();

  // ---- editorial "paper" Cytoscape style ----
  const INK = '#26221b', SAND = '#e3d8c2', WARM_LINE = '#9a8f77';
  const ACCENT = '#c05a36', SAGE = '#5c6a52', GOLD = '#b98a3e',
        INFERRED = '#9a76c9', DISJOINT = '#b5514e';
  const style = [
    {selector: 'node', style: {'label': 'data(name)', 'font-size': 9,
      'font-family': 'Fraunces, Georgia, serif', 'color': INK,
      'text-valign': 'center', 'text-halign': 'center', 'text-max-width': 70,
      'text-wrap': 'ellipsis', 'width': 30, 'height': 30,
      'background-color': SAND, 'border-width': 1.5, 'border-color': WARM_LINE}},
    {selector: 'node[ns = "own"]', style: {'border-color': SAGE}},
    {selector: 'node[ns *= "external"]', style: {'border-color': GOLD}},
    {selector: 'node[kind = "datatypeProperty"]', style: {'shape': 'round-rectangle', 'background-color': '#e8d9b0', 'border-color': GOLD}},
    {selector: 'node[kind = "concept"]', style: {'border-color': INFERRED}},
    {selector: 'node[?defined]', style: {'border-width': 2.5, 'border-color': ACCENT}},
    // ---- five distinct edge styles ----
    {selector: 'edge[kind = "subClassOf"]', style: {'line-color': WARM_LINE, 'width': 1.4,
      'target-arrow-shape': 'triangle', 'target-arrow-color': WARM_LINE, 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "restriction"]', style: {'line-color': ACCENT, 'line-style': 'dashed', 'width': 1.4,
      'label': 'data(q)', 'font-size': 7, 'font-family': 'IBM Plex Mono, monospace', 'color': ACCENT,
      'text-background-color': SAND, 'text-background-opacity': 0.85, 'text-background-padding': 1,
      'target-arrow-shape': 'vee', 'target-arrow-color': ACCENT, 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "disjointWith"]', style: {'line-color': DISJOINT, 'line-style': 'dotted', 'width': 1}},
    {selector: 'edge[kind = "equivalentClass"]', style: {'line-color': GOLD, 'line-style': 'dashed',
      'target-arrow-shape': 'diamond', 'target-arrow-color': GOLD, 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "objectProperty"]', style: {'line-color': SAGE, 'width': 1.2,
      'target-arrow-shape': 'triangle', 'target-arrow-color': SAGE, 'curve-style': 'bezier',
      'label': '', 'font-size': 7, 'font-family': 'IBM Plex Mono, monospace', 'color': SAGE}},
    {selector: 'edge[kind = "broader"]', style: {'line-color': INFERRED, 'target-arrow-shape': 'triangle',
      'target-arrow-color': INFERRED, 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "attribute"]', style: {'line-color': GOLD, 'line-style': 'dashed', 'width': 1, 'target-arrow-shape': 'none'}},
    {selector: 'edge[?inferred]', style: {'line-color': INFERRED, 'line-style': 'dashed', 'opacity': 0.75, 'target-arrow-color': INFERRED}},
    {selector: '.dimmed', style: {'opacity': 0.12}},
    {selector: '.hl', style: {'border-width': 4, 'border-color': ACCENT}},
    // single owner of 'display' per concern so filter-hiding and depth-hiding
    // compose instead of fighting.
    {selector: '.filter-hidden', style: {'display': 'none'}},
    {selector: '.depth-hidden', style: {'display': 'none'}},
  ];

  const cy = window.__cy = cytoscape({
    container: document.getElementById('cy'),
    elements, style, layout: {name: 'cose'},
    wheelSensitivity: 0.2,
  });

  // ---- VOWL mode: VOWL-ish palette/size, labeled property edges, rect datatypes ----
  let vowl = false;
  function applyVowl() {
    cy.batch(() => {
      cy.nodes('[kind = "class"]').style({
        'width': vowl ? 40 : 30,
        'height': vowl ? 40 : 30,
      });
      // scoped to "own" classes so the own/import distinction survives the toggle.
      cy.nodes('[ns = "own"]').style('background-color', vowl ? '#dfe6d4' : SAND);
      cy.edges('[kind = "objectProperty"]').style('label', vowl ? 'data(label)' : '');
      cy.nodes('[kind = "datatypeProperty"]').style('shape', vowl ? 'rectangle' : 'round-rectangle');
    });
  }
  document.querySelector('[data-action="toggle-vowl"]').addEventListener('click', (ev) => {
    vowl = !vowl; ev.currentTarget.classList.toggle('on', vowl); applyVowl();
  });

  // ---- footer stats + legend ----
  const c = M.meta.counts || {};
  const inferredCount = M.edges.filter(e => e.inferred).length;
  document.getElementById('stats').textContent =
    `· ${c.classes||0} Klassen · ${c.objectProps||0} Props · ${c.axioms||0} Axiome · Tiefe ${c.maxDepth||0} · ${c.orphans||0} verwaist`;
  document.getElementById('legend').innerHTML =
    `<b style="color:${SAGE}">●</b> eigen &nbsp; <b style="color:${GOLD}">●</b> importiert &nbsp; ` +
    `<b style="color:${ACCENT}">– –</b> Restriktion &nbsp; <b style="color:${INFERRED}">– –</b> erschlossen`;

  const LARGE_GRAPH_THRESHOLD = 300;

  // ---- layouts ----
  let spacing = 1.3;             // force-layout spread factor (user-adjustable)
  let currentLayout = 'dagre';
  // cytoscape's built-in cose, tuned to spread nodes far enough that they don't
  // overlap: strong repulsion, overlap avoidance, generous edge length + component
  // spacing. nodeRepulsion / idealEdgeLength / edgeElasticity MUST be functions —
  // cose invokes them per node/edge.
  function coseSpec(s) {
    return {
      name: 'cose', animate: false, randomize: true, fit: true, padding: 45,
      nodeOverlap: 28, componentSpacing: 120 * s, gravity: 0.15,
      numIter: 1500, coolingFactor: 0.98, initialTemp: 1200,
      nodeRepulsion: function () { return 14000 * s; },
      idealEdgeLength: function () { return 95 * s; },
      edgeElasticity: function () { return 80; },
    };
  }
  const LAYOUTS = {
    dagre: {name: 'dagre', rankDir: 'BT', nodeSep: 24, rankSep: 46},
    concentric: {name: 'concentric', avoidOverlap: true},
  };
  function layoutSpec(name) {
    if (name === 'cose' || name === 'fcose') return coseSpec(spacing);
    if (name === 'concentric') return {...LAYOUTS.concentric, minNodeSpacing: 22 * spacing};
    return LAYOUTS[name] || coseSpec(spacing);
  }
  function runLayout(name) {
    currentLayout = name;
    cy.layout(layoutSpec(name)).run();
  }
  document.querySelectorAll('#graph-bar [data-layout]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#graph-bar [data-layout]').forEach(b => b.classList.remove('on'));
      btn.classList.add('on');
      runLayout(btn.getAttribute('data-layout'));
    });
  });
  // spacing slider — spread the force/concentric layout as far as the user likes
  const spacingInput = document.getElementById('spacing');
  if (spacingInput) {
    spacingInput.addEventListener('input', (ev) => {
      spacing = parseFloat(ev.target.value) || 1.3;
      if (['cose', 'fcose', 'concentric'].includes(currentLayout)) runLayout(currentLayout);
    });
  }

  // ---- depth limit (overview-first) ----
  function applyDepth() {
    cy.batch(() => {
      cy.nodes('[kind = "class"]').forEach(nd => {
        const d = NODE_DEPTH[nd.id()];
        const hide = !showAllDepths && typeof d === 'number' && d > INITIAL_DEPTH;
        nd.toggleClass('depth-hidden', hide);
      });
    });
  }
  const depthBtn = document.querySelector('[data-action="toggle-depth"]');
  function updateDepthButton() {
    depthBtn.textContent = showAllDepths ? 'Ebenen: alle' : `Ebenen: 0–${INITIAL_DEPTH}`;
    depthBtn.classList.toggle('on', showAllDepths);
  }
  depthBtn.addEventListener('click', () => {
    showAllDepths = !showAllDepths;
    updateDepthButton();
    applyDepth();
    runLayout('dagre');
  });
  updateDepthButton();

  // ---- neighborhood focus + hop-expand ----
  let focusRoot = null;
  function focusNeighborhood(node) {
    focusRoot = node;
    const keep = node.closedNeighborhood();
    cy.batch(() => {
      cy.elements().addClass('dimmed');
      keep.removeClass('dimmed');
    });
  }
  function hopExpand() {
    if (!focusRoot) return;
    const grown = focusRoot.closedNeighborhood().closedNeighborhood();
    grown.removeClass('dimmed');
  }
  cy.on('tap', 'node', (ev) => { selectClass(ev.target.id()); });
  cy.on('taphold', 'node', (ev) => focusNeighborhood(ev.target));
  cy.on('dbltap', 'node', () => hopExpand());

  // ---- filter panel ----
  const FILTERS = {datatype: false, imports: false, orphans: false, disjoint: true};
  function applyFilter() {
    cy.batch(() => {
      cy.nodes().forEach(n => {
        const isDatatype = n.data('kind') === 'datatypeProperty';
        const isExternal = (n.data('ns') || '').includes('external');
        const isOrphan = n.connectedEdges().length === 0;
        const hide = (isDatatype && !FILTERS.datatype) ||
                     (isExternal && !FILTERS.imports) ||
                     (isOrphan && !FILTERS.orphans);
        n.toggleClass('filter-hidden', hide);
      });
      cy.edges('[kind = "disjointWith"]').toggleClass('filter-hidden', !FILTERS.disjoint);
    });
  }
  const fp = document.getElementById('filter-panel');
  fp.innerHTML = Object.keys(FILTERS).map(k =>
    `<label><input type="checkbox" data-f="${k}"${FILTERS[k] ? ' checked' : ''}> ${k}</label>`).join('');
  fp.querySelectorAll('input[data-f]').forEach(cb =>
    cb.addEventListener('change', () => { FILTERS[cb.dataset.f] = cb.checked; applyFilter(); }));
  document.querySelector('[data-action="toggle-filter"]').addEventListener('click', (ev) => {
    fp.hidden = !fp.hidden;
    ev.currentTarget.classList.toggle('on', !fp.hidden);
  });

  // ---- mini-map ----
  let miniBuilt = false;
  function buildMinimap() {
    if (miniBuilt) return; miniBuilt = true;
    const mini = cytoscape({container: document.getElementById('minimap'),
      elements: cy.elements(':visible').jsons(), style: cy.style().json(),
      layout: {name: 'grid'}, userZoomingEnabled: false, userPanningEnabled: false, autoungrabify: true});
    mini.fit();
  }

  // ---- overview-first default (hide FIRST, then lay out, then fit) ----
  applyFilter();
  applyDepth();
  runLayout('dagre');
  cy.fit(cy.elements(':visible'), 40);
  {
    const stats = document.getElementById('stats');
    let hint = ` · zeigt Ebenen 0–${INITIAL_DEPTH}`;
    if (cy.nodes().length > LARGE_GRAPH_THRESHOLD) {
      hint += ` · ⚠ ${cy.nodes().length} Knoten — zusätzlich reduzierte Ansicht`;
    }
    stats.insertAdjacentHTML('beforeend', hint);
  }

  // ---- graph detail panel (right column, graph mode) ----
  function showDetail(node) {
    const n = NODE_BY_ID[node.id()]; if (!n) return;
    const labels = Object.entries(n.label||{}).map(([l,t])=>`„${esc(t)}"@${esc(l)}`).join(' · ') || '—';
    const outEdges = M.edges.filter(e => e.source === n.id);
    const ax = outEdges.map(e => {
      const t = (NODE_BY_ID[e.target]||{}).curie || local(e.target);
      if (e.kind==='subClassOf') return `⊑ ${esc(t)}${e.inferred?' <i>(erschlossen)</i>':''}`;
      if (e.kind==='restriction') return `${esc(local(e.onProperty))} ${esc(QSYM[e.quantifier]||e.quantifier||'')} ${esc(t)}`;
      if (e.kind==='disjointWith') return `⊘ disjunkt mit ${esc(t)}`;
      if (e.kind==='equivalentClass') return `≡ ${esc(t)}`;
      if (e.kind==='objectProperty') return `${esc(e.label || e.kind)} → ${esc(t)}`;
      return `${esc(e.kind)} ${esc(t)}`;
    });
    const badge = n.defined
      ? `<span class="tag" style="background:${ACCENT}">definiert</span>`
      : `<span class="tag" style="background:${SAGE}">primitiv</span>`;
    const cq = (n.cqs&&n.cqs.length) ? n.cqs.map(esc).join(', ') : '—';
    const find = (n.findings&&n.findings.length)
      ? n.findings.map(f=>`⚠ ${esc(f.code)} <small>(${esc(f.severity)})</small>`).join('<br>') : '—';
    document.getElementById('detail').innerHTML =
      `<h4>${esc(n.curie)}</h4>${badge}
       <div class="row"><b>Bezeichnungen</b><br>${labels}</div>
       ${n.comment?`<div class="row"><b>Kommentar</b><br>${esc(n.comment)}</div>`:''}
       <div class="row"><b>Axiome</b><br>${ax.join('<br>')||'—'}</div>
       ${overlayCQ?`<div class="row"><b>CQ-Abdeckung</b><br>${cq}</div>`:''}
       ${overlayFind?`<div class="row"><b>Review</b><br>${find}</div>`:''}`;
  }

  // ---- overlay toggles ----
  function refreshOverlayMarks() {
    cy.batch(() => {
      cy.nodes().forEach(nd => {
        const n = NODE_BY_ID[nd.id()]; if (!n) return;
        const hasFind = overlayFind && n.findings && n.findings.length;
        if (hasFind) { nd.style('border-color', DISJOINT); nd.style('border-width', 3); }
        else if (n.defined) { nd.style('border-color', ACCENT); nd.style('border-width', 2.5); }
        else { nd.removeStyle('border-color'); nd.removeStyle('border-width'); }
      });
    });
  }
  document.querySelector('[data-action="toggle-cq"]').addEventListener('click', (ev)=>{
    overlayCQ=!overlayCQ; ev.currentTarget.classList.toggle('on',overlayCQ);
  });
  document.querySelector('[data-action="toggle-findings"]').addEventListener('click', (ev)=>{
    overlayFind=!overlayFind; ev.currentTarget.classList.toggle('on',overlayFind); refreshOverlayMarks();
  });
  refreshOverlayMarks();

  // ---- PNG export ----
  function exportPng() {
    const png = cy.png({full: true, scale: 2, bg: getComputedStyle(document.getElementById('app')).backgroundColor});
    const a = document.createElement('a');
    a.href = png; a.download = 'ontology-view.png'; a.click();
  }
  document.querySelector('[data-action="export"]').addEventListener('click', exportPng);

  // ---- SVG export ----
  function exportSvg() {
    const svg = cy.svg({full: true, scale: 1});
    const blob = new Blob([svg], {type: 'image/svg+xml'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'ontology-view.svg'; a.click();
    URL.revokeObjectURL(a.href);
  }
  document.querySelector('[data-action="export-svg"]').addEventListener('click', exportSvg);

  // ---- path-explain ----
  let pathPick = [];
  function explainPath(a, b) {
    const dijkstra = cy.elements().dijkstra({root: a, directed: false});
    const path = dijkstra.pathTo(b);
    cy.batch(() => { cy.elements().addClass('dimmed'); path.removeClass('dimmed').addClass('hl'); });
  }
  cy.on('cxttap', 'node', (ev) => {
    pathPick.push(ev.target);
    if (pathPick.length === 2) { explainPath(pathPick[0], pathPick[1]); pathPick = []; }
  });

  // =====================================================================
  //  READER
  // =====================================================================
  const OWN_NS = (M.meta && M.meta.ownNamespace) || '';
  const KIND_WORD = {class: 'Klasse', concept: 'Konzept', datatypeProperty: 'Datentyp-Eigenschaft'};

  function kindLine(n) {
    const k = KIND_WORD[n.kind] || 'Entität';
    const status = n.defined ? 'definiert' : (n.primitive ? 'primitiv' : 'benannt');
    return `${k} · ${status}`;
  }

  function opFor(e) {
    if (e.kind === 'equivalentClass') return {sym: '≡', cls: 'eq'};
    if (e.kind === 'disjointWith') return {sym: '⊘', cls: 'dis'};
    return {sym: '⊑', cls: ''};
  }

  function targetLink(id) {
    const cur = (NODE_BY_ID[id] || {}).curie || '';
    const known = NODE_BY_ID[id] ? ` data-goto="${esc(id)}"` : '';
    return `<a${known}>${esc(nameOf(id))}${cur ? `<span class="cur-c">${esc(cur)}</span>` : ''}</a>`;
  }

  function axiomSentence(e) {
    const op = opFor(e);
    let inner;
    if (e.kind === 'subClassOf') {
      inner = `ist eine ${targetLink(e.target)}` + (e.inferred ? ' <span class="inf">erschlossen</span>' : '');
    } else if (e.kind === 'restriction') {
      const q = QSYM[e.quantifier] || esc(e.quantifier || '');
      inner = `${esc(local(e.onProperty))} <span class="q">${q}</span> ${targetLink(e.target)}`
        + (e.inferred ? ' <span class="inf">erschlossen</span>' : '');
    } else if (e.kind === 'equivalentClass') {
      inner = `${targetLink(e.target)}`;
    } else if (e.kind === 'disjointWith') {
      inner = `disjunkt mit ${targetLink(e.target)}`;
    } else if (e.kind === 'objectProperty') {
      inner = `${esc(e.label || local(e.target))} → ${targetLink(e.target)}`;
    } else {
      inner = `${esc(e.kind)} ${targetLink(e.target)}`;
    }
    return `<li><span class="op ${op.cls}">${op.sym}</span><span class="txt">${inner}</span></li>`;
  }

  // ---- relationship figure SVG (center node + immediate neighbors) ----
  function buildFigure(id) {
    const out = M.edges.filter(e => e.source === id && known.has(e.target));
    const parents = out.filter(e => e.kind === 'subClassOf').slice(0, 3);
    const fillers = out.filter(e => e.kind === 'restriction').slice(0, 3);
    const W = 280, H = 240, cx = W/2, cy0 = 120;
    const trunc = (s) => { s = String(s); return s.length > 12 ? s.slice(0, 11) + '…' : s; };
    let edges = '', nodes = '', labels = '';
    // parents along top
    parents.forEach((e, i) => {
      const x = (W / (parents.length + 1)) * (i + 1), y = 42;
      edges += `<path d="M${cx},${cy0} L${x},${y+16}" stroke="${WARM_LINE}" stroke-width="1.4" marker-end="url(#arr)"/>`;
      nodes += `<circle cx="${x}" cy="${y}" r="16" fill="none" stroke="${WARM_LINE}" stroke-width="1.4"/>`
             + `<text x="${x}" y="${y+3}" font-size="6.6" fill="${SAGE}">${esc(trunc(nameOf(e.target)))}</text>`;
    });
    // restriction fillers along bottom
    fillers.forEach((e, i) => {
      const x = (W / (fillers.length + 1)) * (i + 1), y = 198;
      edges += `<path d="M${cx},${cy0} L${x},${y-16}" stroke="${ACCENT}" stroke-width="1.4" stroke-dasharray="5 4"/>`;
      const lab = local(e.onProperty) + ' ' + (QSYM[e.quantifier] || '');
      labels += `<text x="${(cx+x)/2}" y="${(cy0+y)/2}" font-size="7" fill="${ACCENT}" text-anchor="middle">${esc(trunc(lab))}</text>`;
      nodes += `<circle cx="${x}" cy="${y}" r="15" fill="none" stroke="${SAGE}" stroke-width="1.4"/>`
             + `<text x="${x}" y="${y+3}" font-size="6.4" fill="${SAGE}">${esc(trunc(nameOf(e.target)))}</text>`;
    });
    const center = `<circle cx="${cx}" cy="${cy0}" r="24" fill="${ACCENT}"/>`
      + `<text x="${cx}" y="${cy0+3}" font-size="8" fill="#fff">${esc(trunc(nameOf(id)))}</text>`;
    return `<svg viewBox="0 0 ${W} ${H}" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="IBM Plex Mono, monospace">`
      + `<defs><marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">`
      + `<path d="M0,0 L6,3 L0,6" fill="none" stroke="${WARM_LINE}" stroke-width="1.2"/></marker></defs>`
      + edges + labels + `<g text-anchor="middle">` + nodes + center + `</g></svg>`;
  }

  function renderAside(id) {
    const cc = M.meta.counts || {};
    const fig = `<p class="cap">Beziehungsfigur</p>`
      + `<figure class="figure">${buildFigure(id)}`
      + `<figcaption>${esc(nameOf(id))} und unmittelbare Nachbarn. Durchgezogen = Oberklasse, gestrichelt = Restriktion.</figcaption></figure>`;
    const stat = `<div class="stat"><p class="cap">Ontologie auf einen Blick</p>`
      + `<div class="row2"><span class="k">Klassen</span><span class="n display">${cc.classes||0}</span></div>`
      + `<div class="row2"><span class="k">Object Properties</span><span class="n display">${cc.objectProps||0}</span></div>`
      + `<div class="row2"><span class="k">Axiome</span><span class="n display">${cc.axioms||0}</span></div>`
      + `<div class="row2"><span class="k">max. Tiefe</span><span class="n display">${cc.maxDepth||0}</span></div>`
      + `<div class="row2" style="border:0"><span class="k">erschlossen</span><span class="n display" style="color:${INFERRED}">${inferredCount}</span></div>`
      + `</div>`;
    document.getElementById('reader-aside').innerHTML = fig + stat;
  }

  function renderEntry(id) {
    const n = NODE_BY_ID[id];
    const entry = document.getElementById('entry');
    if (!n) { entry.innerHTML = ''; return; }
    const out = M.edges.filter(e => e.source === id);
    const supers = out.filter(e => e.kind === 'subClassOf').length;
    const iri = id;
    const glossText = n.comment
      ? esc(n.comment)
      : `Eine ${esc(KIND_WORD[n.kind] || 'Entität')} in <em>${esc(OWN_NS || 'dieser Ontologie')}</em>.`;

    // axioms
    const axOrder = {subClassOf: 0, restriction: 1, equivalentClass: 2, disjointWith: 3, objectProperty: 4};
    const axEdges = out.slice().sort((a, b) => (axOrder[a.kind] ?? 9) - (axOrder[b.kind] ?? 9));
    const axHtml = axEdges.map(axiomSentence).join('');
    const axSec = axHtml
      ? `<section class="sec"><div class="sec-h"><span class="lab">Axiome</span><span class="rule"></span></div>`
        + `<ul class="ax">${axHtml}</ul>`
        + (n.cqs && n.cqs.length
            ? `<p class="note" style="margin-top:16px"><b class="mono" style="color:var(--sage)">Kompetenzfragen&nbsp;·</b> ${n.cqs.map(esc).join(' · ')}</p>` : '')
        + (n.findings && n.findings.length
            ? `<p class="note review" style="margin-top:10px"><b class="mono">Review&nbsp;·</b> `
              + n.findings.map(f => `<span class="code">${esc(f.code)}</span> <span class="sev">${esc(f.severity)}</span>`).join(' · ') + `</p>` : '')
        + `</section>`
      : '';

    // labels table
    const labelRows = Object.entries(n.label || {}).map(([l, t]) =>
      `<span class="lg">${esc(l)}</span><span class="lv">${esc(t)}</span>`).join('');
    const labelSec = labelRows
      ? `<section class="sec"><div class="sec-h"><span class="lab">Bezeichnungen</span><span class="rule"></span></div>`
        + `<div class="labels">${labelRows}</div></section>` : '';

    // neighbor chips (outgoing class targets)
    const seen = new Set();
    const chips = out.filter(e => known.has(e.target) && NODE_BY_ID[e.target].kind === 'class')
      .filter(e => { if (seen.has(e.target)) return false; seen.add(e.target); return true; })
      .slice(0, 12)
      .map(e => {
        const sym = e.kind === 'subClassOf' ? '⊑' : e.kind === 'restriction' ? (QSYM[e.quantifier] || '∃')
          : e.kind === 'equivalentClass' ? '≡' : e.kind === 'disjointWith' ? '⊘' : '→';
        return `<span class="chip" data-goto="${esc(e.target)}">${esc(nameOf(e.target))} <span class="mono">${sym}</span></span>`;
      }).join('');
    const chipSec = chips
      ? `<section class="sec"><div class="sec-h"><span class="lab">Steht in Beziehung zu</span><span class="rule"></span></div>`
        + `<div class="chips">${chips}</div></section>` : '';

    entry.innerHTML =
      `<div class="eyebrow-row"><span class="kind">${esc(kindLine(n))}</span>`
      + `<span class="pill">${supers} Oberklassen · ${out.length} Axiome</span></div>`
      + `<h1 class="title display">${esc(nameOf(id))}</h1>`
      + `<div class="idline">${esc(n.curie)} &nbsp;·&nbsp; <b>${esc(iri)}</b></div>`
      + `<p class="gloss">${glossText}</p>`
      + axSec + labelSec + chipSec;

    entry.querySelectorAll('[data-goto]').forEach(el =>
      el.addEventListener('click', () => selectClass(el.getAttribute('data-goto'))));

    renderAside(id);
    document.getElementById('reader').scrollTop = 0;
  }

  // ---- unified selection: reader entry + (if graph active) reveal + detail ----
  let currentId = null;
  function selectClass(id) {
    if (!NODE_BY_ID[id]) return;
    currentId = id;
    renderEntry(id);
    revealTreePath(id);
    if (currentView === 'graph') {
      const node = cy.getElementById(id);
      if (node.nonempty()) {
        node.removeClass('depth-hidden filter-hidden');
        if (graphShown) cy.animate({center: {eles: node}, zoom: 1.4}, {duration: 300});
        showDetail(node);
      }
    }
  }

  // =====================================================================
  //  shared tree navigator (subClassOf) — collapsible, collapsed to roots
  // =====================================================================
  function buildTree() {
    const kids = {};
    M.edges.filter(e => e.kind === 'subClassOf' && !e.inferred).forEach(e => {
      (kids[e.target] = kids[e.target] || []).push(e.source);
    });
    const childIds = new Set(Object.values(kids).flat());
    const roots = M.nodes.filter(n => n.kind==='class' && !childIds.has(n.id)).map(n=>n.id);
    const seen = new Set();
    function render(id, depth) {
      if (seen.has(id)) return ''; seen.add(id);
      const n = NODE_BY_ID[id];
      const children = (kids[id] || []).filter(k => NODE_BY_ID[k]);
      const has = children.length > 0;
      const caret = has ? '<span class="tw">▸</span>' : '<span class="tw leaf">•</span>';
      const def = (n && n.defined) ? '<span class="badge-d">def</span>' : '';
      const childHtml = children.map(k => render(k, depth+1)).join('');
      // default COLLAPSED: children hidden until the user expands (overview-first)
      return `<li class="tree-item">`
        + `<div class="tree-node" data-id="${esc(id)}">${caret}<span class="nm">${esc(nameOf(id))}</span>${def}</div>`
        + (has ? `<ul class="tree-children" hidden>${childHtml}</ul>` : '')
        + `</li>`;
    }
    document.getElementById('tree').innerHTML = roots.map(r => render(r, 0)).join('');
    document.querySelectorAll('#tree .tree-node').forEach(el =>
      el.addEventListener('click', () => {
        const box = el.parentElement.querySelector(':scope > .tree-children');
        if (box) {
          const collapsed = box.hasAttribute('hidden');
          if (collapsed) box.removeAttribute('hidden'); else box.setAttribute('hidden', '');
          const tw = el.querySelector('.tw');
          if (tw && !tw.classList.contains('leaf')) tw.textContent = collapsed ? '▾' : '▸';
        }
        selectClass(el.dataset.id);
      }));
  }

  // ---- reveal + highlight a class in the tree (expand ancestors) ----
  function revealTreePath(id) {
    document.querySelectorAll('#tree .tree-node.cur').forEach(el => el.classList.remove('cur'));
    const node = document.querySelector(`#tree .tree-node[data-id="${cssEsc(id)}"]`);
    if (!node) return;
    node.classList.add('cur');
    let el = node.parentElement;               // <li.tree-item>
    while (el && el.id !== 'tree') {
      if (el.classList && el.classList.contains('tree-children')) {
        el.removeAttribute('hidden');
        const parentNode = el.parentElement.querySelector(':scope > .tree-node .tw');
        if (parentNode && !parentNode.classList.contains('leaf')) parentNode.textContent = '▾';
      }
      el = el.parentElement;
    }
    if (node.scrollIntoView) node.scrollIntoView({block: 'nearest'});
  }
  function cssEsc(s){return String(s).replace(/["\\]/g, '\\$&');}

  // =====================================================================
  //  view toggle (Lesen / Graph)
  // =====================================================================
  let currentView = 'reader';
  let graphShown = false;
  function setView(view) {
    currentView = view;
    document.querySelectorAll('.seg [data-view]').forEach(b =>
      b.classList.toggle('on', b.getAttribute('data-view') === view));
    const readerOn = view === 'reader';
    document.getElementById('reader').hidden = !readerOn;
    document.getElementById('graph-view').hidden = readerOn;
    document.getElementById('reader-aside').hidden = !readerOn;
    document.getElementById('detail').hidden = readerOn;
    if (view === 'graph') {
      // Gotcha: Cytoscape was built inside a display:none container (zero size),
      // so its viewport/zoom are wrong. On first reveal resize + re-layout + fit.
      cy.resize();
      if (!graphShown) {
        graphShown = true;
        runLayout('dagre');
        cy.fit(cy.elements(':visible'), 40);
        buildMinimap();
      } else {
        cy.fit(cy.elements(':visible'), 40);
      }
      if (currentId) {
        const node = cy.getElementById(currentId);
        if (node.nonempty()) { node.removeClass('depth-hidden filter-hidden'); showDetail(node); }
      }
    }
  }
  document.querySelectorAll('.seg [data-view]').forEach(b =>
    b.addEventListener('click', () => setView(b.getAttribute('data-view'))));

  // =====================================================================
  //  search — active-view aware
  // =====================================================================
  document.getElementById('search').addEventListener('input', (ev) => {
    const q = ev.target.value.trim().toLowerCase();
    if (currentView === 'graph') {
      cy.batch(() => {
        if (!q) { cy.elements().removeClass('dimmed hl'); return; }
        cy.nodes().forEach(n => {
          const hit = (n.data('name') || '').toLowerCase().includes(q);
          n.toggleClass('hl', hit); n.toggleClass('dimmed', !hit);
        });
        cy.edges().addClass('dimmed');
      });
      return;
    }
    // reader: filter the index, jump to first match
    const items = document.querySelectorAll('#tree .tree-item');
    if (!q) { items.forEach(it => it.classList.remove('search-hidden')); return; }
    items.forEach(it => it.classList.add('search-hidden'));
    let first = null;
    document.querySelectorAll('#tree .tree-node').forEach(node => {
      const nm = (node.textContent || '').toLowerCase();
      if (!nm.includes(q)) return;
      if (!first) first = node.dataset.id;
      let el = node.parentElement;
      while (el && el.id !== 'tree') {
        if (el.classList && el.classList.contains('tree-item')) el.classList.remove('search-hidden');
        if (el.classList && el.classList.contains('tree-children')) el.removeAttribute('hidden');
        el = el.parentElement;
      }
    });
    if (first) selectClass(first);
  });

  // ---- theme toggle ----
  document.querySelector('[data-action="toggle-theme"]').addEventListener('click', (ev) => {
    const app = document.getElementById('app');
    const dark = app.dataset.theme === 'dark';
    app.dataset.theme = dark ? 'light' : 'dark';
    ev.currentTarget.textContent = dark ? '☾' : '☀';
  });

  // =====================================================================
  //  boot
  // =====================================================================
  buildTree();

  // default class: the class with the richest OUTGOING axiom set (its own
  // superclasses + restrictions are what the entry actually renders, so this
  // gives the most illustrative first read), else first class.
  function pickDefault() {
    const deg = {};
    M.edges.forEach(e => {
      if (known.has(e.source) && NODE_BY_ID[e.source].kind === 'class') deg[e.source] = (deg[e.source]||0)+1;
    });
    const classes = M.nodes.filter(n => n.kind === 'class');
    if (!classes.length) return M.nodes.length ? M.nodes[0].id : null;
    let best = classes[0].id, bestD = -1;
    classes.forEach(n => { const d = deg[n.id]||0; if (d > bestD) { bestD = d; best = n.id; } });
    return best;
  }
  const def = pickDefault();
  if (def) selectClass(def);

  window.__viewer = {cy, selectClass, setView};
})();
