/* Proof Library integration for the Label Spec Builder (V2.23).
 *
 * Loaded after the builder's own scripts. It adds three things and changes nothing else:
 *  1. Start a spec from a proof: label_spec_builder.html#pl=1&customer=..&item=..&size=4 x 2 in&type=UPC
 *  2. "Proof template data" on the proof sheet: an .xfdf file whose field names match the
 *     fillable Proof Template, so Acrobat can fill the proof in one step (Prepare Form > Import Data).
 *  3. When the page is served by the Proof Library host, Save spec writes to the host's shared
 *     _Label_Specs folder, so every encoding-room PC sees the same specs without picking a folder.
 */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const APP = "Label Spec Builder";
  const API = "/label-spec/api/specs";
  const onHost = /^https?:$/.test(location.protocol);

  /* ---------- 1. start a spec from a proof record ---------- */
  const SIZE_RE = /(\d+(?:\.\d+)?)\s*(?:["″]|in(?:ch(?:es)?)?|mm|cm)?\s*[x×]\s*(\d+(?:\.\d+)?)\s*(mm|cm|in(?:ch(?:es)?)?|["″])?/i;
  function parseSize(text) {
    const m = SIZE_RE.exec(String(text || ""));
    if (!m) return null;
    let w = +m[1], h = +m[2];
    const u = (m[3] || "in").toLowerCase();
    const f = u === "mm" ? 1 / 25.4 : u === "cm" ? 1 / 2.54 : 1;
    w *= f; h *= f;
    return w > 0 && h > 0 && w < 20 && h < 20 ? { w: +w.toFixed(3), h: +h.toFixed(3) } : null;
  }
  function sizeLetter(sz) {
    const near = (a, b) => Math.abs(a - b) <= 0.03;
    const hit = SIZES.find(s => !s.custom && near(s.w, sz.w) && near(s.h, sz.h));
    return hit ? hit.k : null;
  }
  function prefillFromHash() {
    const raw = location.hash.replace(/^#/, "");
    if (!raw) return;
    const p = new URLSearchParams(raw);
    if (p.get("pl") !== "1") return;
    try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {}
    /* keep anything unsaved on this computer before starting the new spec */
    let kept = false;
    try { if (isDirty()) kept = saveJob(true); } catch (e) {}
    newJob();
    const s = getState();
    const v = k => (p.get(k) || "").trim().slice(0, 200);
    if (v("customer")) s.fields.customer = v("customer");
    if (v("desc")) s.fields.desc = v("desc");
    const item = v("item"), digits = item.replace(/\D/g, "");
    if (item) {
      if ((v("type").toUpperCase() === "UPC" || /^\d{11,14}$/.test(item)) && digits.length >= 11 && digits.length <= 14) s.fields.upc = digits;
      else s.fields.item = item;
    }
    if (v("ref")) s.fields.ref = v("ref");
    const sz = parseSize(v("size"));
    let note = "";
    if (sz) {
      const k = sizeLetter(sz);
      if (k) { s.size = k; s.fields.cw = ""; s.fields.ch = ""; }
      else { s.size = "C"; s.fields.cw = String(sz.w); s.fields.ch = String(sz.h); note = ` ${sz.w} x ${sz.h} in is not a standard size, so it is set up as a custom size.`; }
    } else if (v("size")) note = ` Label size "${v("size")}" was not understood, so pick the size.`;
    setState(s);
    /* setState restores the blank job's inlay, so set the inlay, EPC mark and layout for the new size */
    try { applySizeDefaults(); if (st.v) setShow(PRESETS(st.size, st.v)); } catch (e) {}
    render();
    savedSnap = null;
    refreshSaveState();
    flash(`Started a new spec from proof ${v("proof") || "details"}.${note}${kept ? " Your previous unsaved spec was saved on this computer." : ""}`);
  }

  /* ---------- 2. proof template data (XFDF for the fillable Proof Template) ---------- */
  const xml = t => String(t == null ? "" : t).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;" })[c]);
  const fmtIn = n => String(+(+n).toFixed(3));
  function usDate(iso) { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || ""); return m ? `${m[2]}/${m[3]}/${m[1]}` : ""; }
  /* Field names are the exact AcroForm names in templates/Proof_Template.pdf. */
  function templateFields(L) {
    L = L || lastSpec || {};
    const printed = L.printed || {};
    const shows = [printed.description && "Description", printed.itemNumber && "Item number", printed.upcNumber && "UPC number", printed.barcode && "Barcode"].filter(Boolean);
    return {
      "Customer": L.customer || "",
      "Part Description": L.description || "",
      "UPC or Item Number": L.upc || L.itemNumber || "",
      "Label Size": L.sizeIn ? `${fmtIn(L.sizeIn[0])} x ${fmtIn(L.sizeIn[1])} in` : "",
      "PO": L.reference || "",
      "Inlay": L.inlay || "",
      "Barcode Type": L.barcode ? L.barcode.type : "None",
      "Encoding Scheme": L.scheme || "",
      "Human Readable": shows.join(", "),
      "Starting Serial": L.startingSerial || "",
      "Item Type": L.upc && L.productNumberType ? "UPC" : (L.itemNumber || L.upc ? "Non-UPC" : ""),
      "Approved By": ($("apname") && $("apname").value.trim()) || "",
      "Approval Date": usDate($("apdate") && $("apdate").value)
    };
  }
  function xfdf(fields) {
    const body = Object.entries(fields).filter(([, v]) => v !== "").map(([k, v]) => `    <field name="${xml(k)}"><value>${xml(v)}</value></field>`).join("\n");
    return `<?xml version="1.0" encoding="UTF-8"?>\n<xfdf xmlns="http://ns.adobe.com/xfdf/" xml:space="preserve">\n  <f href="Proof_Template.pdf"/>\n  <fields>\n${body}\n  </fields>\n</xfdf>\n`;
  }
  async function downloadTemplateData() {
    render();
    const L = lastSpec;
    const name = safeName(["proof_data", L.customer, L.reference, `${L.layout}-${L.revision}`].filter(Boolean).join("_")) + ".xfdf";
    const r = await download(name, xfdf(templateFields(L)), "application/vnd.adobe.xfdf");
    flash(dlMsg(r, name, " In Acrobat open the Proof Template, then Prepare Form > More > Import Data and pick this file."));
  }
  function addTemplateButton() {
    const bar = document.querySelector("#proofpanel .actions");
    if (!bar || $("pl-xfdf")) return;
    const b = document.createElement("button");
    b.type = "button"; b.className = "btn"; b.id = "pl-xfdf";
    b.textContent = "Proof template data";
    b.title = "Download the field values for the fillable Proof Template (Acrobat: Prepare Form > Import Data)";
    b.addEventListener("click", downloadTemplateData);
    bar.insertBefore(b, $("printproof"));
  }

  /* On the host the template can be filled directly: one click gives a PDF ready to finish in Acrobat. */
  async function downloadFilledTemplate() {
    render();
    const L = lastSpec;
    const name = safeName(["proof", L.customer, L.reference, `${L.layout}-${L.revision}`].filter(Boolean).join("_")) + ".pdf";
    try {
      const body = { fields: templateFields(L), epc_hex: L.encoding ? L.encoding.firstHex : "", label_png: await labelPng() };
      const r = await fetch("/label-spec/proof-template.pdf", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      if (!r.ok) throw new Error(await r.text());
      const blob = await r.blob(), href = URL.createObjectURL(blob), a = document.createElement("a");
      a.href = href; a.download = name; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(href), 4000);
      flash(`Saved ${name}. Open it in Acrobat to add photos, printer settings and the signature.`);
    } catch (e) { flash("Couldn't fill the Proof Template on the host. Use Proof template data instead."); }
  }
  /* The true-size label preview at 300 dpi, for the template's Label Snippet box. */
  function labelPng() {
    return new Promise(res => {
      try {
        if (!lastSVG || !lastSpec || !lastSpec.sizeIn) return res("");
        const dpi = 300, w = Math.round(lastSpec.sizeIn[0] * dpi), h = Math.round(lastSpec.sizeIn[1] * dpi);
        const svg = lastSVG.replace(/width="[^"]*in" height="[^"]*in"/, `width="${w}" height="${h}"`);
        const img = new Image();
        img.onload = () => { try { const c = document.createElement("canvas"); c.width = w; c.height = h; const g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, w, h); g.drawImage(img, 0, 0, w, h); res(c.toDataURL("image/png")); } catch (e) { res(""); } };
        img.onerror = () => res("");
        img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
      } catch (e) { res(""); }
    });
  }
  async function addFilledTemplateButton() {
    try {
      const r = await fetch("/label-spec/proof-template.json", { cache: "no-store" });
      if (!r.ok || !(await r.json()).available) return;
    } catch (e) { return; }
    const bar = document.querySelector("#proofpanel .actions");
    if (!bar || $("pl-pdf")) return;
    const b = document.createElement("button");
    b.type = "button"; b.className = "btn"; b.id = "pl-pdf";
    b.textContent = "Filled proof template (PDF)";
    b.title = "Download the fillable Proof Template with this spec filled in";
    b.addEventListener("click", downloadFilledTemplate);
    bar.insertBefore(b, $("pl-xfdf") || $("printproof"));
  }

  /* ---------- 3. shared specs on the Proof Library host ---------- */
  const notAllowed = msg => { try { return new DOMException(msg, "NotAllowedError"); } catch (e) { const x = new Error(msg); x.name = "NotAllowedError"; return x; } };
  const notFound = msg => { try { return new DOMException(msg, "NotFoundError"); } catch (e) { const x = new Error(msg); x.name = "NotFoundError"; return x; } };
  const url = name => API + "/" + encodeURIComponent(name);
  let listed = new Map();
  const fileOf = (name, c) => ({ name, lastModified: c.mod, size: c.text.length, text: async () => c.text });
  function handle(name, fromList) {
    return {
      kind: "file", name,
      async getFile() {
        if (fromList && listed.has(name)) return fileOf(name, listed.get(name));
        const r = await fetch(url(name), { cache: "no-store" });
        if (r.status === 404) throw notFound(name);
        if (!r.ok) throw notAllowed(await r.text());
        const c = { mod: +r.headers.get("X-Modified-Ms") || Date.now(), text: await r.text() };
        listed.set(name, c);
        return fileOf(name, c);
      },
      async createWritable() {
        let buf = "";
        return {
          async write(s) { buf += String(s); },
          async close() {
            const r = await fetch(url(name), { method: "PUT", headers: { "Content-Type": "application/json" }, body: buf });
            if (!r.ok) throw notAllowed(await r.text());
            const j = await r.json();
            listed.set(name, { mod: j.mod, text: buf });
          }
        };
      }
    };
  }
  const HOST_DIR = {
    kind: "directory", name: "Proof Library shared Label Specs", proofLibraryHost: true,
    async *entries() {
      const r = await fetch(API, { cache: "no-store" });
      if (!r.ok) throw notAllowed(await r.text());
      const j = await r.json();
      listed = new Map(j.specs.map(s => [s.name, { mod: s.mod, text: s.text }]));
      for (const n of listed.keys()) yield [n, handle(n, true)];
    },
    async getFileHandle(name) { return handle(name, false); },
    async removeEntry(name) {
      const r = await fetch(url(name), { method: "DELETE" });
      if (!r.ok && r.status !== 404) throw notAllowed(await r.text());
      listed.delete(name);
    },
    async queryPermission() { return "granted"; },
    async requestPermission() { return "granted"; }
  };
  function installHost(folderLabel) {
    HOST_DIR.name = folderLabel || HOST_DIR.name;
    const origLoad = window.loadFolder;
    /* a folder this browser remembered from elsewhere never replaces the host folder */
    window.loadFolder = async function () { DIR = HOST_DIR; return origLoad.apply(this, arguments); };
    window.pickFolder = async function () { $("jobmsg").textContent = "Specs are saved on the Proof Library host, so there is no folder to pick here."; };
    window.forgetFolder = async function () {};
    window.renderFolderBar = function () {
      const fb = $("folderbar");
      fb.className = "folderbar" + (dirOK ? "" : " warn");
      fb.innerHTML = dirOK
        ? `<div class="fbtext">Saving to the Proof Library host &middot; <b>${esc(HOST_DIR.name)}</b> &middot; ${FJOBS.length} spec${FJOBS.length === 1 ? "" : "s"}<small>Everyone using the Proof Library host sees these specs. Deleted specs are kept in a _Deleted folder on the host.</small></div><button type="button" class="btn" data-fb="refresh">Refresh</button>`
        : `<div class="fbtext">Can't reach the Proof Library host's Label Specs folder.<small>Specs save on this computer until it is back.</small></div><button type="button" class="btn primary" data-fb="reconnect">Try again</button>`;
    };
    DIR = HOST_DIR; dirOK = true; VIEW = "folder";
    return loadFolder().then(() => { if (!$("jobsview").hidden) renderJobs(); });
  }
  function addHomeLink() {
    const bar = document.querySelector("header .hbtns");
    if (!bar || $("pl-home")) return;
    const a = document.createElement("a");
    a.id = "pl-home"; a.className = "btn"; a.href = "/"; a.textContent = "Proof Library";
    a.title = "Back to Proof Search";
    a.style.textDecoration = "none"; a.style.color = "var(--ink)";
    bar.insertBefore(a, bar.firstChild);
  }
  async function hostSetup() {
    if (!onHost) return;
    addHomeLink();
    addFilledTemplateButton();
    try {
      const r = await fetch(API + "?probe=1", { cache: "no-store" });
      if (!r.ok) return;
      const j = await r.json();
      if (j && j.app === APP) await installHost(j.folder);
    } catch (e) {}
  }

  window.ProofLibraryBridge = { parseSize, templateFields, xfdf, HOST_DIR };
  addTemplateButton();
  prefillFromHash();
  window.addEventListener("hashchange", prefillFromHash);
  hostSetup();
})();
