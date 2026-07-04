(function () {
  const M = window.__ONTO__ || {nodes: [], edges: [], meta: {counts: {}}};

  // Declared up front (not just before use) so showDetail — referenced by the
  // Task 17 tap handler and defined below — never hits a temporal-dead-zone
  // access on these `let` bindings.
  let overlayCQ = true, overlayFind = true;

  // ---- build Cytoscape elements from the model ----
  const elements = [];
  for (const n of M.nodes) {
    const name = (n.label && (n.label.en || Object.values(n.label)[0])) || n.curie;
    elements.push({data: {id: n.id, name, kind: n.kind, ns: n.namespace,
      defined: n.defined, cqs: n.cqs || [], findings: n.findings || []}});
  }
  const known = new Set(M.nodes.map(n => n.id));
  const QSYM = {some: '∃', all: '∀'};
  for (const e of M.edges) {
    if (!known.has(e.source) || !known.has(e.target)) continue;   // skip dangling
    // restriction label = "<property> ∃"/"∀" per spec §6.3 / §7 scenario 2
    const prop = e.onProperty ? e.onProperty.split('#').pop() : '';
    const qlabel = (e.kind === 'restriction')
      ? ((prop ? prop + ' ' : '') + (QSYM[e.quantifier] || '')).trim() : '';
    elements.push({data: {source: e.source, target: e.target, kind: e.kind,
      inferred: !!e.inferred, q: qlabel, label: e.label || ''}});
  }

  // ---- hierarchy depth: shortest # of subClassOf hops from each class to a root.
  // root = class node with no outgoing subClassOf edge (never the source of one).
  // Drives the "overview first" default: only depth <= INITIAL_DEPTH is shown on load.
  const INITIAL_DEPTH = 2;
  let showAllDepths = false;
  function computeDepths() {
    const childrenOf = {};        // parent id -> [child ids] (reverse of subClassOf)
    const hasParent = new Set();  // node ids that ARE the source of a subClassOf edge
    M.edges.forEach(e => {
      // Skip reasoner-inferred subClassOf edges: the reasoner materializes the
      // full transitive closure (e.g. Margherita subClassOf Food directly), so
      // including them would let a 1-hop shortcut win the "shortest path"
      // computation and collapse nearly every node to depth 1 — defeating the
      // whole point of depth-limiting. Only the asserted, immediate-parent
      // edges reflect the real nesting depth of the hierarchy.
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
    // safety net: a class never reached (e.g. isolated in a cycle) stays visible
    M.nodes.forEach(n => { if (n.kind === 'class' && !(n.id in depth)) depth[n.id] = 0; });
    return depth;
  }
  const NODE_DEPTH = computeDepths();

  const style = [
    {selector: 'node', style: {'label': 'data(name)', 'font-size': 9, 'color': 'var(--fg)',
      'text-valign': 'center', 'width': 26, 'height': 26, 'background-color': '#5b8def'}},
    {selector: 'node[ns = "own"]', style: {'background-color': '#5b8def'}},
    {selector: 'node[ns *= "external"]', style: {'background-color': '#3aa675'}},
    {selector: 'node[kind = "datatypeProperty"]', style: {'shape': 'round-rectangle', 'background-color': '#e8c14a'}},
    {selector: 'node[kind = "concept"]', style: {'background-color': '#8a6cff'}},
    {selector: 'node[?defined]', style: {'border-width': 3, 'border-color': '#8effc8'}},
    // ---- five distinct edge styles ----
    {selector: 'edge[kind = "subClassOf"]', style: {'line-color': '#8892a6', 'target-arrow-shape': 'triangle',
      'target-arrow-color': '#8892a6', 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "restriction"]', style: {'line-color': '#D97757', 'line-style': 'dashed',
      'label': 'data(q)', 'font-size': 7, 'target-arrow-shape': 'vee', 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "disjointWith"]', style: {'line-color': '#e05c6e', 'line-style': 'dotted', 'width': 1}},
    {selector: 'edge[kind = "equivalentClass"]', style: {'line-color': '#8effc8', 'line-style': 'dashed', 'target-arrow-shape': 'diamond'}},
    {selector: 'edge[kind = "objectProperty"]', style: {'line-color': '#6f7890', 'target-arrow-shape': 'triangle',
      'curve-style': 'bezier', 'label': '', 'font-size': 7, 'color': 'var(--fg)'}},
    {selector: 'edge[kind = "broader"]', style: {'line-color': '#8a6cff', 'target-arrow-shape': 'triangle', 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "attribute"]', style: {'line-color': '#e8c14a', 'line-style': 'dashed', 'width': 1, 'target-arrow-shape': 'none'}},
    {selector: 'edge[?inferred]', style: {'line-color': '#b98cff', 'line-style': 'dashed', 'opacity': 0.8, 'target-arrow-color': '#b98cff'}},
    {selector: '.dimmed', style: {'opacity': 0.12}},
    {selector: '.hl', style: {'border-width': 4, 'border-color': '#D97757'}},
    // single owner of 'display' per concern so filter-hiding and depth-hiding
    // compose instead of fighting: both are class-driven (never a direct
    // bypass .style('display', …) call), so either one hides, neither shows.
    {selector: '.filter-hidden', style: {'display': 'none'}},
    {selector: '.depth-hidden', style: {'display': 'none'}},
  ];

  const cy = window.__cy = cytoscape({
    container: document.getElementById('cy'),
    elements, style, layout: {name: 'cose'},
    wheelSensitivity: 0.2,
  });

  // ---- VOWL mode: VOWL-ish palette/size for classes, labeled property edges,
  // rectangular datatype-property nodes. Toggling back off restores defaults. ----
  let vowl = false;
  function applyVowl() {
    cy.batch(() => {
      cy.nodes('[kind = "class"]').style({
        'width': vowl ? 34 : 26,
        'height': vowl ? 34 : 26,
      });
      // scoped to "own" (not external/imported) classes so the import/own
      // color distinction (legend: green vs blue) survives the toggle.
      cy.nodes('[ns = "own"]').style('background-color', vowl ? '#4a90d9' : '#5b8def');
      cy.edges('[kind = "objectProperty"]').style('label', vowl ? 'data(label)' : '');
      cy.nodes('[kind = "datatypeProperty"]').style('shape', vowl ? 'rectangle' : 'round-rectangle');
    });
  }
  document.querySelector('[data-action="toggle-vowl"]').addEventListener('click', (ev) => {
    vowl = !vowl; ev.target.classList.toggle('on', vowl); applyVowl();
  });

  // ---- render footer stats + legend ----
  const c = M.meta.counts || {};
  document.getElementById('stats').textContent =
    `· ${c.classes||0} Klassen · ${c.objectProps||0} Props · ${c.axioms||0} Axiome · Tiefe ${c.maxDepth||0} · ${c.orphans||0} verwaist`;
  document.getElementById('legend').innerHTML =
    '<b style="color:#5b8def">●</b> eigen &nbsp; <b style="color:#3aa675">●</b> importiert &nbsp; ' +
    '<b style="color:#e8c14a">▮</b> datatype &nbsp; <b style="color:#b98cff">– –</b> inferred';

  const LARGE_GRAPH_THRESHOLD = 300;

  // ---- layouts ----
  const LAYOUTS = {
    cose: {name: 'cose', animate: false},
    fcose: {name: 'cose', animate: false},
    dagre: {name: 'dagre', rankDir: 'BT', nodeSep: 20, rankSep: 40},
    concentric: {name: 'concentric', minNodeSpacing: 20},
  };
  function runLayout(name) {
    const spec = LAYOUTS[name] || LAYOUTS.cose;
    cy.layout(spec).run();
  }
  document.querySelectorAll('#bar [data-layout]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#bar [data-layout]').forEach(b => b.classList.remove('on'));
      btn.classList.add('on');
      runLayout(btn.getAttribute('data-layout'));
    });
  });

  // ---- depth limit (overview-first): hide deep subclasses by default; escape hatch shows all ----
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
    runLayout('dagre');   // re-fit the hierarchy now that the node set changed
  });
  updateDepthButton();

  // ---- live search ----
  document.getElementById('search').addEventListener('input', (ev) => {
    const q = ev.target.value.trim().toLowerCase();
    cy.batch(() => {
      if (!q) { cy.elements().removeClass('dimmed hl'); return; }
      cy.nodes().forEach(n => {
        const hit = (n.data('name') || '').toLowerCase().includes(q);
        n.toggleClass('hl', hit); n.toggleClass('dimmed', !hit);
      });
      cy.edges().addClass('dimmed');
    });
  });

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
  cy.on('tap', 'node', (ev) => { showDetail(ev.target); });   // showDetail defined in Task 18
  cy.on('taphold', 'node', (ev) => focusNeighborhood(ev.target));
  cy.on('dbltap', 'node', () => hopExpand());

  // ---- filter panel ----
  // overview-first default: hide noise (datatype props, imports, orphans);
  // disjointWith edges stay on since they're low-volume signal, not noise.
  const FILTERS = {datatype: false, imports: false, orphans: false, disjoint: true};
  function applyFilter() {
    cy.batch(() => {
      // one pass per node computes a single hide/show verdict, then sets the
      // 'filter-hidden' class once — avoids several selectors fighting over
      // a node that matches more than one hide-reason (e.g. an orphaned,
      // imported datatype property).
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
    `<label style="display:block"><input type="checkbox" data-f="${k}"${FILTERS[k] ? ' checked' : ''}> ${k}</label>`).join('');
  fp.querySelectorAll('input[data-f]').forEach(cb =>
    cb.addEventListener('change', () => { FILTERS[cb.dataset.f] = cb.checked; applyFilter(); }));
  document.querySelector('[data-action="toggle-filter"]').addEventListener('click', () => {
    fp.hidden = !fp.hidden;
  });

  // ---- mini-map (lightweight overview via a second cy instance) ----
  function buildMinimap() {
    const mini = cytoscape({container: document.getElementById('minimap'),
      elements: cy.elements().jsons(), style: cy.style().json(),
      layout: {name: 'grid'}, userZoomingEnabled: false, userPanningEnabled: false, autoungrabify: true});
    mini.fit();
  }

  // ---- overview-first default: hierarchical, noise off, depth-limited — at ALL sizes ----
  // IMPORTANT ordering: hide FIRST, then lay out. Cytoscape excludes display:none
  // elements from layout + fit, so the viewport frames only the visible subgraph.
  // Laying out before hiding leaves the visible nodes scattered across a full-graph
  // layout and mostly off-screen (looks empty).
  applyFilter();            // datatype/imports/orphans hidden, disjoint kept (item 2)
  applyDepth();             // only depth <= INITIAL_DEPTH shown (item 3)
  runLayout('dagre');       // hierarchical layout over the VISIBLE nodes (item 1)
  cy.fit(cy.elements(':visible'), 40);   // frame the visible subgraph
  {
    const stats = document.getElementById('stats');
    let hint = ` · zeigt Ebenen 0–${INITIAL_DEPTH}`;
    // large-graph guard stays as an extra safety net on top of the above
    if (cy.nodes().length > LARGE_GRAPH_THRESHOLD) {
      hint += ` · ⚠ ${cy.nodes().length} Knoten — zusätzlich reduzierte Ansicht`;
    }
    stats.insertAdjacentHTML('beforeend', hint);
  }
  buildMinimap();

  // ---- detail panel ----
  const NODE_BY_ID = Object.fromEntries(M.nodes.map(n => [n.id, n]));
  function esc(s){return (s==null?'':String(s)).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
  function showDetail(node) {
    const n = NODE_BY_ID[node.id()]; if (!n) return;
    const labels = Object.entries(n.label||{}).map(([l,t])=>`„${esc(t)}"@${l}`).join(' · ') || '—';
    const outEdges = M.edges.filter(e => e.source === n.id);
    const ax = outEdges.map(e => {
      const t = (NODE_BY_ID[e.target]||{}).curie || e.target.split('#').pop();
      if (e.kind==='subClassOf') return `⊑ ${esc(t)}${e.inferred?' <i>(inferred)</i>':''}`;
      if (e.kind==='restriction') return `${esc(e.onProperty? e.onProperty.split('#').pop():'')} ${e.quantifier} ${esc(t)}`;
      if (e.kind==='disjointWith') return `⊘ disjointWith ${esc(t)}`;
      if (e.kind==='equivalentClass') return `≡ ${esc(t)}`;
      if (e.kind==='objectProperty') return `${esc(e.label || e.kind)} → ${esc(t)}`;
      return `${e.kind} ${esc(t)}`;
    });
    const badge = n.defined ? '<span style="background:#3aa675;color:#fff;padding:1px 5px;border-radius:8px;font-size:9px">defined</span>'
                            : '<span style="background:#6f7890;color:#fff;padding:1px 5px;border-radius:8px;font-size:9px">primitive</span>';
    const cq = (n.cqs&&n.cqs.length) ? n.cqs.map(esc).join(', ') : '—';
    const find = (n.findings&&n.findings.length)
      ? n.findings.map(f=>`⚠ ${esc(f.code)} <small>(${esc(f.severity)})</small>`).join('<br>') : '—';
    document.getElementById('detail').innerHTML =
      `<h4 style="color:#D97757;margin:0 0 4px">${esc(n.curie)}</h4>${badge}
       <div class="row"><b>labels</b><br>${labels}</div>
       ${n.comment?`<div class="row"><b>comment</b><br>${esc(n.comment)}</div>`:''}
       <div class="row"><b>axioms</b><br>${ax.join('<br>')||'—'}</div>
       ${overlayCQ?`<div class="row"><b>CQ-coverage</b><br>${cq}</div>`:''}
       ${overlayFind?`<div class="row"><b>reviewer</b><br>${find}</div>`:''}`;
  }

  // ---- tree navigator (subClassOf) — collapsible, collapsed to roots by default ----
  function buildTree() {
    const kids = {};
    M.edges.filter(e => e.kind === 'subClassOf' && !e.inferred).forEach(e => {
      (kids[e.target] = kids[e.target] || []).push(e.source);
    });
    const childIds = new Set(Object.values(kids).flat());
    const roots = M.nodes.filter(n => n.kind==='class' && !childIds.has(n.id)).map(n=>n.id);
    const seen = new Set();
    const nameOf = (id) => {
      const n = NODE_BY_ID[id];
      return n ? ((n.label && (n.label.en || Object.values(n.label)[0])) || n.curie) : id;
    };
    function render(id, depth) {
      if (seen.has(id)) return ''; seen.add(id);
      const children = kids[id] || [];
      const has = children.length > 0;
      const caret = has ? '<span class="tw">▸</span>' : '<span class="tw leaf">•</span>';
      const childHtml = children.map(k => render(k, depth+1)).join('');
      // default COLLAPSED: children hidden until the user expands (overview-first)
      return `<div class="tree-item">`
        + `<div class="tree-node" data-id="${esc(id)}" style="padding-left:${depth*12}px">${caret}${esc(nameOf(id))}</div>`
        + (has ? `<div class="tree-children" hidden>${childHtml}</div>` : '')
        + `</div>`;
    }
    document.getElementById('tree').innerHTML = roots.map(r => render(r, 0)).join('');
    document.querySelectorAll('#tree .tree-node').forEach(el =>
      el.addEventListener('click', () => {
        // expand/collapse this node's own children
        const box = el.parentElement.querySelector(':scope > .tree-children');
        if (box) {
          const collapsed = box.hasAttribute('hidden');
          if (collapsed) box.removeAttribute('hidden'); else box.setAttribute('hidden', '');
          const tw = el.querySelector('.tw');
          if (tw && !tw.classList.contains('leaf')) tw.textContent = collapsed ? '▾' : '▸';
        }
        // reveal + center the node in the graph (even if depth/filter had hidden it)
        const node = cy.getElementById(el.dataset.id);
        if (node.nonempty()) {
          node.removeClass('depth-hidden filter-hidden');
          cy.animate({center: {eles: node}, zoom: 1.5});
          showDetail(node);
        }
      }));
  }

  // ---- overlay toggles ----
  function refreshOverlayMarks() {
    cy.batch(() => {
      cy.nodes().forEach(nd => {
        const n = NODE_BY_ID[nd.id()]; if (!n) return;
        const hasFind = overlayFind && n.findings && n.findings.length;
        nd.style('border-color', hasFind ? '#e05c6e' : (n.defined ? '#8effc8' : '#00000000'));
        nd.style('border-width', hasFind || n.defined ? 3 : 0);
      });
    });
  }
  document.querySelector('[data-action="toggle-cq"]').addEventListener('click', (ev)=>{
    overlayCQ=!overlayCQ; ev.target.classList.toggle('on',overlayCQ);
  });
  document.querySelector('[data-action="toggle-findings"]').addEventListener('click', (ev)=>{
    overlayFind=!overlayFind; ev.target.classList.toggle('on',overlayFind); refreshOverlayMarks();
  });

  buildTree();
  refreshOverlayMarks();

  // ---- theme toggle ----
  document.querySelector('[data-action="toggle-theme"]').addEventListener('click', () => {
    const app = document.getElementById('app');
    app.dataset.theme = app.dataset.theme === 'dark' ? 'light' : 'dark';
  });

  // ---- PNG export (Cytoscape built-in; no external lib) ----
  function exportPng() {
    const png = cy.png({full: true, scale: 2, bg: getComputedStyle(document.body).backgroundColor});
    const a = document.createElement('a');
    a.href = png; a.download = 'ontology-view.png'; a.click();
  }
  document.querySelector('[data-action="export"]').addEventListener('click', exportPng);

  // ---- SVG export (via vendored cytoscape-svg extension; registers cy.svg()) ----
  function exportSvg() {
    const svg = cy.svg({full: true, scale: 1});
    const blob = new Blob([svg], {type: 'image/svg+xml'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'ontology-view.svg'; a.click();
    URL.revokeObjectURL(a.href);
  }
  document.querySelector('[data-action="export-svg"]').addEventListener('click', exportSvg);

  // ---- path-explain: pick two nodes, highlight shortest path ----
  let pathPick = [];
  function explainPath(a, b) {
    const dijkstra = cy.elements().dijkstra({root: a, directed: false});
    const path = dijkstra.pathTo(b);
    cy.batch(() => { cy.elements().addClass('dimmed'); path.removeClass('dimmed').addClass('hl'); });
  }
  cy.on('cxttap', 'node', (ev) => {                 // right-click two nodes to explain a path
    pathPick.push(ev.target);
    if (pathPick.length === 2) { explainPath(pathPick[0], pathPick[1]); pathPick = []; }
  });

  window.__viewer = {cy};   // handle for later tasks
})();
