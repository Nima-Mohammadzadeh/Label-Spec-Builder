from test_fixture_approval import fixture_publish
import tempfile, shutil, time, traceback, threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
from proof_lookup import launch_gui, DEMO_BOOK, load_library
from new_proof_scanner import scan,publish
from dataclasses import replace
from pypdf import PdfWriter

base=tk.Tk
with tempfile.TemporaryDirectory() as td:
    root=Path(td)/'Proofs'; root.mkdir(); book=Path(td)/'master.xlsx';shutil.copy2(DEMO_BOOK,book)
    errors=[]; finished=[]
    messagebox.showerror=lambda *a,**k:errors.append(str(a))
    def walk(w):
        yield w
        for c in w.winfo_children():yield from walk(c)
    class Window(base):
        def mainloop(self,*args,**kwargs):
            tree=next(w for w in walk(self) if isinstance(w,ttk.Treeview)); started=False; deadline=time.monotonic()+40
            def update_external():
                try:
                    p=root/'Customer'/'external.pdf';p.parent.mkdir();wr=PdfWriter();wr.add_blank_page(width=603,height=701);wr.write(p)
                    c=replace(scan(book,root)[0][0],item='001234567890',size='4 x 6',classification='UPC');fixture_publish(book,root,c,approval_confirmed=True);finished.append(True)
                except Exception:errors.append(traceback.format_exc())
            def tick():
                nonlocal started
                if errors or time.monotonic()>deadline:
                    if not errors:errors.append('Automatic refresh timeout')
                    self.destroy();return
                n=len(tree.get_children())
                if n==808 and not started:
                    started=True;threading.Thread(target=update_external,daemon=True).start()
                if n==809 and finished:
                    assert load_library(book).records[-1].item=='001234567890';self.destroy();return
                self.after(100,tick)
            self.after(100,tick);super().mainloop(*args,**kwargs)
        def report_callback_exception(self,*e):errors.append(''.join(traceback.format_exception(*e)));self.destroy()
    tk.Tk=Window
    try:launch_gui(str(book),str(root),allow_publish=False,automatic=False,refresh_seconds=.5)
    finally:tk.Tk=base
    if errors:raise RuntimeError(errors)
    assert finished
print('PASS: separate QA window automatically refreshed from 808 to 809 proofs after an external publish.')
