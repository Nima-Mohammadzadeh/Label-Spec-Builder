"""Draft preservation and debounce in the actual Customer Control Tk window."""
import tempfile,shutil,time,tkinter as tk
from tkinter import ttk
from pathlib import Path
from proof_lookup import DEMO_BOOK,sha256
from customer_control import desktop,item_record,add_items,read_state

def widgets(w):
    for x in w.winfo_children():
        yield x
        yield from widgets(x)

def settle(parent):
    until=time.monotonic()+0.25
    while time.monotonic()<until:parent.update();time.sleep(0.01)

with tempfile.TemporaryDirectory() as d:
    root=Path(d);book=root/'master.xlsx';shutil.copy2(DEMO_BOOK,book);digest=sha256(book)
    a,item=item_record('ZZ New Customer','000123','4x6');b,other=item_record('YY New Customer','000456','4x6');add_items(book,0,[(a,item),(b,other)])
    parent=tk.Tk();parent.withdraw();win=desktop(parent,book,root);parent.update();allwidgets=list(widgets(win));tree=next(w for w in allwidgets if isinstance(w,ttk.Treeview));combo=next(w for w in allwidgets if isinstance(w,ttk.Combobox) and 'missing' in w.cget('values'));combo.set('missing');settle(parent)
    target=next(i for i in tree.get_children() if tree.item(i,'values')[1]=='000123');tree.selection_set(target);settle(parent)
    entries=[w for w in allwidgets if isinstance(w,ttk.Entry) and not isinstance(w,ttk.Combobox)];query,owner,next_date,note=entries
    owner.insert(0,'Draft QA owner');note.insert(0,'Draft request information');query.insert(0,'ZZ');settle(parent)
    assert len(tree.get_children())==1,tree.get_children();assert tree.item(tree.selection()[0],'values')[1]=='000123';assert owner.get()=='Draft QA owner';assert note.get()=='Draft request information';assert read_state(book)['followups']=={};assert sha256(book)==digest
    win.destroy();parent.destroy();print('PASS: debounced filters keep the selected item and its unsaved follow-up fields; no data writes.')
