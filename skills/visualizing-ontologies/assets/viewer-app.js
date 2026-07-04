(function () {
  const M = window.__ONTO__ || {nodes: [], edges: [], meta: {counts: {}}};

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
      inferred: !!e.inferred, q: qlabel}});
  }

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
    {selector: 'edge[kind = "objectProperty"]', style: {'line-color': '#6f7890', 'target-arrow-shape': 'triangle', 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "broader"]', style: {'line-color': '#8a6cff', 'target-arrow-shape': 'triangle', 'curve-style': 'bezier'}},
    {selector: 'edge[kind = "attribute"]', style: {'line-color': '#e8c14a', 'line-style': 'dashed', 'width': 1, 'target-arrow-shape': 'none'}},
    {selector: 'edge[?inferred]', style: {'line-color': '#b98cff', 'line-style': 'dashed', 'opacity': 0.8, 'target-arrow-color': '#b98cff'}},
    {selector: '.dimmed', style: {'opacity': 0.12}},
    {selector: '.hl', style: {'border-width': 4, 'border-color': '#D97757'}},
  ];

  const cy = window.__cy = cytoscape({
    container: document.getElementById('cy'),
    elements, style, layout: {name: 'cose'},
    wheelSensitivity: 0.2,
  });

  // ---- VOWL mode: circles for classes, VOWL-ish palette ----
  let vowl = false;
  function applyVowl() {
    cy.batch(() => {
      cy.nodes('[kind = "class"]').style('shape', vowl ? 'ellipse' : 'ellipse');
      cy.nodes('[ns = "own"]').style('background-color', vowl ? '#4a90d9' : '#5b8def');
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

  window.__viewer = {cy};   // handle for later tasks
})();
