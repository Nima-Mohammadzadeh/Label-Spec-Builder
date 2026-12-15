"""V2.25 one-page workspace: everything the encoding room does, on one browser page.

The page itself is static. It reads proofs through small read-only JSON endpoints
(/api/search, /api/proof/<id>) and shows the existing screens that change things
(Label Spec Builder, proofs on hold, new PDFs, customer follow-ups) in panels on the
same page. Those screens keep their own handlers, so every safeguard stays the same:
QA search is read-only, management needs sign-in (and HTTPS for remote use),
publishing needs the approval date and a confirm, held proofs never reach QA, and
replaced PDFs are archived, not deleted.
"""
from __future__ import annotations
from datetime import date
from urllib.parse import quote

PAGE_SIZE = 50
SORTS = ('customer', 'item', 'size', 'id')
# Content-Security-Policy for the workspace page: like every other page, plus panels from this host.
CSP = ("default-src 'none'; style-src 'self'; img-src 'self'; script-src 'self'; connect-src 'self'; "
       "frame-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")


def _val(params, key, limit=250):
    v = params.get(key, '')
    if isinstance(v, list):
        v = v[0] if v else ''
    return str(v)[:limit]


def search(lib, params, today=None):
    """Same rules as the QA search page: approved proofs only, same filters, sorting and paging."""
    from proof_lookup import matches, ID_RE
    from registry_source import approved
    from proof_age import AGE_LABELS, age_status, counts as age_counts
    from qa_workflow import FILTERS, signal, included
    today = today or date.today()
    q, customer, size, cls = (_val(params, k) for k in ('q', 'customer', 'size', 'classification'))
    age = _val(params, 'age'); age = age if age in AGE_LABELS else ''
    review = _val(params, 'review'); review = review if review in FILTERS else 'all'
    sort = _val(params, 'sort'); sort = sort if sort in SORTS else 'customer'
    direction = 'desc' if _val(params, 'dir') == 'desc' else 'asc'
    visible = [p for p in lib.records if approved(p)]
    signals = {p.row: signal(p, today) for p in visible}
    results = [p for p in visible if matches(p, q, customer, size, cls)
               and (not age or age_status(p.date, today) == age) and included(signals[p.row], review)]
    results.sort(key=lambda p: (getattr(p, sort).casefold(), p.id), reverse=direction == 'desc')
    try:
        page = max(1, int(_val(params, 'page') or '1'))
    except ValueError:
        page = 1
    pages = max(1, (len(results) + PAGE_SIZE - 1) // PAGE_SIZE); page = min(page, pages)
    ids = {}
    for p in lib.records:
        ids[p.id] = ids.get(p.id, 0) + 1
    rows = []
    for p in results[(page - 1) * PAGE_SIZE:page * PAGE_SIZE]:
        sig = signals[p.row]
        rows.append(dict(customer=p.customer, item=p.item, size=p.size, classification=p.classification, id=p.id,
                         status=sig['label'], tone=sig['tone'],
                         open=bool(ID_RE.fullmatch(p.id) and ids[p.id] == 1)))
    buckets = {k: sum(signals[p.row]['bucket'] == k for p in visible) for k in ('renewal', 'approval', 'upcoming')}
    ac = age_counts(visible, today)
    return dict(results=rows, total=len(results), reviewed=len(visible), all=len(lib.records), page=page, pages=pages,
                sort=sort, dir=direction, review=review, age=age,
                counts=dict(buckets, due=ac['due'], unknown=ac['unknown']),
                customers=sorted({p.customer for p in visible if p.customer}, key=str.casefold),
                sizes=sorted({p.size for p in visible if p.size}, key=str.casefold),
                filters=dict(FILTERS), ages=dict(AGE_LABELS))


def details(p):
    """Read-only proof details. A PDF modification date is never shown as approval."""
    from qa_workflow import signal
    from customer_policy import approval
    from label_specs import prefill_link
    sig = signal(p); approved_on, _ = approval(p)
    return dict(customer=p.customer, item=p.item, size=p.size, classification=p.classification, id=p.id,
                description=p.description, modified=p.date or 'Unknown',
                approved=str(approved_on) if approved_on else 'Not documented',
                review=str(sig['due']) if sig['due'] else 'Requires date verification',
                status=sig['label'], tone=sig['tone'],
                pdf='/pdf/' + quote(p.id), builder=prefill_link(p))


def summary(m):
    """Counts for the admin menu. Only sent to a signed-in administrator."""
    out = dict(signed_in=True, holds=None, pending=0, followups=None, last=m.last_scan)
    with m.lock:
        out['pending'] = len(m.candidates); out['last'] = m.last_scan
    try:
        import proof_handoff
        out['holds'] = proof_handoff.counts(m.cache.root)[proof_handoff.HOLDING]
    except Exception:
        pass
    try:
        from customer_control import read_state, rows, filtered
        lib, _ = m.cache.snapshot()
        out['followups'] = len(filtered(rows(lib, read_state(m.cache.book)), '', 'followup'))  # overdue follow-ups
    except Exception:
        pass
    return out


ICONS = {
    'find': '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.5-4.5"/>',
    'build': '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M7 10v4M10 10v4M13 10v4M16 10v4"/>',
    'hold': '<circle cx="12" cy="12" r="8"/><path d="M10 9v6M14 9v6"/>',
    'new': '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M12 12v6M9 15h6"/>',
    'customers': '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3 3-5 6-5s6 2 6 5M17 11h4M19 9v4"/>',
    'reports': '<path d="M5 20V10M12 20V4M19 20v-7"/>',
}
ADMIN_TABS = ('hold', 'new', 'customers', 'reports')


def _tab(key, title, sub, count=''):
    from web_ui import E
    badge = f'<span class="ws-n" data-count="{count}"></span>' if count else ''
    return (f'<a class="ws-tab" href="#{key}" data-tab="{key}"><span class="ws-ico"><svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[key]}</svg></span>'
            f'<span class="ws-txt"><b>{E(title)}</b><small data-sub="{E(sub)}">{E(sub)}</small></span>{badge}</a>')


FIND = '''<section class="ws-panel" id="panel-find"><div class="ws-find"><div class="ws-main">
<form class="panel" id="ws-search" autocomplete="off"><h2 class="ws-h"><label for="q">Search proofs</label></h2><div class="ws-bar"><input id="q" name="q" placeholder="Scan UPC, search customer, item or Proof ID" maxlength="250" autofocus><button class="primary">Search</button><button type="button" id="ws-clear">Clear</button></div>
<p class="hint">Enter to search &middot; Ctrl+K to jump here &middot; Read-only: QA cannot change proofs.</p>
<details class="ws-more"><summary>More filters</summary><div class="ws-fields">
<div><label for="customer">Customer</label><input id="customer" name="customer" list="customer-options" maxlength="250" placeholder="All customers"><datalist id="customer-options"></datalist></div>
<div><label for="size">Label size</label><input id="size" name="size" list="size-options" maxlength="250" placeholder="Any size"><datalist id="size-options"></datalist></div>
<div><label for="classification">Type</label><select id="classification" name="classification"><option value="">All types</option><option>UPC</option><option>Non-UPC</option><option>Review</option></select></div>
<div><label for="age">Artwork age</label><select id="age" name="age"></select></div>
<div><label for="review">Approval / renewal</label><select id="review" name="review"></select></div>
</div></details></form>
<div class="panel"><div class="ws-head"><h2 class="ws-h" id="ws-total">Loading&hellip;</h2><span class="hint" id="ws-totals"></span></div>
<div class="ws-chips" id="ws-quick" role="group" aria-label="Proof review shortcuts"></div>
<div id="notice" class="ws-note" role="status" hidden></div>
<table class="ws-table"><thead><tr><th scope="col" data-sort="customer">Customer</th><th scope="col" data-sort="item">UPC / Item</th><th scope="col" data-sort="size">Size</th><th scope="col" class="proof-id" data-sort="id">Proof ID</th><th scope="col" class="action"><span class="sr">Open</span></th></tr></thead><tbody id="ws-rows"></tbody></table>
<div class="ws-head ws-pagerow"><span class="hint" id="ws-range"></span><nav class="ws-pager" aria-label="Result pages"></nav></div></div></div>
<aside class="panel ws-drawer" id="ws-drawer" aria-live="polite"><h2 class="ws-h">Proof details</h2><p class="hint">Select a proof to see its approval date, renewal date and actions.</p></aside>
</div></section>'''


def page_html(*, management=False, builder=True):
    import version
    from web_ui import E
    tabs = _tab('find', 'Find a proof', 'Scan or search', 'reviewed')
    if builder:
        tabs += _tab('build', 'Build a proof', 'Label, encoding, proof')
    if management:
        tabs += (_tab('hold', 'Proofs on hold', 'Waiting for approval', 'holds')
                 + _tab('new', 'New PDFs', 'Review and publish', 'pending')
                 + _tab('customers', 'Follow-ups', 'Customer renewals, approvals', 'followups')
                 + _tab('reports', 'Reports', 'CSV downloads'))
    panels = (('hold', '/manage/holding', 'Proofs on hold'), ('new', '/manage', 'New PDFs to review'),
              ('customers', '/manage/customer-control', 'Customer follow-ups')) if management else ()
    frames = ''.join(f'<section class="ws-panel ws-frame" id="panel-{k}" hidden><iframe title="{E(t)}" data-src="{src}"></iframe></section>' for k, src, t in panels)
    if builder:
        frames += '<section class="ws-panel ws-frame" id="panel-build" hidden><iframe title="Label Spec Builder" data-src="/label-spec"></iframe></section>'
    reports = ''
    if management:
        reports = ('<section class="ws-panel" id="panel-reports" hidden><div class="panel"><h2 class="ws-h">Reports</h2>'
                   '<p class="hint">Downloads use the live registry. Sign in under New PDFs first.</p><div class="ws-reports">'
                   + ''.join(f'<a class="ws-report" href="{h}"><b>{E(t)}</b><small>{E(d)}</small></a>' for h, t, d in (
                       ('/manage/age-report.csv', 'Artwork age review', 'Every proof with its age and review status.'),
                       ('/manage/coverage.csv', 'Current proof actions', 'Coverage check of the proof folders.'),
                       ('/manage/customer-control.csv?scope=actions', 'Customer actions', 'Renewals, missing items and approval checks.'),
                       ('/manage/customer-history.csv', 'Follow-up history', 'Every saved customer follow-up.')))
                   + '</div></div></section>')
    account = '<a class="btn" id="ws-account" href="#new" data-tab="new" hidden>Sign in</a>' if management else ''
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Proof Library {E(version.LABEL)}</title><link rel="icon" href="/favicon.ico"><link rel="stylesheet" href="/workspace.css"><script defer src="/workspace.js"></script></head>'
            f'<body data-management="{"1" if management else ""}"><a class="skip" href="#main">Skip to content</a><div class="wrap">'
            f'<header class="ws-top"><div class="ws-title"><h1>Proof Library</h1><span class="chip" title="Host started {E(version.STARTED)}">{E(version.LABEL)}</span><span class="chip ok" id="ws-live">Live registry</span></div>'
            f'<div class="ws-actions"><a class="btn" href="/search">Classic search</a>{account}</div></header>'
            f'<nav class="ws-tabs" aria-label="Workspace">{tabs}</nav>'
            f'<main id="main">{FIND}{frames}{reports}</main></div></body></html>')


CSS = '''
:root{--bg:#f5f6f8;--panel:#fff;--ink:#1f2933;--mute:#52606d;--line:#d9dee4;--accent:#1a5fb4;--soft:#e8f0fb;--warn:#a85a00;--warn-bg:#fff3e0;--ok:#1d6b3a;--ok-bg:#e6f4ea;--bad:#a3262a;--bad-bg:#fdeaea;--sans:system-ui,"Segoe UI",-apple-system,Arial,sans-serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace;color-scheme:light}
*{box-sizing:border-box}[hidden]{display:none!important}html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:15px/1.45 var(--sans)}
.skip{position:absolute;left:-999px}.skip:focus{left:8px;top:8px;background:#fff;padding:6px 10px;z-index:9}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.wrap{max-width:1236px;margin:0 auto;padding:16px 18px 48px}
.ws-top{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;justify-content:space-between;margin-bottom:16px}
.ws-title{display:flex;flex-wrap:wrap;align-items:center;gap:8px 10px}h1{font-size:22px;margin:0;font-weight:600}
.chip{font-size:12.5px;border-radius:99px;padding:3px 10px;background:var(--soft);color:var(--accent)}
.chip.ok{background:var(--ok-bg);color:var(--ok)}.chip.warn{background:var(--warn-bg);color:var(--warn)}.chip.bad{background:var(--bad-bg);color:var(--bad)}
.ws-actions{display:flex;gap:8px}
.btn,button{font:inherit;font-size:13.5px;border:1px solid var(--line);background:var(--panel);color:var(--ink);border-radius:6px;padding:6px 12px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;justify-content:center;gap:7px;white-space:nowrap}
.btn:hover,button:hover{background:var(--soft)}
.btn.primary,button.primary{background:var(--accent);border-color:var(--accent);color:#fff}.btn.primary:hover,button.primary:hover{background:#154c90}
input,select{width:100%;font:inherit;color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:7px 9px}
input:focus-visible,select:focus-visible,button:focus-visible,a:focus-visible,summary:focus-visible,tr:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
label{display:block;font-size:13px;color:var(--mute);margin:0 0 4px}
.hint{font-size:12px;color:var(--mute);margin:6px 0 0}
.ws-tabs{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;margin:0 0 16px}
.ws-tab{position:relative;border:1px solid var(--line);background:var(--panel);color:var(--ink);border-radius:10px;padding:9px 12px;display:flex;gap:10px;align-items:center;text-decoration:none;min-width:0}
.ws-tab:hover{border-color:#b8c3cf}
.ws-tab[aria-current=page]{border-color:var(--accent);box-shadow:0 0 0 2px #1a5fb433}
.ws-ico{flex:none;width:30px;height:30px;border-radius:50%;border:1.5px solid #c9343a;display:grid;place-items:center}
.ws-ico svg{width:17px;height:17px;fill:none;stroke:#c9343a;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.ws-tab[aria-current=page] .ws-ico{background:var(--accent);border-color:var(--accent)}.ws-tab[aria-current=page] .ws-ico svg{stroke:#fff}
.ws-txt{flex:1;min-width:0}.ws-txt b{display:block;font-size:14px;font-weight:600;line-height:1.2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ws-txt small{display:block;color:var(--mute);font-size:11.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ws-tab.locked small{color:var(--warn)}
.ws-n{position:absolute;top:-8px;right:-6px;font-size:11.5px;border-radius:99px;padding:0 7px;border:1px solid #fff;background:var(--warn-bg);color:var(--warn);font-weight:600}.ws-n:empty{display:none}
.ws-n[data-count=reviewed]{background:var(--soft);color:var(--accent)}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px}.panel+.panel{margin-top:10px}
.ws-h{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);margin:0 0 10px;font-weight:600}
.ws-h label{font:inherit;color:inherit;margin:0}
.ws-bar{display:flex;gap:8px}.ws-bar input{font-size:17px;padding:8px 11px}
.ws-more{margin-top:10px;border-top:1px solid var(--line);padding-top:8px}.ws-more summary{cursor:pointer;font-size:13.5px}
.ws-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:10px}
.ws-find{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:16px;align-items:start}
.ws-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:6px 12px}.ws-head .ws-h{margin:0}
.ws-chips{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
.ws-chips button{border-radius:99px;padding:3px 10px;font-size:12.5px;background:var(--bg)}
.ws-chips button[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:#fff}
.ws-note{font-size:13px;background:var(--warn-bg);color:var(--warn);border-radius:8px;padding:8px 10px;margin:0 0 10px}
.ws-table{width:100%;border-collapse:collapse;font-size:14px}
.ws-table th{text-align:left;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);font-weight:600;padding:8px;border-bottom:1px solid var(--line);white-space:nowrap}
.ws-table th[data-sort]{cursor:pointer}.ws-table th[data-sort]:hover{color:var(--accent)}.ws-table th[data-arrow]::after{content:attr(data-arrow)}
.ws-table td{padding:8px;border-bottom:1px solid #eceff3;vertical-align:middle}
.ws-table tbody tr{cursor:pointer}.ws-table tbody tr:hover td{background:#f9fafb}.ws-table tbody tr.selected td{background:var(--soft)}
.ws-table .mono,.ws-table .proof-id{font-family:var(--mono);font-size:13px}
.ws-table small{display:block;color:var(--mute);font-size:12px}
.ws-table .action{text-align:right}
.ws-table td.empty{text-align:center;padding:28px;color:var(--mute);cursor:default}
.tag{display:inline-block;font-size:12px;border-radius:99px;padding:1px 9px;margin-top:3px}
.tag.success{background:var(--ok-bg);color:var(--ok)}.tag.warning{background:var(--warn-bg);color:var(--warn)}.tag.danger{background:var(--bad-bg);color:var(--bad)}
.ws-pagerow{margin-top:10px}.ws-pager{display:flex;gap:6px}
.ws-drawer{position:sticky;top:12px}.ws-drawer h3{margin:0 0 6px;font-size:18px;font-weight:600}
.ws-drawer dl{display:grid;grid-template-columns:118px minmax(0,1fr);gap:6px 10px;font-size:13.5px;margin:12px 0}
.ws-drawer dt{color:var(--mute)}.ws-drawer dd{margin:0;overflow-wrap:anywhere}.ws-drawer dd.mono{font-family:var(--mono)}
.ws-drawer .btn{display:flex;width:100%;margin-top:8px}
.ws-drawer .ws-note{margin:12px 0 0}
.ws-frame iframe{display:block;width:calc(100% + 36px);margin:0 -18px;min-height:640px;border:0;background:var(--bg)}
.ws-reports{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;margin-top:10px}
.ws-report{border:1px solid var(--line);border-radius:10px;padding:10px 12px;color:var(--ink);text-decoration:none;background:var(--bg)}.ws-report:hover{border-color:var(--accent)}
.ws-report b{display:block;font-weight:600}.ws-report small{color:var(--mute);font-size:12px}
@media(max-width:980px){.ws-find{grid-template-columns:minmax(0,1fr)}.ws-drawer{position:static}}
@media(max-width:600px){.ws-table .proof-id{display:none}.ws-bar{flex-wrap:wrap}.ws-tabs{grid-template-columns:repeat(2,minmax(0,1fr))}.ws-txt small{display:none}}
'''

# Runs inside every server-rendered page: when a page is shown in a workspace panel,
# hide its own header so the workspace looks like one page.
EMBED_JS = ("if(window.top!==window.self){document.documentElement.classList.add('embedded');"
            "document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href]');if(!a)return;"
            "var h=a.getAttribute('href');if(h==='/'||h.indexOf('/?')===0||h.indexOf('/search')===0||h.indexOf('/proof/')===0){a.target='_top'}},true)}")

JS = r'''(()=>{
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const mgmt=document.body.dataset.management==='1';
const state={q:'',customer:'',size:'',classification:'',age:'',review:'all',sort:'customer',dir:'asc',page:1};
let selected='',revision=null,loading=false,typing=false;
function el(tag,attrs,...kids){const e=document.createElement(tag);for(const[k,v]of Object.entries(attrs||{})){if(k==='text')e.textContent=v;else if(v!==null&&v!==undefined)e.setAttribute(k,v)}for(const k of kids)if(k)e.append(k);return e}

/* Tabs */
function show(tab){
  if(!document.getElementById('panel-'+tab))tab='find';
  $$('.ws-panel').forEach(p=>p.hidden=p.id!=='panel-'+tab);
  $$('.ws-tab').forEach(a=>a.dataset.tab===tab?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
  const frame=document.querySelector('#panel-'+tab+' iframe');
  if(frame&&!frame.getAttribute('src'))frame.src=frame.dataset.src;
  if(frame)fit(frame);
  if(tab==='find')setTimeout(()=>$('#q').focus(),0);
  if(location.hash!=='#'+tab)history.replaceState(null,'','#'+tab);
}
document.addEventListener('click',e=>{const a=e.target.closest('[data-tab]');if(!a)return;e.preventDefault();show(a.dataset.tab)});
window.addEventListener('hashchange',()=>show(location.hash.slice(1)));
/* Panels grow with their page so there is one scrollbar. */
function fit(f){try{const d=f.contentDocument;if(d&&d.documentElement){f.style.height=Math.max(640,d.documentElement.scrollHeight)+'px'}}catch(e){}}
setInterval(()=>$$('.ws-frame:not([hidden]) iframe').forEach(fit),700);
$$('.ws-frame iframe').forEach(f=>f.addEventListener('load',()=>{fit(f);if(mgmt)counts()}));

/* Find a proof */
function params(){const p=new URLSearchParams();for(const[k,v]of Object.entries(state))if(v!=='')p.set(k,v);return p}
async function load(keepPage){
  if(!keepPage)state.page=1;loading=true;
  try{const r=await fetch('/api/search?'+params(),{cache:'no-store'});if(!r.ok)throw Error();render(await r.json());$('#notice').hidden=true;live(true)}
  catch(err){const n=$('#notice');n.textContent='Registry unavailable. Ask an administrator to check the host, then search again.';n.hidden=false;live(false)}
  finally{loading=false}
}
function live(ok){const c=$('#ws-live');c.className='chip '+(ok?'ok':'bad');c.textContent=ok?'Live registry':'Registry unavailable'}
function render(d){
  $('#ws-total').textContent=d.total.toLocaleString()+' results';
  $('#ws-totals').textContent=d.reviewed.toLocaleString()+' reviewed proofs • '+d.all.toLocaleString()+' total';
  const n=document.querySelector('[data-count=reviewed]');if(n)n.textContent=d.reviewed.toLocaleString();
  const rows=$('#ws-rows');rows.replaceChildren();
  for(const p of d.results){
    const tr=el('tr',{'data-id':p.id,tabindex:'0',class:p.id===selected?'selected':null});
    tr.append(el('td',{},el('b',{text:p.customer})),
      el('td',{},el('span',{class:'mono',text:p.item}),el('small',{text:p.classification}),el('span',{class:'tag '+p.tone,text:p.status})),
      el('td',{text:p.size}),el('td',{class:'proof-id',text:p.id}),
      el('td',{class:'action'},p.open?el('a',{class:'btn primary',href:'/pdf/'+encodeURIComponent(p.id),target:'_blank',rel:'noopener',text:'Open PDF'}):el('small',{text:'Review required'})));
    rows.append(tr);
  }
  if(!d.results.length)rows.append(el('tr',{},el('td',{colspan:'5',class:'empty'},el('b',{text:'No matching proofs. '}),el('span',{text:'Try a different UPC or remove a filter.'}))));
  const first=d.total?(d.page-1)*50+1:0;$('#ws-range').textContent=`Page ${d.page} of ${d.pages} · ${first}–${Math.min(d.page*50,d.total)} of ${d.total.toLocaleString()}`;
  const nav=$('.ws-pager');nav.replaceChildren();
  if(d.page>1)nav.append(el('button',{type:'button','data-page':d.page-1,text:'Previous'}));
  if(d.page<d.pages)nav.append(el('button',{type:'button','data-page':d.page+1,text:'Next'}));
  $$('th[data-sort]').forEach(th=>{const k=th.dataset.sort;th.setAttribute('aria-sort',d.sort===k?(d.dir==='desc'?'descending':'ascending'):'none');th.dataset.arrow=d.sort===k?(d.dir==='desc'?' ↓':' ↑'):''});
  const quick=$('#ws-quick');quick.replaceChildren();
  for(const[k,label]of[['all','All'],['renewal','Renewal due · '+d.counts.renewal],['approval','Approval not documented · '+d.counts.approval],['upcoming','Due within 90 days · '+d.counts.upcoming]])
    quick.append(el('button',{type:'button','aria-pressed':String(d.review===k&&!d.age),'data-review':k,text:label}));
  quick.append(el('button',{type:'button','aria-pressed':String(d.age==='due'),'data-age':'due',text:'2+ years old · '+d.counts.due}));
  fill('#customer-options',d.customers);fill('#size-options',d.sizes);
  options('#age',d.ages,d.age);options('#review',d.filters,d.review);
}
function fill(sel,values){const dl=$(sel);if(dl.childElementCount===values.length)return;dl.replaceChildren(...values.map(v=>el('option',{value:v})))}
function options(sel,map,value){const s=$(sel);if(!s.childElementCount)s.replaceChildren(...Object.entries(map).map(([k,v])=>el('option',{value:k,text:v})));s.value=value}
$('#ws-search').addEventListener('submit',e=>{e.preventDefault();for(const k of['q','customer','size','classification','age','review'])state[k]=$('#'+k).value.trim();typing=false;load()});
$('#ws-search').addEventListener('input',()=>typing=true);
for(const k of['classification','age','review'])$('#'+k).addEventListener('change',()=>{state[k]=$('#'+k).value;typing=false;load()});
$('#ws-clear').addEventListener('click',()=>{for(const k of['q','customer','size','classification','age'])$('#'+k).value='';Object.assign(state,{q:'',customer:'',size:'',classification:'',age:'',review:'all'});typing=false;load();$('#q').focus()});
$('#ws-quick').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.age){state.age=state.age==='due'?'':'due';state.review='all'}else{state.review=b.dataset.review;state.age=''}load()});
$('.ws-pager').addEventListener('click',e=>{const b=e.target.closest('button');if(b){state.page=+b.dataset.page;load(true)}});
$$('th[data-sort]').forEach(th=>th.addEventListener('click',()=>{const k=th.dataset.sort;state.dir=state.sort===k&&state.dir==='asc'?'desc':'asc';state.sort=k;load()}));
$('#ws-rows').addEventListener('click',e=>{if(e.target.closest('a'))return;const tr=e.target.closest('tr[data-id]');if(tr)pick(tr.dataset.id)});
$('#ws-rows').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.target.closest('a')){const tr=e.target.closest('tr[data-id]');if(tr)pick(tr.dataset.id)}});
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();show('find');$('#q').focus();$('#q').select()}});

async function pick(id){
  selected=id;$$('#ws-rows tr').forEach(tr=>tr.classList.toggle('selected',tr.dataset.id===id));
  const d=$('#ws-drawer');
  try{const r=await fetch('/api/proof/'+encodeURIComponent(id),{cache:'no-store'});if(!r.ok)throw Error();const p=await r.json();
    const dl=el('dl');for(const[l,v,m]of[['UPC / Item',p.item,1],['Label size',p.size],['Type',p.classification],['Proof ID',p.id,1],['Description',p.description],['PDF modified',p.modified],['Customer approval',p.approved],['Next review',p.review]])if(v)dl.append(el('dt',{text:l}),el('dd',{class:m?'mono':null,text:v}));
    const kids=[el('h2',{class:'ws-h',text:'Proof details'}),el('h3',{text:p.customer}),el('span',{class:'tag '+p.tone,text:p.status}),dl,
      el('a',{class:'btn primary',href:p.pdf,target:'_blank',rel:'noopener',text:'Open verified PDF'})];
    if(document.getElementById('panel-build'))kids.push(el('a',{class:'btn',href:'#build','data-build':p.builder,text:'Build a new proof from this one'}));
    if(mgmt)kids.push(el('a',{class:'btn',href:'#customers','data-followup':p.id,text:'Customer follow-up'}));
    kids.push(el('p',{class:'ws-note',text:'A PDF modification date is not customer approval. If approval is undocumented or renewal is due, request an updated customer-approved proof before encoding.'}));
    d.replaceChildren(...kids);
  }catch(err){d.replaceChildren(el('h2',{class:'ws-h',text:'Proof details'}),el('p',{class:'ws-note',text:'This proof is unavailable or pending review.'}))}
}
document.addEventListener('click',e=>{
  const b=e.target.closest('[data-build]');
  if(b){e.preventDefault();e.stopPropagation();const f=$('#panel-build iframe');
    if(f.getAttribute('src')&&!confirm('Start a new label spec from this proof? Unsaved changes in the open spec will be lost.'))return;
    const i=b.dataset.build.indexOf('#'),path=i<0?b.dataset.build:b.dataset.build.slice(0,i),hash=i<0?'':b.dataset.build.slice(i);
    f.src=path+'?from='+Date.now()+hash;show('build');return}
  const c=e.target.closest('[data-followup]');
  if(c){e.preventDefault();e.stopPropagation();const f=$('#panel-customers iframe');f.src='/manage/customer-control?scope=all&q='+encodeURIComponent(c.dataset.followup);show('customers')}
},true);

/* Live refresh: re-run the search when the registry changes, never while typing */
async function poll(){
  if(document.hidden)return;
  try{const r=await fetch('/revision',{cache:'no-store'});if(!r.ok)throw Error();const x=await r.json();
    if(revision!==null&&x.revision!==revision&&!typing&&!loading){await load(true);if(selected)pick(selected)}
    revision=x.revision;live(true)}catch(e){live(false)}
  if(mgmt)counts();
}
async function counts(){
  const acct=$('#ws-account');
  try{const r=await fetch('/manage/api/summary',{cache:'no-store'});
    const signed=r.ok;let x={};if(signed)x=await r.json();
    for(const k of['hold','new','customers','reports']){const t=document.querySelector('.ws-tab[data-tab='+k+']');if(!t)continue;t.classList.toggle('locked',!signed);const s=t.querySelector('small');s.textContent=signed?s.dataset.sub:'Sign-in needed'}
    for(const k of['holds','pending','followups']){const c=document.querySelector('[data-count='+k+']');if(c)c.textContent=signed&&x[k]?String(x[k]):''}
    acct.hidden=signed;
  }catch(e){}
}
setInterval(poll,15000);document.addEventListener('visibilitychange',poll);
show(location.hash.slice(1)||'find');load();poll();
})();'''
