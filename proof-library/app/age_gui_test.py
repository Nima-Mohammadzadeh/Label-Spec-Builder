"""Desktop age filter smoke test; no live proof or workbook modifications."""
import tkinter as tk
from tkinter import ttk
from datetime import date
from proof_lookup import launch_gui,DEMO_BOOK,load_library
from proof_age import counts,AGE_LABELS
import tempfile,traceback
base=tk.Tk;errors=[];passed=[]
expected=counts(load_library(DEMO_BOOK).records,date.today())
class Window(base):
    def mainloop(self,*a,**k):
        def walk(w):
            yield w
            for ch in w.winfo_children():yield from walk(ch)
        def check():
            try:
                widgets=list(walk(self)); tree=next(w for w in widgets if isinstance(w,ttk.Treeview)); box=next(w for w in widgets if isinstance(w,ttk.Combobox) and AGE_LABELS['due'] in w.cget('values'))
                assert len(tree.get_children())==808
                box.set(AGE_LABELS['due'])
                def due():
                    try:
                        assert len(tree.get_children())==expected['due'],(len(tree.get_children()),expected)
                        assert all('age_due' in tree.item(x,'tags') for x in tree.get_children())
                        box.set(AGE_LABELS['current']);self.after(350,current)
                    except Exception:errors.append(traceback.format_exc());self.destroy()
                def current():
                    try:
                        assert len(tree.get_children())==expected['current']; box.set(AGE_LABELS['unknown']);self.after(350,unknown)
                    except Exception:errors.append(traceback.format_exc());self.destroy()
                def unknown():
                    try:
                        assert len(tree.get_children())==expected['unknown'];box.set(AGE_LABELS['']);self.after(350,reset)
                    except Exception:errors.append(traceback.format_exc());self.destroy()
                def reset():
                    try:assert len(tree.get_children())==808;passed.append(True)
                    except Exception:errors.append(traceback.format_exc())
                    self.destroy()
                self.after(350,due)
            except Exception:errors.append(traceback.format_exc());self.destroy()
        self.after(1800,check);self.after(12000,lambda:(errors.append('Timeout'),self.destroy()));super().mainloop(*a,**k)
    def report_callback_exception(self,*exc):errors.append(''.join(traceback.format_exception(*exc)));self.destroy()
tk.Tk=Window
with tempfile.TemporaryDirectory() as d:launch_gui(DEMO_BOOK,d,allow_publish=False,automatic=False)
assert passed and not errors,errors
print('PASS: desktop all/due/current/unknown filters and row warnings.')
