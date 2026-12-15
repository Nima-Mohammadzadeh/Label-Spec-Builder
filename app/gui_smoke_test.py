"""Exercise the UI against the bundled workbook. Requires a graphical desktop."""
import tkinter as tk
from tkinter import ttk
from proof_lookup import launch_gui,DEMO_BOOK,DEFAULT_ROOT
import traceback
base=tk.Tk
errors=[]
counts=[]
class TestWindow(base):
    def mainloop(self,*args,**kwargs):
        def walk(w):
            yield w
            for ch in w.winfo_children(): yield from walk(ch)
        def check_loaded():
            try:
                tree=next(w for w in walk(self) if isinstance(w,ttk.Treeview))
                counts.append(len(tree.get_children()));assert counts[-1]==808,counts[-1]
                # Search entry is the third ttk.Entry; first two are workbook and proof folder.
                entry=next(w for w in walk(self) if isinstance(w,ttk.Entry) and not isinstance(w,ttk.Combobox) and w.get()=='')
                entry.insert(0,'087818100634')
                def check_filtered():
                    try:
                        rows=[tree.item(x,'values') for x in tree.get_children()]
                        assert rows and all('087818100634' in r[1] for r in rows),rows
                        counts.append(len(rows));tree.selection_set(tree.get_children()[0]); self.update()
                        button=next(w for w in walk(self) if isinstance(w,ttk.Button) and w.cget('text')=='Copy UPC / Item')
                        button.invoke();assert self.clipboard_get()=='087818100634'
                        entry.delete(0,'end')
                        def check_reset():
                            try:
                                assert len(tree.get_children())==808
                                print('GUI smoke test passed: 808 loaded, UPC filter, selection, clipboard and reset.')
                            except Exception as exc: errors.append(traceback.format_exc())
                            self.destroy()
                        self.after(300,check_reset)
                    except Exception:
                        errors.append(traceback.format_exc());self.destroy()
                self.after(300,check_filtered)
            except Exception:
                errors.append(traceback.format_exc());self.destroy()
        self.after(1600,check_loaded)
        self.after(10000,lambda: (errors.append('GUI test timed out'),self.destroy()))
        super().mainloop(*args,**kwargs)
    def report_callback_exception(self,*exc):
        errors.append(''.join(traceback.format_exception(*exc)));self.destroy()
tk.Tk=TestWindow
launch_gui(DEMO_BOOK,DEFAULT_ROOT)
if errors: raise RuntimeError('\n'.join(errors))
