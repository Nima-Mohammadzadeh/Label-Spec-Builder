"""Actual Tk monitor integration test, with intercepted notification dialogs."""
import tempfile, shutil, traceback, os
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
import new_proof_scanner as scanner
from pypdf import PdfWriter

alerts=[];errors=[];base=tk.Tk
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp);root=tmp/'Proofs';root.mkdir();book=tmp/'master.xlsx';shutil.copy2(scanner.HERE/'Proof_Registry_Optimized.xlsx',book)
    scanner.DEFAULT_ROOT=str(root);scanner.DEFAULT_BOOK=str(book);os.environ['LOCALAPPDATA']=str(tmp);original=scanner.sha256(book)
    def pdf(name,width):
        p=root/'New Customer'/name;p.parent.mkdir(exist_ok=True);w=PdfWriter();w.add_blank_page(width=width,height=792);w.write(p)
    pdf('First.pdf',612)
    def fake_alert(title,body,**kwargs):
        if title!='New proofs detected':raise AssertionError(title)
        alerts.append(body);return True
    messagebox.askyesno=fake_alert
    class TestWindow(base):
        def mainloop(self,*args,**kwargs):
            def walk(w):
                yield w
                for ch in w.winfo_children():yield from walk(ch)
            def check_first():
                try:
                    assert len(alerts)==1,alerts
                    tree=next(w for w in walk(self) if isinstance(w,ttk.Treeview));assert len(tree.get_children())==1
                    assert tree.selection(), 'Review now did not select proof'
                    # Locate review field by current text (the customer hint), then edit.
                    field=next(w for w in walk(self) if isinstance(w,ttk.Entry) and w.get()=='New Customer');field.delete(0,'end');field.insert(0,'Draft Customer Edited')
                    def check_repeat():
                        try:
                            assert len(alerts)==1,alerts
                            assert field.get()=='Draft Customer Edited',field.get()
                            pdf('Second.pdf',613)
                            def check_new():
                                try:
                                    assert len(alerts)==2,alerts
                                    assert len(tree.get_children())==2
                                    assert field.get()=='Draft Customer Edited',field.get()
                                    assert scanner.sha256(book)==original
                                    toggle=next(w for w in walk(self) if isinstance(w,ttk.Checkbutton) and w.cget('text')=='Monitor automatically');toggle.invoke();pdf('Third.pdf',614)
                                    def check_pause():
                                        try:
                                            assert len(alerts)==2,alerts
                                            assert len(tree.get_children())==2
                                            assert scanner.sha256(book)==original
                                            print('Monitor GUI passed: initial alert, no repeat, second arrival, draft preserved, pause, workbook unchanged.')
                                        except Exception:errors.append(traceback.format_exc())
                                        self.destroy()
                                    self.after(2500,check_pause)
                                except Exception:errors.append(traceback.format_exc());self.destroy()
                            self.after(2600,check_new)
                        except Exception:errors.append(traceback.format_exc());self.destroy()
                    self.after(2500,check_repeat)
                except Exception:errors.append(traceback.format_exc());self.destroy()
            self.after(2200,check_first);self.after(15000,lambda:(errors.append('Timed out'),self.destroy()));super().mainloop(*args,**kwargs)
        def report_callback_exception(self,*exc):errors.append(''.join(traceback.format_exception(*exc)));self.destroy()
    tk.Tk=TestWindow;scanner.gui(interval=1.0)
if errors:raise RuntimeError('\n'.join(errors))
