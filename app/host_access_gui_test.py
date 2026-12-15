import json,tempfile,tkinter as tk
from pathlib import Path
from unittest.mock import patch
from tkinter import messagebox,ttk
from hosted_management import access_dialog,verify_password
with tempfile.TemporaryDirectory() as d:
    cfg=Path(d)/'host.json';cfg.write_text(json.dumps({'bind':'127.0.0.1','host_access':'read-only'}))
    root=tk.Tk();root.withdraw()
    with patch.object(messagebox,'showinfo'),patch.object(messagebox,'showerror') as error:
        access_dialog(root,cfg);root.update();w=root.winfo_children()[0]
        def descendants(x):
            return [y for c in x.winfo_children() for y in [c]+descendants(c)]
        all_widgets=descendants(w)
        next(x for x in all_widgets if isinstance(x,ttk.Radiobutton) and 'protected' in x.cget('text')).invoke()
        entries=[x for x in all_widgets if isinstance(x,ttk.Entry)]
        for entry in entries[:2]:entry.insert(0,'test secure password')
        next(x for x in all_widgets if isinstance(x,ttk.Button) and x.cget('text')=='Save hosted access').invoke()
        root.update();assert not error.called;data=json.loads(cfg.read_text());assert data['host_access']=='management';assert verify_password('test secure password',data['management_password'])
    root.destroy()
print('PASS: hosted access GUI saves selected mode and hashed password.')
