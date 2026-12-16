"""Desktop smoke test on a disposable copy, including filter and saved state."""
import tempfile,shutil,tkinter as tk
from tkinter import ttk
from pathlib import Path
from proof_lookup import DEMO_BOOK,sha256
from customer_control import desktop,item_record,add_items,read_state,save_followup

def widgets(w):
    for x in w.winfo_children():
        yield x
        yield from widgets(x)

with tempfile.TemporaryDirectory() as d:
    root=Path(d);book=root/'master.xlsx';shutil.copy2(DEMO_BOOK,book);digest=sha256(book);key,item=item_record('ZZ New Customer','000123','4 x 6');add_items(book,0,[(key,item)]);save_followup(book,1,key,'Awaiting approval','QA Lead','2026-11-24','fixture request')
    parent=tk.Tk();parent.withdraw();win=desktop(parent,book,root);parent.update_idletasks();parent.update();tree=next(w for w in widgets(win) if isinstance(w,ttk.Treeview));combo=next(w for w in widgets(win) if isinstance(w,ttk.Combobox) and 'missing' in w.cget('values'));combo.set('missing');parent.update();assert len(tree.get_children())==1;assert tree.item(tree.get_children()[0],'values')[1]=='000123';tree.selection_set(tree.get_children()[0]);parent.update();assert read_state(book)['followups'][key]['owner']=='QA Lead';assert sha256(book)==digest;win.destroy();parent.destroy();print('PASS: Customer control desktop loads, filters new items, retains follow-up and leaves workbook intact.')
