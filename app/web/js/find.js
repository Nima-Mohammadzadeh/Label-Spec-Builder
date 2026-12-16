// Find a proof: read-only search of reviewed proofs. Same rules as the classic QA search.
import { $, $$, el, app, go, put } from './core.js';

const state = { q: '', customer: '', size: '', classification: '', age: '', review: 'all', sort: 'customer', dir: 'asc', page: 1 };
let selected = '', loading = false;
export let typing = false;

function params() {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(state)) if (v !== '') p.set(k, v);
  return p;
}

export function live(ok) {
  const c = $('#ws-live');
  c.className = 'chip ' + (ok ? 'ok' : 'bad');
  c.textContent = ok ? 'Live registry' : 'Registry unavailable';
}

export async function load(keepPage) {
  if (!keepPage) state.page = 1;
  loading = true;
  try {
    const r = await fetch('/api/search?' + params(), { cache: 'no-store' });
    if (!r.ok) throw Error();
    render(await r.json()); $('#notice').hidden = true; live(true);
  } catch (err) {
    const n = $('#notice');
    n.textContent = 'Registry unavailable. Ask an administrator to check the host, then search again.';
    n.hidden = false; live(false);
  } finally { loading = false; }
}

// Called when the registry changes: refresh results unless someone is typing.
export async function refresh() {
  if (typing || loading) return;
  await load(true);
  if (selected) pick(selected);
}

function render(d) {
  $('#ws-total').textContent = d.total.toLocaleString() + ' results';
  $('#ws-totals').textContent = d.reviewed.toLocaleString() + ' reviewed proofs • ' + d.all.toLocaleString() + ' total';
  const n = document.querySelector('[data-count=reviewed]'); if (n) n.textContent = d.reviewed.toLocaleString();
  const rows = $('#ws-rows'); put(rows);
  for (const p of d.results) {
    rows.append(el('tr', { 'data-id': p.id, tabindex: '0', class: p.id === selected ? 'selected' : null },
      el('td', {}, el('b', { text: p.customer })),
      el('td', {}, el('span', { class: 'mono', text: p.item }), el('small', { text: p.classification }), el('span', { class: 'tag ' + p.tone, text: p.status })),
      el('td', { text: p.size }),
      el('td', { class: 'proof-id', text: p.id }),
      el('td', { class: 'action' }, p.open
        ? el('a', { class: 'btn primary', href: '/pdf/' + encodeURIComponent(p.id), target: '_blank', rel: 'noopener', text: 'Open PDF' })
        : el('small', { text: 'Review required' }))));
  }
  if (!d.results.length) rows.append(el('tr', {}, el('td', { colspan: '5', class: 'empty' }, el('b', { text: 'No matching proofs. ' }), el('span', { text: 'Try a different UPC or remove a filter.' }))));
  const first = d.total ? (d.page - 1) * 50 + 1 : 0;
  $('#ws-range').textContent = `Page ${d.page} of ${d.pages} · ${first}–${Math.min(d.page * 50, d.total)} of ${d.total.toLocaleString()}`;
  const nav = $('.ws-pager'); put(nav);
  if (d.page > 1) nav.append(el('button', { type: 'button', 'data-page': d.page - 1, text: 'Previous' }));
  if (d.page < d.pages) nav.append(el('button', { type: 'button', 'data-page': d.page + 1, text: 'Next' }));
  $$('th[data-sort]').forEach(th => {
    const k = th.dataset.sort;
    th.setAttribute('aria-sort', d.sort === k ? (d.dir === 'desc' ? 'descending' : 'ascending') : 'none');
    th.dataset.arrow = d.sort === k ? (d.dir === 'desc' ? ' ↓' : ' ↑') : '';
  });
  const quick = $('#ws-quick'); put(quick);
  for (const [k, label] of [['all', 'All'], ['renewal', 'Renewal due · ' + d.counts.renewal], ['approval', 'Approval not documented · ' + d.counts.approval], ['upcoming', 'Due within 90 days · ' + d.counts.upcoming]])
    quick.append(el('button', { type: 'button', 'aria-pressed': String(d.review === k && !d.age), 'data-review': k, text: label }));
  quick.append(el('button', { type: 'button', 'aria-pressed': String(d.age === 'due'), 'data-age': 'due', text: '2+ years old · ' + d.counts.due }));
  fill('#customer-options', d.customers); fill('#size-options', d.sizes);
  options('#age', d.ages, d.age); options('#review', d.filters, d.review);
}

function fill(sel, values) {
  const dl = $(sel); if (dl.childElementCount === values.length) return;
  put(dl, ...values.map(v => el('option', { value: v })));
}
function options(sel, map, value) {
  const s = $(sel);
  if (!s.childElementCount) put(s, ...Object.entries(map).map(([k, v]) => el('option', { value: k, text: v })));
  s.value = value;
}

async function pick(id) {
  selected = id;
  $$('#ws-rows tr').forEach(tr => tr.classList.toggle('selected', tr.dataset.id === id));
  const d = $('#ws-drawer');
  try {
    const r = await fetch('/api/proof/' + encodeURIComponent(id), { cache: 'no-store' });
    if (!r.ok) throw Error();
    const p = await r.json();
    const dl = el('dl');
    for (const [l, v, m] of [['UPC / Item', p.item, 1], ['Label size', p.size], ['Type', p.classification], ['Proof ID', p.id, 1], ['Description', p.description], ['PDF modified', p.modified], ['Customer approval', p.approved], ['Next review', p.review]])
      if (v) dl.append(el('dt', { text: l }), el('dd', { class: m ? 'mono' : null, text: v }));
    put(d, 
      el('h2', { class: 'ws-h', text: 'Proof details' }), el('h3', { text: p.customer }), el('span', { class: 'tag ' + p.tone, text: p.status }), dl,
      el('a', { class: 'btn primary', href: p.pdf, target: '_blank', rel: 'noopener', text: 'Open verified PDF' }),
      el('button', { type: 'button', class: 'btn', text: 'Build a new proof from this one', onclick: () => go('build', { builder: p.builder }) }),
      app.info && app.info.management ? el('button', { type: 'button', class: 'btn', text: 'Customer follow-up', onclick: () => go('customers', { q: p.id }) }) : null,
      el('p', { class: 'ws-note', text: 'A PDF modification date is not customer approval. If approval is undocumented or renewal is due, request an updated customer-approved proof before encoding.' }));
  } catch (err) {
    put(d, el('h2', { class: 'ws-h', text: 'Proof details' }), el('p', { class: 'ws-note', text: 'This proof is unavailable or pending review.' }));
  }
}

export function focus() { setTimeout(() => $('#q').focus(), 0); }

export function init() {
  $('#ws-search').addEventListener('submit', e => {
    e.preventDefault();
    for (const k of ['q', 'customer', 'size', 'classification', 'age', 'review']) state[k] = $('#' + k).value.trim();
    typing = false; load();
  });
  $('#ws-search').addEventListener('input', () => typing = true);
  for (const k of ['classification', 'age', 'review']) $('#' + k).addEventListener('change', () => { state[k] = $('#' + k).value; typing = false; load(); });
  $('#ws-clear').addEventListener('click', () => {
    for (const k of ['q', 'customer', 'size', 'classification', 'age']) $('#' + k).value = '';
    Object.assign(state, { q: '', customer: '', size: '', classification: '', age: '', review: 'all' });
    typing = false; load(); $('#q').focus();
  });
  $('#ws-quick').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.age) { state.age = state.age === 'due' ? '' : 'due'; state.review = 'all'; }
    else { state.review = b.dataset.review; state.age = ''; }
    load();
  });
  $('.ws-pager').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { state.page = +b.dataset.page; load(true); } });
  $$('th[data-sort]').forEach(th => th.addEventListener('click', () => {
    const k = th.dataset.sort; state.dir = state.sort === k && state.dir === 'asc' ? 'desc' : 'asc'; state.sort = k; load();
  }));
  $('#ws-rows').addEventListener('click', e => { if (e.target.closest('a')) return; const tr = e.target.closest('tr[data-id]'); if (tr) pick(tr.dataset.id); });
  $('#ws-rows').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.target.closest('a')) { const tr = e.target.closest('tr[data-id]'); if (tr) pick(tr.dataset.id); } });
  load();
}
