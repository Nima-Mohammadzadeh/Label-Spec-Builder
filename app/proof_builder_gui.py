"""Proof Builder window: enter the job, pick the label snippet and photos, and
build a finished Printing & Encoding Proof PDF (see proof_builder.py)."""
from __future__ import annotations
import os, sys, subprocess
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / '_vendor'))
import proof_builder, encoding_breakdown, epc_engine, version  # noqa: E402

JOB = [('Proof ID', 'Proof ID'), ('Customer', 'Customer'), ('Part Description', 'Part Description'),
       ('Item Number / UPC', 'UPC or Item Number'), ('Label Size', 'Label Size'), ('PO Number', 'PO'),
       ('Item Type', 'Item Type'), ('Replaces Proof ID', 'Replaces Proof ID')]
SPECS = [('Inlay', 'Inlay'), ('Barcode Type', 'Barcode Type'), ('Human Readable', 'Human Readable'),
         ('Font Type and Size', 'Font Type and Size'), ('Print', 'Print'), ('Printer Speed', 'Printer Speed'),
         ('Printer Darkness', 'Printer Darkness'), ('Rewind Orientation', 'Rewind Orientation')]
IMAGES = [('label', 'Label snippet'), ('scan1', 'Scanning photo 1'), ('scan2', 'Scanning photo 2')]
TYPES = [('Pictures and PDF', '*.jpg *.jpeg *.png *.pdf'), ('All files', '*.*')]


class ProofBuilder:
    def __init__(self, root):
        self.root = root
        root.title(version.title('Proof Builder')); root.configure(bg='#f2f5f8'); root.minsize(980, 600)
        try:
            from branding import set_window_icon; set_window_icon(root)
        except Exception:
            pass
        st = ttk.Style(root)
        st.configure('Card.TLabelframe', background='white'); st.configure('Card.TLabelframe.Label', font=('Segoe UI', 10, 'bold'), foreground='#153a4f')
        head = tk.Frame(root, bg='#123b50', padx=20, pady=12); head.pack(fill='x')
        tk.Label(head, text='PROOF BUILDER', font=('Segoe UI', 18, 'bold'), fg='white', bg='#123b50').pack(anchor='w')
        tk.Label(head, text='Fill in the job, add the label snippet and photos, then build the customer proof PDF.',
                 font=('Segoe UI', 10), fg='#c5dce7', bg='#123b50').pack(anchor='w')
        body = tk.Frame(root, bg='#f2f5f8', padx=16, pady=12); body.pack(fill='both', expand=True)
        body.columnconfigure((0, 1, 2), weight=1, uniform='c')
        self.vars = {}
        self.form(body, 0, 'Job details', JOB)
        self.form(body, 1, 'Print & encoding specifications', SPECS)

        enc = ttk.LabelFrame(body, text='Encoding', padding=10); enc.grid(row=0, column=2, sticky='nsew', padx=4)
        self.enc = {k: tk.StringVar(value=v) for k, v in
                    [('epc_hex', ''), ('scheme', 'SGTIN-96'), ('identifier', ''), ('company_prefix_length', '7'), ('filter', '1'),
                     ('starting_serial', '1')]}
        ttk.Label(enc, text='EPC hex of the first tag (or leave blank and encode below)').pack(anchor='w')
        ttk.Entry(enc, textvariable=self.enc['epc_hex'], font=('Consolas', 10)).pack(fill='x', pady=(2, 8))
        grid = ttk.Frame(enc); grid.pack(fill='x')
        ttk.Label(grid, text='Scheme').grid(row=0, column=0, sticky='w', pady=2)
        ttk.Combobox(grid, textvariable=self.enc['scheme'], values=list(epc_engine.SCHEMES), state='readonly', width=16
                     ).grid(row=0, column=1, sticky='ew', pady=2, padx=(6, 0))
        for r, (k, label) in enumerate([('identifier', 'UPC / GTIN / ID'), ('company_prefix_length', 'Company prefix digits'),
                                        ('filter', 'Filter'), ('starting_serial', 'Starting serial')], 1):
            ttk.Label(grid, text=label).grid(row=r, column=0, sticky='w', pady=2)
            ttk.Entry(grid, textvariable=self.enc[k], width=18).grid(row=r, column=1, sticky='ew', pady=2, padx=(6, 0))
        grid.columnconfigure(1, weight=1)
        ttk.Button(enc, text='Preview breakdown', command=self.preview).pack(fill='x', pady=(8, 4))
        self.out = tk.Text(enc, height=9, width=36, font=('Consolas', 8), relief='flat', background='#f6f9fb', wrap='none')
        self.out.pack(fill='both', expand=True)

        pics = ttk.LabelFrame(body, text='Pictures', padding=10); pics.grid(row=1, column=0, columnspan=3, sticky='ew', padx=4, pady=(10, 0))
        self.pics = {}
        for c, (k, label) in enumerate(IMAGES):
            self.pics[k] = tk.StringVar()
            f = ttk.Frame(pics); f.grid(row=0, column=c, sticky='ew', padx=6); pics.columnconfigure(c, weight=1)
            ttk.Button(f, text=f'Choose {label.lower()}…', command=lambda k=k, l=label: self.pick(k, l)).pack(fill='x')
            ttk.Label(f, textvariable=self.pics[k], foreground='#536875', width=30).pack(anchor='w')

        foot = tk.Frame(root, bg='#f2f5f8', padx=20, pady=10); foot.pack(fill='x')
        self.status = tk.StringVar(value='JPEG, PNG or PDF pictures. The proof stays fillable so the customer can approve and sign in Acrobat.')
        tk.Label(foot, textvariable=self.status, bg='#f2f5f8', fg='#536875').pack(side='left')
        ttk.Button(foot, text='Build proof PDF…', command=self.build).pack(side='right')
        ttk.Button(foot, text='Clear', command=self.clear).pack(side='right', padx=6)

    def form(self, parent, col, title, rows):
        box = ttk.LabelFrame(parent, text=title, padding=10); box.grid(row=0, column=col, sticky='nsew', padx=4)
        for r, (label, name) in enumerate(rows):
            ttk.Label(box, text=label).grid(row=r, column=0, sticky='w', pady=3)
            v = self.vars[name] = tk.StringVar()
            w = ttk.Combobox(box, textvariable=v, values=['UPC', 'Non-UPC'], state='readonly', width=18) if name == 'Item Type' \
                else ttk.Entry(box, textvariable=v, width=20)
            w.grid(row=r, column=1, sticky='ew', pady=3, padx=(8, 0))
        box.columnconfigure(1, weight=1)

    def pick(self, key, label):
        p = filedialog.askopenfilename(parent=self.root, title=f'Choose {label.lower()}', filetypes=TYPES)
        if p:
            self.pics[key].set(p)

    def encoding(self):
        e = {k: v.get().strip() for k, v in self.enc.items()}
        if not e['epc_hex'] and not e['identifier'] and e['scheme'] == 'SGTIN-96':
            upc = self.vars['UPC or Item Number'].get().strip()
            if upc.replace(' ', '').replace('-', '').isdigit():
                e['identifier'] = upc
        return e if (e['epc_hex'] or e['identifier']) else None

    def preview(self):
        self.out.delete('1.0', 'end')
        try:
            e = self.encoding()
            if not e:
                raise ValueError('Enter an EPC hex value, or the UPC / identifier to encode.')
            b = encoding_breakdown.breakdown(e)
            lines = [f"{b.get('scheme', '')}  {b.get('epc_hex', '')}", b.get('uri', ''), '']
            lines += [f"{r['field']:<15}{r['bits']:>3}  {r['value']}" for r in b.get('rows', [])]
            lines += [''] + [f"#{t['serial']:<8} {t['epc_hex']}" for t in b.get('tags', [])[:3]] + b.get('warnings', [])
            self.out.insert('1.0', '\n'.join(lines))
        except Exception as exc:
            self.out.insert('1.0', f'Cannot build the breakdown:\n{exc}')

    def build(self):
        values = {k: v.get().strip() for k, v in self.vars.items() if v.get().strip()}
        if not values.get('Customer'):
            messagebox.showwarning('Proof Builder', 'Enter the customer first.', parent=self.root); return
        name = ' '.join(x for x in [values.get('Customer'), values.get('UPC or Item Number') or values.get('Part Description'), 'Proof'] if x)
        name = ''.join(ch for ch in name if ch not in '<>:"/\\|?*').strip()
        out = filedialog.asksaveasfilename(parent=self.root, title='Save proof PDF', defaultextension='.pdf',
                                           initialfile=name + '.pdf', filetypes=[('PDF', '*.pdf')])
        if not out:
            return
        try:
            path = proof_builder.build_proof(values, out, self.pics['label'].get() or None,
                                             [p for p in (self.pics['scan1'].get(), self.pics['scan2'].get()) if p],
                                             self.encoding())
        except Exception as exc:
            messagebox.showerror('Proof Builder', f'The proof was not built.\n\n{exc}', parent=self.root); return
        self.status.set(f'Saved {path}')
        if messagebox.askyesno('Proof Builder', f'Proof saved:\n{path}\n\nOpen it now?', parent=self.root):
            open_file(path)

    def clear(self):
        for v in list(self.vars.values()) + list(self.pics.values()):
            v.set('')
        self.enc['epc_hex'].set(''); self.enc['identifier'].set(''); self.out.delete('1.0', 'end')


def open_file(path):
    if os.name == 'nt':
        os.startfile(str(path))  # noqa
    else:
        subprocess.Popen(['xdg-open', str(path)])


def main():
    if not proof_builder.TEMPLATE.is_file():
        tk.Tk().withdraw(); messagebox.showerror('Proof Builder', f'Proof template not found:\n{proof_builder.TEMPLATE}'); return
    root = tk.Tk(); ProofBuilder(root); root.mainloop()


if __name__ == '__main__':
    main()
