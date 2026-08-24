// Directory page: load listings, wire up filters, sort by tier, render the grid.

import { fetchListings } from './data.js';
import {
  STORAGE_TYPES, STORAGE_LABEL, TIER_RANK, TIER_BADGE, money,
} from './constants.js';

const els = {
  grid:     document.getElementById('grid'),
  count:    document.getElementById('result-count'),
  county:   document.getElementById('f-county'),
  acreMin:  document.getElementById('f-acre-min'),
  acreMax:  document.getElementById('f-acre-max'),
  storage:  document.getElementById('f-storage'),
  search:   document.getElementById('f-search'),
  reset:    document.getElementById('f-reset'),
  demoNote: document.getElementById('demo-note'),
};

let ALL = [];

function escapeHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
  ));
}

// ---- Build filter controls --------------------------------------------------

function buildStorageChecklist() {
  els.storage.innerHTML = STORAGE_TYPES.map((s) => `
    <label class="check">
      <input type="checkbox" value="${s.value}" />
      <span>${escapeHtml(s.label)}</span>
    </label>`).join('');
}

function buildCountyOptions(rows) {
  const counties = [...new Set(rows.map((r) => `${r.county}${r.state ? ', ' + r.state : ''}`))]
    .sort((a, b) => a.localeCompare(b));
  els.county.innerHTML =
    '<option value="">All counties</option>' +
    counties.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join('');
}

// ---- Filtering + sorting ----------------------------------------------------

function readFilters() {
  const checked = [...els.storage.querySelectorAll('input:checked')].map((i) => i.value);
  return {
    county:  els.county.value,
    acreMin: els.acreMin.value === '' ? null : Number(els.acreMin.value),
    acreMax: els.acreMax.value === '' ? null : Number(els.acreMax.value),
    storage: checked,
    q:       els.search.value.trim().toLowerCase(),
  };
}

function matches(row, f) {
  if (f.county) {
    const label = `${row.county}${row.state ? ', ' + row.state : ''}`;
    if (label !== f.county) return false;
  }
  if (f.acreMin !== null && (row.acreage ?? -Infinity) < f.acreMin) return false;
  if (f.acreMax !== null && (row.acreage ?? Infinity) > f.acreMax) return false;
  if (f.storage.length) {
    const types = row.storage_types || [];
    // OR semantics: show a listing if it offers ANY of the checked types.
    if (!f.storage.some((t) => types.includes(t))) return false;
  }
  if (f.q) {
    const hay = [row.title, row.description, row.county, row.state]
      .join(' ').toLowerCase();
    if (!hay.includes(f.q)) return false;
  }
  return true;
}

// Paid tiers float to the top; within a tier, newest first.
function sortByTier(rows) {
  return rows.slice().sort((a, b) => {
    const t = (TIER_RANK[b.tier] || 0) - (TIER_RANK[a.tier] || 0);
    if (t !== 0) return t;
    return new Date(b.created_at) - new Date(a.created_at);
  });
}

// ---- Rendering --------------------------------------------------------------

function card(row) {
  const badge = TIER_BADGE[row.tier];
  const badgeHtml = badge ? `<span class="${badge.className}">${badge.label}</span>` : '';
  const verifiedHtml = row.verified
    ? '<span class="badge badge--verified" title="Ownership checked against public tax record">✓ Verified</span>'
    : '';
  const chips = (row.storage_types || [])
    .map((t) => `<span class="chip">${escapeHtml(STORAGE_LABEL[t] || t)}</span>`)
    .join('');
  const price = money(row.price, row.price_unit);
  const acre = row.acreage != null ? `${Number(row.acreage).toLocaleString()} ac` : null;
  const meta = [acre, price].filter(Boolean).join(' · ');
  const loc = `${escapeHtml(row.county)}${row.state ? ', ' + escapeHtml(row.state) : ''}`;

  return `
    <article class="card${row.tier !== 'free' ? ' card--promoted' : ''}">
      <div class="card__badges">${badgeHtml}${verifiedHtml}</div>
      <h3 class="card__title">${escapeHtml(row.title)}</h3>
      <p class="card__loc">${loc}</p>
      ${meta ? `<p class="card__meta">${meta}</p>` : ''}
      ${chips ? `<div class="card__chips">${chips}</div>` : ''}
      <p class="card__desc">${escapeHtml(row.description || '')}</p>
      <a class="card__cta" href="mailto:${escapeHtml(row.contact_email)}?subject=${encodeURIComponent('Inquiry: ' + (row.title || 'listing'))}">Contact ${escapeHtml(row.contact_name || 'landowner')}</a>
    </article>`;
}

function render() {
  const f = readFilters();
  const rows = sortByTier(ALL.filter((r) => matches(r, f)));
  els.count.textContent = `${rows.length} listing${rows.length === 1 ? '' : 's'}`;
  els.grid.innerHTML = rows.length
    ? rows.map(card).join('')
    : `<p class="empty">No listings match your filters yet. <button class="linkbtn" id="empty-reset">Clear filters</button></p>`;
  const er = document.getElementById('empty-reset');
  if (er) er.addEventListener('click', reset);
}

function reset() {
  els.county.value = '';
  els.acreMin.value = '';
  els.acreMax.value = '';
  els.search.value = '';
  els.storage.querySelectorAll('input:checked').forEach((i) => (i.checked = false));
  render();
}

// ---- Init -------------------------------------------------------------------

async function init() {
  buildStorageChecklist();
  els.grid.innerHTML = '<p class="empty">Loading listings…</p>';
  try {
    const { data, demo } = await fetchListings();
    ALL = data;
    if (demo && els.demoNote) els.demoNote.hidden = false;
    buildCountyOptions(ALL);
    render();
  } catch (err) {
    console.error(err);
    els.grid.innerHTML = `<p class="empty">Couldn't load listings. ${escapeHtml(err.message || '')}</p>`;
  }

  [els.county, els.acreMin, els.acreMax, els.search].forEach((el) =>
    el.addEventListener('input', render));
  els.storage.addEventListener('change', render);
  els.reset.addEventListener('click', reset);
}

init();
