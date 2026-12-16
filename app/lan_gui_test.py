"""Exercise new network setup dialog without Windows, firewall, or real registry changes."""
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import json,tempfile
from unittest.mock import patch
from lan_setup import dialog

def walk(w):
    yield w
    for child in w.winfo_children():yield from walk(child)

with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'Host_Configuration.json';path.write_text(json.dumps({'bind':'127.0.0.1','port':8765,'allowed_clients':[],'lan_approved':False,'proof_root':'unchanged'}))
    root=tk.Tk();root.withdraw();result=[]
    def exercise():
        try:
            widgets=list(walk(root));w=next(x for x in widgets if isinstance(x,tk.Toplevel));
            next(x for x in widgets if isinstance(x,ttk.Checkbutton)).invoke()
            next(x for x in widgets if isinstance(x,ttk.Button) and x.cget('text')=='Save LAN settings').invoke()
            c=json.loads(path.read_text());assert c['bind']=='10.44.4.25' and c['allowed_clients']==['10.44.4.0/24'] and c['proof_root']=='unchanged'
            next(x for x in widgets if isinstance(x,ttk.Button) and x.cget('text')=='Copy QA address').invoke();assert w.clipboard_get()=='http://10.44.4.25:8765/'
            next(x for x in widgets if isinstance(x,ttk.Button) and x.cget('text')=='Copy firewall command').invoke();assert '-RemoteAddress' in w.clipboard_get();result.append(True)
        finally:
            for child in root.winfo_children():
                if isinstance(child,tk.Toplevel):child.destroy()
    with patch('lan_setup.local_adapters',return_value=[('10.44.4.25',24,'Ethernet')]),patch('lan_setup.verify_bind'):
        root.after(150,exercise);dialog(root,path)
    root.destroy();assert result==[True]
print('PASS: network setup GUI saves approved scope, preserves source, copies QA URL and scoped firewall command.')
