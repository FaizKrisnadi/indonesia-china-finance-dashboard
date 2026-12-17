/* ===================================================================
   Indonesia-China Finance Dashboard — App Logic
   CSIS-inspired editorial charts · Plotly.js · Leaflet.js
   =================================================================== */

const C = {
  gold: '#B58900', goldLight: '#D4A517', red: '#D75F5F', green: '#608B4E',
  blue: '#4A7FB5', purple: '#7B68A8', teal: '#2D9C8F', orange: '#D87F33',
  text: '#2E2E2E', muted: '#928374', bg: '#F3F0E0', border: '#D4D0BC',
};

const PALETTE = [C.gold, C.green, C.blue, C.red, C.purple, C.teal, C.orange, '#A0522D', '#6B8E23', '#B8860B', '#708090', '#CD853F', '#4682B4', '#8FBC8F', '#D2691E'];

const STATUS_LABELS = {
  operational: 'Operational',
  implementation: 'Implementation',
  approved: 'Approved',
  pledged: 'Pledged',
  delayed: 'Delayed',
  stalled: 'Stalled / Suspended',
  cancelled: 'Cancelled',
};

const STATUS_ORDER = ['operational', 'implementation', 'approved', 'pledged', 'delayed', 'stalled', 'cancelled'];

const STATUS_COLORS = {
  operational: C.green,
  implementation: C.blue,
  approved: C.gold,
  pledged: '#D4A517',
  delayed: C.orange,
  stalled: C.red,
  cancelled: '#8B3A3A',
};

function escapeHtml(value) {
  if (value == null) return '';
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function normalizeSectorName(sector) {
  if (!sector) return sector;
  return String(sector)
    .trim()
    .replace(/\s+/g, ' ')
    .toLowerCase()
    .replace(/\b[a-z]/g, char => char.toUpperCase());
}

function formatStatusLabel(status) {
  if (!status) return '—';
  const key = String(status).trim().toLowerCase();
  return STATUS_LABELS[key] || String(status).trim();
}

function normalizeProjects(projects) {
  projects.forEach(project => {
    project.sector = normalizeSectorName(project.sector);
  });
}

function isValidCoordPair(lat, lng) {
  return (
    typeof lat === 'number' &&
    typeof lng === 'number' &&
    Number.isFinite(lat) &&
    Number.isFinite(lng) &&
    lat >= -90 &&
    lat <= 90 &&
    lng >= -180 &&
    lng <= 180
  );
}

function parseSortableNumber(rawText, sortAttr) {
  if (sortAttr !== undefined && sortAttr !== null && String(sortAttr).trim() !== '') {
    const direct = Number(sortAttr);
    if (Number.isFinite(direct)) return direct;
  }

  const text = String(rawText || '').trim();
  if (!text || text === '—' || text === 'N/A' || text.toLowerCase().includes('missing')) {
    return NaN;
  }

  const normalized = text.replace(/[$,%\s]/g, '');
  const match = /^([+-]?(?:\d+\.?\d*|\.\d+))([KMBT])?$/i.exec(normalized);
  if (!match) return NaN;

  const base = parseFloat(match[1]);
  if (!Number.isFinite(base)) return NaN;

  const suffix = (match[2] || '').toUpperCase();
  const multipliers = { '': 1, K: 1e3, M: 1e6, B: 1e9, T: 1e12 };
  return base * (multipliers[suffix] || 1);
}

function compareSortValues(aText, bText, aAttr, bAttr, dir) {
  const na = parseSortableNumber(aText, aAttr);
  const nb = parseSortableNumber(bText, bAttr);
  const aIsNum = Number.isFinite(na);
  const bIsNum = Number.isFinite(nb);

  if (aIsNum && bIsNum) return (na - nb) * dir;
  if (aIsNum && !bIsNum) return -1;
  if (!aIsNum && bIsNum) return 1;
  return String(aText || '').localeCompare(String(bText || '')) * dir;
}

const LAYOUT_BASE = {
  paper_bgcolor: 'rgba(0,0,0,0)',
  plot_bgcolor: 'rgba(0,0,0,0)',
  font: { family: "'Lato', sans-serif", size: 12, color: C.text },
  margin: { t: 20, b: 40, l: 50, r: 20 },
  hovermode: 'x unified',
  hoverlabel: {
    bgcolor: '#F7F5EE',
    bordercolor: C.text,
    font: { family: "'Lato', sans-serif", size: 12, color: C.text },
  },
  dragmode: false,
};

const CFG = {
  displayModeBar: false,
  displaylogo: false,
  responsive: true,
  scrollZoom: false,
  editable: false,
  edits: {
    annotationPosition: false,
    annotationTail: false,
    annotationText: false,
    axisTitleText: false,
    colorbarPosition: false,
    colorbarTitleText: false,
    legendPosition: false,
    legendText: false,
    shapePosition: false,
    titleText: false,
  },
  showAxisDragHandles: false,
  showAxisRangeEntryBoxes: false,
  showTips: false,
  doubleClick: false,
};

// ── State ──────────────────────────────────────────────────────────
let currentPage = 'home';
let filters = { type: 'all', sector: 'all', status: 'all', yearMin: 2000, yearMax: 2025 };
let dfMap = null, fdiMap = null;
let dfMarkers = [], fdiMarkers = [];

// ── Helpers ────────────────────────────────────────────────────────
const filtered = () => PROJECTS.filter(p => {
  if (filters.type !== 'all' && p.finance_type !== filters.type) return false;
  if (filters.sector !== 'all' && p.sector !== filters.sector) return false;
  if (filters.status !== 'all' && p.status !== filters.status) return false;
  if (p.year < filters.yearMin || p.year > filters.yearMax) return false;
  return true;
});

function fmt$(v) {
  if (v == null || isNaN(v)) return '—';
  const a = Math.abs(v);
  if (a >= 1e12) return '$' + (v / 1e12).toFixed(2) + 'T';
  if (a >= 1e9) return '$' + (v / 1e9).toFixed(2) + 'B';
  if (a >= 1e6) return '$' + (v / 1e6).toFixed(1) + 'M';
  if (a >= 1e3) return '$' + (v / 1e3).toFixed(0) + 'K';
  return '$' + v.toFixed(0);
}

function fmtHeadlineBillions(v) {
  if (v == null || !Number.isFinite(v)) return '—';
  if (Math.abs(v) >= 1e9) return '$' + (v / 1e9).toFixed(0) + ' Billion';
  return fmt$(v);
}

const fmtN = v => v == null ? '—' : v.toLocaleString();
const fmtP = v => v == null || isNaN(v) ? '—' : (v * 100).toFixed(1) + '%';
const sum = (a, k) => a.reduce((s, d) => s + (d[k] || 0), 0);

function sumNullable(arr, key) {
  let hasValue = false;
  let total = 0;
  for (const row of arr) {
    const val = row[key];
    if (typeof val === 'number' && Number.isFinite(val)) {
      total += val;
      hasValue = true;
    }
  }
  return hasValue ? total : null;
}

function groupBy(arr, key) {
  const m = {};
  arr.forEach(d => { const k = d[key] || 'Unknown'; (m[k] = m[k] || []).push(d); });
  return m;
}

function topN(obj, n, fn) {
  return Object.entries(obj).map(([k, v]) => ({ key: k, value: fn(v) }))
    .sort((a, b) => b.value - a.value).slice(0, n);
}

// ── Navigation ─────────────────────────────────────────────────────
function setSidebarOpen(isOpen) {
  const sidebar = document.getElementById('sidebar');
  if (!sidebar) return;
  sidebar.classList.toggle('open', isOpen);
  document.body.classList.toggle('sidebar-open', isOpen);
}

function navigate(page) {
  currentPage = page;
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  document.getElementById('page-' + page)?.classList.add('active');
  document.querySelector(`.nav-item[data-page="${page}"]`)?.classList.add('active');
  setSidebarOpen(false);
  window.scrollTo({ top: 0, behavior: 'smooth' });
  setTimeout(() => renderPage(page), 80);
}

// ── Filters ────────────────────────────────────────────────────────
function initFilters() {
  const sectors = [...new Set(PROJECTS.map(p => p.sector).filter(Boolean))].sort();
  const sel = document.getElementById('filterSector');
  sectors.forEach(s => { const o = document.createElement('option'); o.value = s; o.textContent = s; sel.appendChild(o); });

  const statuses = [...new Set(PROJECTS.map(p => p.status).filter(Boolean))].sort();
  const ssel = document.getElementById('filterStatus');
  statuses.forEach(s => {
    const o = document.createElement('option');
    o.value = s;
    o.textContent = formatStatusLabel(s);
    ssel.appendChild(o);
  });

  const years = [...new Set(PROJECTS.map(p => p.year).filter(Boolean))].sort((a, b) => a - b);
  filters.yearMin = years[0]; filters.yearMax = years[years.length - 1];
  const ymin = document.getElementById('filterYearMin'), ymax = document.getElementById('filterYearMax');
  years.forEach(y => {
    const o1 = document.createElement('option'); o1.value = y; o1.textContent = y; ymin.appendChild(o1);
    const o2 = document.createElement('option'); o2.value = y; o2.textContent = y; ymax.appendChild(o2);
  });
  ymin.value = filters.yearMin; ymax.value = filters.yearMax;

  document.getElementById('filterType').addEventListener('change', e => { filters.type = e.target.value; render(); });
  document.getElementById('filterSector').addEventListener('change', e => { filters.sector = e.target.value; render(); });
  document.getElementById('filterStatus').addEventListener('change', e => { filters.status = e.target.value; render(); });
  ymin.addEventListener('change', e => { filters.yearMin = +e.target.value; render(); });
  ymax.addEventListener('change', e => { filters.yearMax = +e.target.value; render(); });
  document.getElementById('filterReset').addEventListener('click', () => {
    filters = { type: 'all', sector: 'all', status: 'all', yearMin: years[0], yearMax: years[years.length - 1] };
    document.getElementById('filterType').value = 'all';
    document.getElementById('filterSector').value = 'all';
    document.getElementById('filterStatus').value = 'all';
    ymin.value = years[0]; ymax.value = years[years.length - 1];
    render();
  });
}

function render() { renderPage(currentPage); }

function showActiveFilters(id) {
  const el = document.getElementById(id);
  if (!el) return;
  const active = [];
  if (filters.type !== 'all') active.push('Type: ' + filters.type);
  if (filters.sector !== 'all') active.push('Sector: ' + filters.sector);
  if (filters.status !== 'all') active.push('Status: ' + formatStatusLabel(filters.status));
  const yrs = [...new Set(PROJECTS.map(p => p.year).filter(Boolean))].sort((a, b) => a - b);
  if (filters.yearMin > yrs[0] || filters.yearMax < yrs[yrs.length - 1]) {
    active.push(filters.yearMin + '–' + filters.yearMax);
  }
  if (!active.length) { el.style.display = 'none'; return; }
  el.style.display = 'flex';
  el.textContent = '';
  const label = document.createElement('span');
  label.className = 'label';
  label.textContent = 'Filters:';
  el.appendChild(label);
  active.forEach(item => {
    const pill = document.createElement('span');
    pill.className = 'filter-pill';
    pill.textContent = item;
    el.appendChild(pill);
  });
}

function renderStaticHeadlineSummary() {
  const allCommitted = sum(PROJECTS, 'committed_usd');
  const dfRows = PROJECTS.filter(x => x.finance_type === 'DF');
  const fdiRows = PROJECTS.filter(x => x.finance_type === 'FDI');
  const dfCommitted = sum(dfRows, 'committed_usd');
  const fdiCommitted = sum(fdiRows, 'committed_usd');

  const headlineEl = document.getElementById('heroHeadlineAmount');
  if (headlineEl) headlineEl.textContent = fmtHeadlineBillions(allCommitted);

  const ctaDf = document.getElementById('ctaDfSummary');
  if (ctaDf) {
    ctaDf.textContent =
      `${fmtN(dfRows.length)} projects · ${fmt$(dfCommitted)} committed (nominal USD) · ` +
      'Spatial distribution, sector trends, and delivery analysis of Chinese official flows.';
  }

  const ctaFdi = document.getElementById('ctaFdiSummary');
  if (ctaFdi) {
    ctaFdi.textContent =
      `${fmtN(fdiRows.length)} deals · ${fmt$(fdiCommitted)} in value (nominal USD) · ` +
      'Explore regional CAPEX aggregates, sector concentration, and the largest deals.';
  }
}

function renderPage(p) {
  if (p === 'home') renderHome();
  else if (p === 'df') renderDF();
  else if (p === 'fdi') renderFDI();
}

// ════════════════════════════════════════════════════════════════════
// HOME
// ════════════════════════════════════════════════════════════════════
function renderHome() {
  const d = filtered();
  const committed = sum(d, 'committed_usd');
  const disbursed = sumNullable(d, 'disbursed_usd');
  const dfN = d.filter(x => x.finance_type === 'DF').length;
  const fdiN = d.filter(x => x.finance_type === 'FDI').length;
  const rate = disbursed != null && committed > 0 ? disbursed / committed : null;
  const yrs = new Set(d.map(x => x.year).filter(Boolean));
  const secGrp = groupBy(d, 'sector');
  const top3 = topN(secGrp, 3, a => sum(a, 'committed_usd'));

  document.getElementById('heroStats').innerHTML = [
    [fmt$(committed), 'Committed (Nominal)'],
    [disbursed != null ? fmt$(disbursed) : 'N/A', 'Disbursed'],
    [fmtN(d.length), 'Projects'],
    [String(yrs.size), 'Years'],
  ].map(([n, l]) => `<div class="hero-stat-item"><div class="hero-stat-number">${escapeHtml(n)}</div><div class="hero-stat-label">${escapeHtml(l)}</div></div>`).join('');

  const realizationSentence = rate != null
    ? `The overall realization rate — the ratio of disbursed to committed capital — stands at <span class="stat">${escapeHtml(fmtP(rate))}</span>.`
    : 'Project-level disbursement figures are not reported in AidData GCDF v3.0 or CGIT, so realization rate is reported as N/A rather than estimated.';

  const deliveryCallout = rate != null
    ? `<div class="callout ${rate >= 0.7 ? 'green' : 'red'}">
        <strong>${rate >= 0.7 ? 'Strong delivery:' : 'Delivery gap:'}</strong>
        ${rate >= 0.7
        ? 'The high realization rate suggests that most committed funds have reached their intended recipients.'
        : 'A significant portion of committed capital has not been disbursed, suggesting delivery challenges across the portfolio.'}
      </div>`
    : `<div class="callout">
        <strong>Currency &amp; coverage note:</strong>
        Project-level totals are reported in nominal USD at commitment. Disbursement values remain null where primary sources do not publish disbursement schedules.
      </div>`;

  const top3Html = top3.map(s => escapeHtml(s.key)).join(', ') || '—';

  document.getElementById('homeNarrative').innerHTML = `
    <p class="narrative">
      <strong>Since 2000, <span class="stat">${escapeHtml(fmtN(d.length))}</span> Chinese-financed projects</strong> totaling
      <span class="stat">${escapeHtml(fmt$(committed))}</span> in commitments (nominal USD) have been tracked across Indonesia.
      Of these, ${escapeHtml(fmtN(dfN))} are development finance and ${escapeHtml(fmtN(fdiN))} are direct investments.
      ${realizationSentence}
    </p>
    ${deliveryCallout}
    <p class="narrative">
      The largest sectors by capital allocation are <strong>${top3Html}</strong>,
      which together account for ${escapeHtml(fmtP(top3.reduce((s, x) => s + x.value, 0) / (committed || 1)))} of total commitments.
    </p>
  `;

  document.getElementById('homeKpis').innerHTML = [
    ['Total Projects', fmtN(d.length)],
    ['Committed', fmt$(committed)],
    ['Disbursed', disbursed != null ? fmt$(disbursed) : 'N/A'],
    ['Realization', rate != null ? fmtP(rate) : 'N/A'],
    ['Sectors', String(Object.keys(secGrp).length)],
  ].map(([l, v]) => `<div class="kpi-card"><div class="kpi-label">${escapeHtml(l)}</div><div class="kpi-value">${escapeHtml(v)}</div></div>`).join('');

  // Year chart
  const yg = groupBy(d, 'year');
  const sortY = Object.keys(yg).map(Number).filter(Number.isFinite).sort((a, b) => a - b);
  Plotly.newPlot('homeYearChart', [{
    x: sortY, y: sortY.map(y => sum(yg[y], 'committed_usd')),
    type: 'bar', marker: { color: C.gold, opacity: .75 },
    hovertemplate: '%{x}: %{customdata}<extra></extra>',
    customdata: sortY.map(y => fmt$(sum(yg[y], 'committed_usd'))),
  }], {
    ...LAYOUT_BASE,
    xaxis: { gridcolor: 'transparent', linecolor: C.border, dtick: 5 },
    yaxis: { gridcolor: C.border, linecolor: C.border, zeroline: false },
  }, CFG);

  // Sector chart — horizontal bar
  const secTop = topN(secGrp, 8, a => sum(a, 'committed_usd'));
  Plotly.newPlot('homeSectorChart', [{
    y: secTop.map(s => s.key).reverse(),
    x: secTop.map(s => s.value).reverse(),
    type: 'bar', orientation: 'h',
    marker: { color: PALETTE.slice(0, secTop.length).reverse(), opacity: .8 },
    hovertemplate: '%{y}<br>%{customdata}<extra></extra>',
    customdata: secTop.map(s => fmt$(s.value)).reverse(),
  }], {
    ...LAYOUT_BASE,
    margin: { t: 10, b: 35, l: 180, r: 20 },
    xaxis: { gridcolor: C.border, zeroline: false },
    yaxis: { automargin: true },
  }, CFG);
}

// ════════════════════════════════════════════════════════════════════
// DEVELOPMENT FINANCE
// ════════════════════════════════════════════════════════════════════
function renderDF() {
  const d = filtered().filter(x => x.finance_type === 'DF');
  showActiveFilters('dfActiveFilters');

  const committed = sum(d, 'committed_usd');
  const disbursed = sumNullable(d, 'disbursed_usd');
  const rate = disbursed != null && committed > 0 ? disbursed / committed : null;
  const statusGrp = groupBy(d, 'status');
  const done = d.filter(x => ['operational', 'completion', 'completed'].includes(String(x.status || '').toLowerCase())).length;

  document.getElementById('dfKpis').innerHTML = [
    ['Projects', fmtN(d.length)],
    ['Committed', fmt$(committed)],
    ['Disbursed', disbursed != null ? fmt$(disbursed) : 'N/A'],
    ['Realization', rate != null ? fmtP(rate) : 'N/A', rate == null ? 'neutral' : (rate >= 0.7 ? 'positive' : 'negative')],
    ['Operational', fmtN(done), 'neutral', d.length > 0 ? fmtP(done / d.length) + ' of total' : ''],
  ].map(([l, v, cls, delta]) =>
    `<div class="kpi-card"><div class="kpi-label">${escapeHtml(l)}</div><div class="kpi-value">${escapeHtml(v)}</div>${delta ? `<div class="kpi-delta ${escapeHtml(cls || '')}">${escapeHtml(delta)}</div>` : ''}</div>`
  ).join('');

  // Narrative
  const peakYear = d.length ? (() => {
    const yg = groupBy(d, 'year');
    let max = 0, my = 0;
    Object.entries(yg).forEach(([y, arr]) => { const s = sum(arr, 'committed_usd'); if (s > max) { max = s; my = y; } });
    return { year: my, val: max };
  })() : { year: 0, val: 0 };

  document.getElementById('dfNarrative').innerHTML = `
    <div class="callout">
      <strong>Peak year: ${escapeHtml(String(peakYear.year))}</strong> with ${escapeHtml(fmt$(peakYear.val))} in new commitments (nominal USD).
      The portfolio spans ${escapeHtml(String(Object.keys(groupBy(d, 'sector')).length))} sectors, with
      ${escapeHtml(fmtN(done))} of ${escapeHtml(fmtN(d.length))} projects reaching operational completion.
    </div>
  `;

  // ═══ Committed (and Disbursed if reported) trend — area chart ═══
  const yg = groupBy(d, 'year');
  const years = Object.keys(yg).map(Number).filter(Number.isFinite).sort((a, b) => a - b);
  const trendTraces = [
    {
      x: years, y: years.map(y => sum(yg[y], 'committed_usd')), name: 'Committed',
      type: 'scatter', mode: 'lines', fill: 'tozeroy',
      line: { color: C.gold, width: 2 }, fillcolor: 'rgba(181,137,0,.12)',
      hovertemplate: '%{x}: %{customdata}<extra>Committed</extra>',
      customdata: years.map(y => fmt$(sum(yg[y], 'committed_usd'))),
    },
  ];
  if (disbursed != null) {
    trendTraces.push({
      x: years, y: years.map(y => sumNullable(yg[y], 'disbursed_usd')), name: 'Disbursed',
      type: 'scatter', mode: 'lines', fill: 'tozeroy',
      line: { color: C.green, width: 2 }, fillcolor: 'rgba(96,139,78,.12)',
      hovertemplate: '%{x}: %{customdata}<extra>Disbursed</extra>',
      customdata: years.map(y => fmt$(sumNullable(yg[y], 'disbursed_usd'))),
    });
  }
  Plotly.newPlot('dfTrendChart', trendTraces, {
    ...LAYOUT_BASE, margin: { t: 10, b: 40, l: 55, r: 20 },
    xaxis: { gridcolor: 'transparent', linecolor: C.border },
    yaxis: { gridcolor: C.border, zeroline: false },
    legend: { orientation: 'h', y: 1.08, x: 0.5, xanchor: 'center', font: { size: 11 } },
  }, CFG);

  // ═══ Sector bar ═══
  const secGrp = groupBy(d, 'sector');
  const secTop = topN(secGrp, 10, a => sum(a, 'committed_usd'));
  Plotly.newPlot('dfSectorBar', [{
    y: secTop.map(s => s.key).reverse(),
    x: secTop.map(s => s.value).reverse(),
    type: 'bar', orientation: 'h',
    marker: { color: PALETTE.slice(0, secTop.length).reverse(), opacity: .8 },
    hovertemplate: '%{y}<br>%{customdata}<extra></extra>',
    customdata: secTop.map(s => fmt$(s.value)).reverse(),
  }], {
    ...LAYOUT_BASE, margin: { t: 10, b: 35, l: 190, r: 20 },
    xaxis: { gridcolor: C.border, zeroline: false },
    yaxis: { automargin: true },
  }, CFG);

  // ═══ Sector pie ═══
  Plotly.newPlot('dfSectorPie', [{
    labels: secTop.map(s => s.key), values: secTop.map(s => s.value),
    type: 'pie', hole: .42,
    marker: { colors: PALETTE },
    textinfo: 'percent', textfont: { size: 10 },
    hovertemplate: '%{label}<br>%{value:$,.0f}<br>%{percent}<extra></extra>',
  }], {
    ...LAYOUT_BASE, margin: { t: 10, b: 10, l: 10, r: 10 },
    legend: { font: { size: 9 }, orientation: 'h', y: -0.2 },
  }, CFG);

  // ═══ Status bar ═══
  const statKeys = Object.keys(statusGrp).sort();
  const statLabels = statKeys.map(s => formatStatusLabel(s));
  const statColors = statKeys.map(s => STATUS_COLORS[String(s).toLowerCase()] || C.muted);
  Plotly.newPlot('dfStatusChart', [{
    y: statLabels, x: statKeys.map(s => statusGrp[s].length),
    type: 'bar', orientation: 'h',
    marker: { color: statColors, opacity: .8 },
    text: statKeys.map(s => statusGrp[s].length), textposition: 'outside',
    textfont: { size: 11, color: C.text },
    hovertemplate: '%{y}: %{x} projects<extra></extra>',
  }], {
    ...LAYOUT_BASE, margin: { t: 10, b: 35, l: 155, r: 45 },
    xaxis: { gridcolor: C.border, zeroline: false },
    yaxis: { automargin: true },
  }, CFG);

  // ═══ Status × Year — STACKED BAR ═══
  const orderedStatuses = [
    ...STATUS_ORDER.filter(s => statusGrp[s]),
    ...statKeys.filter(s => !STATUS_ORDER.includes(s)),
  ];
  const traces = orderedStatuses.map(s => ({
    x: years, y: years.map(y => d.filter(p => p.status === s && p.year === y).length),
    name: formatStatusLabel(s), type: 'bar',
    marker: { color: STATUS_COLORS[String(s).toLowerCase()] || C.muted, opacity: .8 },
    hovertemplate: formatStatusLabel(s) + '<br>%{x}: %{y} projects<extra></extra>',
  }));
  Plotly.newPlot('dfStatusYearChart', traces, {
    ...LAYOUT_BASE, margin: { t: 10, b: 40, l: 40, r: 20 },
    barmode: 'stack',
    xaxis: { gridcolor: 'transparent', linecolor: C.border, dtick: 5 },
    yaxis: { gridcolor: C.border, zeroline: false, title: 'Projects' },
    legend: { font: { size: 9 }, orientation: 'h', y: 1.12, x: .5, xanchor: 'center' },
  }, CFG);

  // ═══ Spatial narrative ═══
  const topProv = [...DF_REPORT_PROVINCES].sort((a, b) => b.project_value_2024_usd_b - a.project_value_2024_usd_b);
  const topPC = DF_REPORT_PROVINCES
    .filter(p => typeof p.per_capita_2024_usd === 'number' && Number.isFinite(p.per_capita_2024_usd))
    .sort((a, b) => b.per_capita_2024_usd - a.per_capita_2024_usd);

  document.getElementById('dfSpatialNarrative').innerHTML = `
    <p class="narrative">
      By dollar value (constant 2024 USD, AidData et al. 2025 report), <strong>${escapeHtml(topProv[0]?.province_name)}</strong> leads with
      <span class="stat">$${escapeHtml(topProv[0]?.project_value_2024_usd_b.toFixed(2))}B</span>,
      followed by ${escapeHtml(topProv[1]?.province_name)} and ${escapeHtml(topProv[2]?.province_name)}.
      On a per-capita basis,
      <strong>${escapeHtml(topPC[0]?.province_name)}</strong> tops the list at
      <span class="stat">$${escapeHtml(topPC[0]?.per_capita_2024_usd.toFixed(0))}</span> per person.
    </p>
  `;

  // ═══ Map ═══
  renderDFMap();

  // ═══ Region bar ═══
  const regionGrp = {};
  DF_REPORT_PROVINCES.forEach(p => {
    if (!regionGrp[p.region]) regionGrp[p.region] = { count: 0, value: 0 };
    regionGrp[p.region].count += p.project_count;
    regionGrp[p.region].value += p.project_value_2024_usd_b;
  });
  const regions = Object.entries(regionGrp).sort((a, b) => b[1].value - a[1].value);
  Plotly.newPlot('dfRegionBar', [{
    x: regions.map(([r]) => r), y: regions.map(([, v]) => v.value),
    type: 'bar',
    marker: { color: PALETTE.slice(0, regions.length), opacity: .8 },
    text: regions.map(([, v]) => '$' + v.value.toFixed(1) + 'B'), textposition: 'outside',
    textfont: { size: 10, color: C.text },
    hovertemplate: '%{x}<br>%{text}<br>%{customdata} projects<extra></extra>',
    customdata: regions.map(([, v]) => v.count),
  }], {
    ...LAYOUT_BASE,
    xaxis: { gridcolor: 'transparent' },
    yaxis: { gridcolor: C.border, zeroline: false, title: 'Value (2024 USD B)' },
  }, CFG);

  // ═══ Province table ═══
  renderDFTable();

  // ═══ Sector × Year — STACKED AREA ═══
  const topSectors = topN(secGrp, 6, a => sum(a, 'committed_usd')).map(s => s.key);
  const areaTraces = topSectors.map((sec, i) => ({
    x: years,
    y: years.map(y => sum(d.filter(p => p.sector === sec && p.year === y), 'committed_usd')),
    name: sec, type: 'scatter', mode: 'lines', stackgroup: 'one',
    line: { color: PALETTE[i], width: 0 },
    fillcolor: PALETTE[i] + 'AA',
    hovertemplate: sec + '<br>%{x}: %{customdata}<extra></extra>',
    customdata: years.map(y => fmt$(sum(d.filter(p => p.sector === sec && p.year === y), 'committed_usd'))),
  }));
  Plotly.newPlot('dfSectorTrendChart', areaTraces, {
    ...LAYOUT_BASE, margin: { t: 10, b: 40, l: 55, r: 20 },
    xaxis: { gridcolor: 'transparent', linecolor: C.border },
    yaxis: { gridcolor: C.border, zeroline: false, title: 'USD' },
    legend: { font: { size: 10 }, orientation: 'h', y: 1.12, x: .5, xanchor: 'center' },
  }, CFG);
}

// ════════════════════════════════════════════════════════════════════
// FDI
// ════════════════════════════════════════════════════════════════════
function renderFDI() {
  const d = filtered().filter(x => x.finance_type === 'FDI');
  showActiveFilters('fdiActiveFilters');

  const total = sum(d, 'committed_usd');
  const avg = d.length > 0 ? total / d.length : 0;
  const secGrp = groupBy(d, 'sector');
  const topSec = topN(secGrp, 1, a => sum(a, 'committed_usd'))[0];

  document.getElementById('fdiKpis').innerHTML = [
    ['Deals', fmtN(d.length)],
    ['Total Value', fmt$(total)],
    ['Avg Deal', fmt$(avg)],
    ['Top Sector', topSec ? topSec.key : '—'],
    ['Sectors', String(Object.keys(secGrp).length)],
  ].map(([l, v]) => `<div class="kpi-card"><div class="kpi-label">${escapeHtml(l)}</div><div class="kpi-value" ${l === 'Top Sector' ? 'style="font-size:1rem"' : ''}>${escapeHtml(v)}</div></div>`).join('');

  const topDeal = d.length ? [...d].sort((a, b) => (b.committed_usd || 0) - (a.committed_usd || 0))[0] : null;
  document.getElementById('fdiNarrative').innerHTML = `
    <div class="callout">
      ${topDeal
      ? `The largest single deal is <strong>${escapeHtml(topDeal.project_name)}</strong> (${escapeHtml(String(topDeal.year || '—'))}) at <strong>${escapeHtml(fmt$(topDeal.committed_usd))}</strong> in the ${escapeHtml(topDeal.sector || 'Unknown')} sector.`
      : 'No deals match current filters.'}
    </div>
  `;

  // ═══ Map ═══
  renderFDIMap(d);

  // ═══ Sector bar ═══
  const secTop = topN(secGrp, 10, a => sum(a, 'committed_usd'));
  Plotly.newPlot('fdiSectorChart', [{
    y: secTop.map(s => s.key).reverse(),
    x: secTop.map(s => s.value).reverse(),
    type: 'bar', orientation: 'h',
    marker: { color: PALETTE.slice(0, secTop.length).reverse(), opacity: .8 },
    text: secTop.map(s => fmt$(s.value)).reverse(), textposition: 'outside', textfont: { size: 10 },
    hovertemplate: '%{y}<br>%{customdata}<extra></extra>',
    customdata: secTop.map(s => fmt$(s.value)).reverse(),
  }], {
    ...LAYOUT_BASE, margin: { t: 10, b: 35, l: 100, r: 70 },
    xaxis: { gridcolor: C.border, zeroline: false },
    yaxis: { automargin: true },
  }, CFG);

  // ═══ Year dual-axis ═══
  const yg = groupBy(d, 'year');
  const years = Object.keys(yg).map(Number).filter(Number.isFinite).sort((a, b) => a - b);
  Plotly.newPlot('fdiYearChart', [
    {
      x: years, y: years.map(y => yg[y].length), name: 'Deals', type: 'bar',
      marker: { color: C.gold, opacity: .6 }, yaxis: 'y',
      hovertemplate: '%{x}: %{y} deals<extra>Count</extra>',
    },
    {
      x: years, y: years.map(y => sum(yg[y], 'committed_usd')), name: 'Value', type: 'scatter',
      mode: 'lines+markers', line: { color: C.green, width: 2.5 }, marker: { size: 4 },
      yaxis: 'y2',
      hovertemplate: '%{x}: %{customdata}<extra>Value</extra>',
      customdata: years.map(y => fmt$(sum(yg[y], 'committed_usd'))),
    },
  ], {
    ...LAYOUT_BASE,
    xaxis: { gridcolor: 'transparent', linecolor: C.border },
    yaxis: { gridcolor: C.border, zeroline: false, title: 'Deals', side: 'left' },
    yaxis2: { overlaying: 'y', side: 'right', zeroline: false, gridcolor: 'transparent', title: 'USD' },
    legend: { orientation: 'h', y: 1.1, x: .5, xanchor: 'center', font: { size: 11 } },
  }, CFG);

  // ═══ Sector evolution — stacked area ═══
  const topSectors = topN(secGrp, 6, a => sum(a, 'committed_usd')).map(s => s.key);
  const areaTraces = topSectors.map((sec, i) => ({
    x: years,
    y: years.map(y => sum(d.filter(p => p.sector === sec && p.year === y), 'committed_usd')),
    name: sec, type: 'scatter', mode: 'lines', stackgroup: 'one',
    line: { color: PALETTE[i], width: 0 },
    fillcolor: PALETTE[i] + 'AA',
    hovertemplate: sec + '<br>%{x}: %{customdata}<extra></extra>',
    customdata: years.map(y => fmt$(sum(d.filter(p => p.sector === sec && p.year === y), 'committed_usd'))),
  }));
  Plotly.newPlot('fdiSectorTrendChart', areaTraces, {
    ...LAYOUT_BASE, margin: { t: 10, b: 40, l: 55, r: 20 },
    xaxis: { gridcolor: 'transparent', linecolor: C.border },
    yaxis: { gridcolor: C.border, zeroline: false, title: 'USD' },
    legend: { font: { size: 10 }, orientation: 'h', y: 1.12, x: .5, xanchor: 'center' },
  }, CFG);

  // ═══ Deals table ═══
  renderFDITable(d);

  // ═══ Region bar (cited aggregate table, never synthetic coords) ═══
  renderFDIRegion();

  // ═══ Top deals narrative ═══
  const top3 = [...d].sort((a, b) => (b.committed_usd || 0) - (a.committed_usd || 0)).slice(0, 3);
  document.getElementById('fdiDealsNarrative').innerHTML = top3.length ? `
    <p class="narrative">
      The three largest deals account for
      <span class="stat">${escapeHtml(fmt$(top3.reduce((s, x) => s + (x.committed_usd || 0), 0)))}</span>
      — ${escapeHtml(fmtP(top3.reduce((s, x) => s + (x.committed_usd || 0), 0) / (total || 1)))} of total FDI value.
      ${top3[0].sector === 'Metals' ? "Metals dominates the top tier, reflecting Indonesia's nickel processing boom." : ''}
    </p>
  ` : '';
}

// ════════════════════════════════════════════════════════════════════
// MAPS
// ════════════════════════════════════════════════════════════════════
function renderDFMap() {
  if (!dfMap) {
    dfMap = L.map('dfMap', { center: [-2.5, 118], zoom: 5, zoomControl: true, scrollWheelZoom: false });
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap', maxZoom: 12
    }).addTo(dfMap);
  }
  dfMarkers.forEach(m => dfMap.removeLayer(m)); dfMarkers = [];

  DF_REPORT_PROVINCES.forEach(p => {
    const c = PROVINCE_COORDS[p.province_name];
    if (!c || p.project_value_2024_usd_b <= 0) return;
    const r = Math.max(6, Math.sqrt(p.project_value_2024_usd_b * 1e9) / 18000);
    const m = L.circleMarker(c, {
      radius: Math.min(r, 32), fillColor: C.gold, color: '#8B6914',
      weight: 1, opacity: .8, fillOpacity: .45,
    }).addTo(dfMap);
    const perCapitaText = typeof p.per_capita_2024_usd === 'number' && Number.isFinite(p.per_capita_2024_usd)
      ? `$${p.per_capita_2024_usd.toFixed(0)} per capita`
      : 'Per capita: missing population data';
    m.bindPopup(
      `<strong>${escapeHtml(p.province_name)}</strong><br>` +
      `<span style="color:${C.muted}">${escapeHtml(p.region)}</span><br>` +
      `${escapeHtml(String(p.project_count))} projects · $${escapeHtml(p.project_value_2024_usd_b.toFixed(2))}B (2024 USD)<br>` +
      `${escapeHtml(perCapitaText)}`
    );
    dfMarkers.push(m);
  });
  setTimeout(() => dfMap.invalidateSize(), 200);
}

function renderFDIMap(data) {
  if (!fdiMap) {
    fdiMap = L.map('fdiMap', { center: [-2.5, 118], zoom: 5, zoomControl: true, scrollWheelZoom: false });
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap', maxZoom: 12
    }).addTo(fdiMap);
  }
  fdiMarkers.forEach(m => fdiMap.removeLayer(m)); fdiMarkers = [];

  const verifiedDeals = data.filter(d => isValidCoordPair(d.latitude, d.longitude));
  const subtitleEl = document.getElementById('fdiMapSubtitle');
  const sourceEl = document.getElementById('fdiMapSource');

  if (verifiedDeals.length > 0) {
    const sectorColors = {
      'Metals': '#608B4E', 'Energy': '#D75F5F', 'Transport': '#4A7FB5',
      'Technology': '#7B68A8', 'Finance': '#B58900', 'Real Estate': '#2D9C8F',
      'Agriculture': '#6B8E23', 'Logistics': '#D87F33', 'Chemicals': '#A0522D', 'Other': '#928374'
    };
    if (subtitleEl) subtitleEl.textContent = 'Verified geocoded FDI deals (nominal USD)';
    if (sourceEl) sourceEl.textContent = 'Source: China Global Investment Tracker (verified coordinates only)';

    verifiedDeals.forEach(d => {
      const v = d.committed_usd || 0;
      const r = Math.max(5, Math.min(Math.sqrt(v) / 12000, 28));
      const col = sectorColors[d.sector] || C.green;
      const m = L.circleMarker([d.latitude, d.longitude], {
        radius: r, fillColor: col, color: col,
        weight: 1.5, opacity: .9, fillOpacity: .5,
      }).addTo(fdiMap);
      m.bindPopup(
        `<strong style="font-size:12px">${escapeHtml(d.project_name || 'Unnamed')}</strong><br>` +
        `<span style="color:${C.muted}">${escapeHtml(d.sector || '—')} · ${escapeHtml(String(d.year || '—'))}</span><br>` +
        `Value: ${escapeHtml(fmt$(v))}<br>` +
        `Status: ${escapeHtml(formatStatusLabel(d.status))}`
      );
      fdiMarkers.push(m);
    });
  } else if (typeof FDI_REPORT_REGIONS !== 'undefined') {
    if (subtitleEl) {
      subtitleEl.textContent =
        'Regional CAPEX aggregates (constant 2024 USD billions); project-level CGIT records lack verified coordinates';
    }
    if (sourceEl) {
      sourceEl.textContent =
        'Source: AidData et al. (June 2025), regional CAPEX aggregates in constant 2024 USD ($13.92B not geographically specified)';
    }

    FDI_REPORT_REGIONS.forEach(r => {
      const c = REGION_COORDS[r.region];
      if (!c) return;
      const radius = Math.max(8, Math.min(Math.sqrt(r.china_capex_2024usd_b * 1e9) / 14000, 34));
      const m = L.circleMarker(c, {
        radius, fillColor: C.green, color: '#3E6031',
        weight: 1.5, opacity: .85, fillOpacity: .45,
      }).addTo(fdiMap);
      const share = r.all_source_capex_2024usd_b > 0
        ? ((r.china_capex_2024usd_b / r.all_source_capex_2024usd_b) * 100).toFixed(1) + '%'
        : '—';
      m.bindPopup(
        `<strong>${escapeHtml(r.region)}</strong><br>` +
        `<span style="color:${C.muted}">${escapeHtml(r.included_provinces)}</span><br>` +
        `China CAPEX: $${escapeHtml(r.china_capex_2024usd_b.toFixed(2))}B (2024 USD)<br>` +
        `All-source CAPEX: $${escapeHtml(r.all_source_capex_2024usd_b.toFixed(2))}B (${escapeHtml(share)} China share)`
      );
      fdiMarkers.push(m);
    });
  }

  setTimeout(() => fdiMap.invalidateSize(), 200);
}

// ════════════════════════════════════════════════════════════════════
// TABLES
// ════════════════════════════════════════════════════════════════════
function renderDFTable() {
  const tbody = document.getElementById('dfProvinceTableBody');
  const sorted = [...DF_REPORT_PROVINCES].sort((a, b) => b.project_value_2024_usd_b - a.project_value_2024_usd_b);
  tbody.innerHTML = sorted.map(p => {
    const hasPerCapita = typeof p.per_capita_2024_usd === 'number' && Number.isFinite(p.per_capita_2024_usd);
    const perCapitaCell = hasPerCapita ? '$' + p.per_capita_2024_usd.toFixed(0) : 'Missing population data';
    const perCapitaSort = hasPerCapita ? String(p.per_capita_2024_usd) : '';
    return `<tr>
      <td>${escapeHtml(p.region)}</td>
      <td><strong>${escapeHtml(p.province_name)}</strong></td>
      <td class="number" data-sort-value="${escapeHtml(String(p.project_count))}">${escapeHtml(String(p.project_count))}</td>
      <td class="number" data-sort-value="${escapeHtml(String(p.project_value_2024_usd_b))}">$${escapeHtml(p.project_value_2024_usd_b.toFixed(2))}B</td>
      <td class="number" data-sort-value="${escapeHtml(perCapitaSort)}">${escapeHtml(perCapitaCell)}</td>
    </tr>`;
  }).join('');
}

function renderFDITable(data) {
  const tbody = document.getElementById('fdiDealsTableBody');
  const sorted = [...data].sort((a, b) => (b.committed_usd || 0) - (a.committed_usd || 0));
  tbody.innerHTML = sorted.map(d => {
    const yearSort = d.year != null ? String(d.year) : '';
    const amountSort = typeof d.committed_usd === 'number' && Number.isFinite(d.committed_usd) ? String(d.committed_usd) : '';
    return `<tr>
      <td class="number" data-sort-value="${escapeHtml(yearSort)}">${escapeHtml(d.year != null ? String(d.year) : '—')}</td>
      <td>${escapeHtml(d.project_name || 'Unnamed')}</td>
      <td>${escapeHtml(d.sector || '—')}</td>
      <td class="number" data-sort-value="${escapeHtml(amountSort)}"><strong>${escapeHtml(fmt$(d.committed_usd))}</strong></td>
      <td>${escapeHtml(formatStatusLabel(d.status))}</td>
    </tr>`;
  }).join('');
}

function renderFDIRegion() {
  if (typeof FDI_REPORT_REGIONS === 'undefined' || !FDI_REPORT_REGIONS.length) return;
  const regions = [...FDI_REPORT_REGIONS].sort((a, b) => b.china_capex_2024usd_b - a.china_capex_2024usd_b);
  Plotly.newPlot('fdiRegionChart', [{
    x: regions.map(r => r.region),
    y: regions.map(r => r.china_capex_2024usd_b),
    type: 'bar',
    marker: {
      color: regions.map((r, i) => r.region === 'Not Specified' ? C.muted : PALETTE[i % PALETTE.length]),
      opacity: .8,
    },
    text: regions.map(r => '$' + r.china_capex_2024usd_b.toFixed(1) + 'B'),
    textposition: 'outside',
    textfont: { size: 10 },
    hovertemplate: '%{x}<br>China CAPEX: $%{y:.2f}B (2024 USD)<br>%{customdata}<extra></extra>',
    customdata: regions.map(r => r.included_provinces),
  }], {
    ...LAYOUT_BASE,
    xaxis: { gridcolor: 'transparent' },
    yaxis: { gridcolor: C.border, zeroline: false, title: 'China CAPEX (2024 USD B)' },
  }, CFG);
}

// ════════════════════════════════════════════════════════════════════
// TABLE SORTING
// ════════════════════════════════════════════════════════════════════
function initSorting() {
  document.querySelectorAll('.data-table').forEach(table => {
    table.querySelectorAll('thead th[data-sort]').forEach(th => {
      th.addEventListener('click', () => {
        const tbody = table.querySelector('tbody');
        const rows = Array.from(tbody.querySelectorAll('tr'));
        const idx = Array.from(th.parentElement.children).indexOf(th);
        const asc = th.classList.contains('sort-asc');
        table.querySelectorAll('th').forEach(h => h.classList.remove('sort-asc', 'sort-desc'));
        th.classList.add(asc ? 'sort-desc' : 'sort-asc');
        const dir = asc ? -1 : 1;
        rows.sort((a, b) => {
          const cellA = a.children[idx];
          const cellB = b.children[idx];
          return compareSortValues(
            cellA?.textContent.trim() || '',
            cellB?.textContent.trim() || '',
            cellA?.dataset?.sortValue,
            cellB?.dataset?.sortValue,
            dir
          );
        });
        rows.forEach(r => tbody.appendChild(r));
      });
    });
  });
}

// ════════════════════════════════════════════════════════════════════
// UI
// ════════════════════════════════════════════════════════════════════
function toggleCollapsible(trigger) {
  trigger.classList.toggle('open');
  trigger.nextElementSibling.classList.toggle('open');
}

function initScroll() {
  const bar = document.getElementById('scrollProgress');
  window.addEventListener('scroll', () => {
    const pct = document.documentElement.scrollHeight - window.innerHeight;
    bar.style.transform = `scaleX(${pct > 0 ? window.scrollY / pct : 0})`;
  });
}

// ════════════════════════════════════════════════════════════════════
// INIT
// ════════════════════════════════════════════════════════════════════
if (typeof document !== 'undefined') {
  document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.nav-item').forEach(i => i.addEventListener('click', () => navigate(i.dataset.page)));
    document.querySelectorAll('.cta-card[data-nav]').forEach(c => c.addEventListener('click', () => navigate(c.dataset.nav)));
    document.getElementById('sidebarToggle').addEventListener('click', () => {
      const sidebar = document.getElementById('sidebar');
      setSidebarOpen(!sidebar.classList.contains('open'));
    });
    document.getElementById('mainContent').addEventListener('click', () => {
      if (window.innerWidth <= 900) setSidebarOpen(false);
    });

    normalizeProjects(PROJECTS);
    renderStaticHeadlineSummary();
    initFilters();
    initSorting();
    initScroll();

    const hash = location.hash.replace('#', '');
    if (['home', 'df', 'fdi'].includes(hash)) navigate(hash);
    else renderHome();
  });
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    escapeHtml,
    normalizeSectorName,
    formatStatusLabel,
    isValidCoordPair,
    parseSortableNumber,
    compareSortValues,
    fmt$,
    fmtHeadlineBillions,
    sumNullable,
  };
}
