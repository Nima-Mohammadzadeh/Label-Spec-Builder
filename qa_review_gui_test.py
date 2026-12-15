"""Desktop V2.20 QA review-priority filter, using bundled workbook only."""
import tkinter as tk
from tkinter import ttk
from proof_lookup import launch_gui,DEMO_BOOK,DEFAULT_ROOT,load_library
from qa_workflow import signal
expected={key:sum(signal(p)['bucket']==key for p in load_library(DEMO_BOOK).records) for key in ('renewal','approval')}
import traceback
base=tk.Tk
errors=[]
class Harness(base):
    def mainloop(self,*args,**kwargs):
        def walk(w):
            yield w
            for x in w.winfo_children():yield from walk(x)
        def initial():
            try:
                tree=next(x for x in walk(self) if isinstance(x,ttk.Treeview))
                combo=next(x for x in walk(self) if isinstance(x,ttk.Combobox) and 'Approval not documented' in x.cget('values'))
                assert len(tree.get_children())==808,len(tree.get_children())
                combo.set('Renewal required')
                def renewal():
                    try:
                        assert len(tree.get_children())==expected['renewal'],len(tree.get_children())
                        combo.set('Approval not documented')
                        def approval():
                            try:
                                assert len(tree.get_children())==expected['approval'],len(tree.get_children())
                                combo.set('All proofs')
                                def restored():
                                    try:assert len(tree.get_children())==808
                                    except Exception:errors.append(traceback.format_exc())
                                    print(f'PASS desktop QA: 808 all -> {expected["renewal"]} renewal -> {expected["approval"]} approval undocumented -> 808 restored.')
                                    self.destroy()
                                self.after(350,restored)
                            except Exception:errors.append(traceback.format_exc());self.destroy()
                        self.after(350,approval)
                    except Exception:errors.append(traceback.format_exc());self.destroy()
                self.after(350,renewal)
            except Exception:errors.append(traceback.format_exc());self.destroy()
        self.after(1300,initial)
        self.after(15000,lambda:(errors.append('Desktop review filter timed out'),self.destroy()))
        super().mainloop(*args,**kwargs)
    def report_callback_exception(self,*e):errors.append(''.join(traceback.format_exception(*e)));self.destroy()
tk.Tk=Harness
launch_gui(DEMO_BOOK,DEFAULT_ROOT,allow_publish=False,automatic=False)
if errors:raise RuntimeError('\n'.join(errors))
