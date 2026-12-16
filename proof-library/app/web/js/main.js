// Starts the Proof Library app: tabs, sign-in, live refresh.
import { $, $$, app, api, signInCard, put } from './core.js';
import * as find from './find.js';
import * as holds from './holds.js';
import * as newpdfs from './newpdfs.js';
import * as followups from './followups.js';
import * as reports from './reports.js';

const ADMIN = { hold: holds, new: newpdfs, customers: followups, reports };
let current = 'find';

function show(tab, opts) {
  if (!document.getElementById('panel-' + tab) || ($(`.ws-tab[data-tab="${tab}"]`) || {}).hidden) tab = 'find';
  current = tab;
  $$('.ws-panel').forEach(p => p.hidden = p.id !== 'panel-' + tab);
  $$('.ws-tab').forEach(a => a.dataset.tab === tab ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  if (location.hash !== '#' + tab) history.replaceState(null, '', '#' + tab);
  if (tab === 'find') find.focus();
  if (tab === 'build') openBuilder(opts && opts.builder);
  if (ADMIN[tab]) {
    if (tab === 'customers') followups.open(opts);
    if (!app.signedIn) $('#panel-' + tab).replaceChildren(signInCard(() => show(tab, opts)));
    else ADMIN[tab].show();
  }
}

// The Label Spec Builder is its own page (web/label-spec), shown in the Build tab.
function openBuilder(link) {
  const f = $('#panel-build iframe');
  if (link) {
    if (f.getAttribute('src') && !confirm('Start a new label spec from this proof? Unsaved changes in the open spec will be lost.')) return;
    const i = link.indexOf('#'), path = i < 0 ? link : link.slice(0, i), hash = i < 0 ? '' : link.slice(i);
    f.src = path + '?from=' + Date.now() + hash;
  } else if (!f.getAttribute('src')) f.src = f.dataset.src;
  fit(f);
}
// The builder panel grows with its page so there is one scrollbar.
function fit(f) { if (f.classList.contains('popout')) return; try { const d = f.contentDocument; if (d && d.documentElement) f.style.height = Math.max(640, d.documentElement.scrollHeight) + 'px'; } catch (e) { /* not loaded yet */ } }
setInterval(() => $$('.ws-frame:not([hidden]) iframe').forEach(fit), 700);
// The builder's label editor pops out over the whole app window, then Done brings it back.
window.addEventListener('message', e => {
  if (e.origin !== location.origin || !e.data || e.data.type !== 'pl-label-editor') return;
  const f = $('#panel-build iframe'); if (!f || e.source !== f.contentWindow) return;
  f.classList.toggle('popout', !!e.data.open);
  document.body.classList.toggle('popout-open', !!e.data.open);
  if (!e.data.open) fit(f);
});

async function counts() {
  if (!app.info || !app.info.management) return;
  let x = {}, signed = false;
  try { const r = await fetch('/manage/api/summary', { cache: 'no-store' }); signed = r.ok; if (signed) x = await r.json(); } catch (e) { return; }
  if (!signed && app.signedIn) { app.signedIn = false; app.csrf = ''; }
  for (const k of Object.keys(ADMIN)) {
    const t = $(`.ws-tab[data-tab="${k}"]`); t.classList.toggle('locked', !signed);
    const s = t.querySelector('small'); s.textContent = signed ? s.dataset.sub : 'Sign-in needed';
  }
  for (const k of ['holds', 'pending', 'followups']) { const c = $(`[data-count="${k}"]`); if (c) c.textContent = signed && x[k] ? String(x[k]) : ''; }
  $('#ws-signout').hidden = !signed;
}

let revision = null;
async function poll() {
  if (document.hidden) return;
  try {
    const r = await fetch('/revision', { cache: 'no-store' }); if (!r.ok) throw Error();
    const x = await r.json();
    if (revision !== null && x.revision !== revision) find.refresh();
    revision = x.revision; find.live(true);
  } catch (e) { find.live(false); }
  counts(); newpdfs.poll();
}

async function start() {
  try { app.info = await api('/api/info'); } catch (e) { app.info = { label: '', management: false }; }
  $('#ws-version').textContent = app.info.label || 'Offline';
  if (app.info.started) $('#ws-version').title = 'Host started ' + app.info.started;
  document.title = 'Proof Library ' + (app.info.label || '');
  if (app.info.management) {
    $$('[data-admin]').forEach(t => t.hidden = false);
    try { const s = await api('/manage/api/session'); app.signedIn = true; app.csrf = s.csrf; } catch (e) { app.signedIn = false; }
  }
  document.addEventListener('click', e => { const a = e.target.closest('.ws-tab[data-tab]'); if (!a) return; e.preventDefault(); show(a.dataset.tab); });
  window.addEventListener('hashchange', () => { const t = location.hash.slice(1); if (t !== current) show(t); });
  document.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); show('find'); $('#q').select(); } });
  document.addEventListener('pl:go', e => show(e.detail.tab, e.detail));
  document.addEventListener('pl:signedin', counts);
  document.addEventListener('pl:signedout', () => { counts(); if (ADMIN[current]) show(current); });
  $('#ws-signout').addEventListener('click', async () => {
    try { await api('/manage/api/logout', {}); } catch (e) { /* already signed out */ }
    app.signedIn = false; app.csrf = ''; counts(); show('find');
  });
  find.init();
  show(location.hash.slice(1) || 'find');
  poll(); setInterval(poll, 15000); document.addEventListener('visibilitychange', poll);
}

start();
