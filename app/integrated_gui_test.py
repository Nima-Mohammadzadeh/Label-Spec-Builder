"""End-to-end checks of one-window lookup + monitor with disposable data only."""
from tkinter import simpledialog
from datetime import date
simpledialog.askstring=lambda title,*a,**k: date.today().isoformat() if title=='Customer approval date' else 'TEST FIXTURE'
import os, shutil, tempfile, time, traceback
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
from proof_lookup import launch_gui, DEMO_BOOK, load_library, sha256
import new_proof_scanner as scanner
from pypdf import PdfWriter

base=tk.Tk

def run(qa_only=False):
    errors=[]; alerts=[]; notices=[]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp); root=tmp/'Proofs'; root.mkdir(); book=tmp/'master.xlsx'; shutil.copy2(DEMO_BOOK,book)
        old=load_library(book); digest=sha256(book); os.environ['LOCALAPPDATA']=str(tmp)
        def make_pdf(name,width):
            p=root/'New Customer'/name;p.parent.mkdir(exist_ok=True);w=PdfWriter();w.add_blank_page(width=width,height=792);w.write(p)
        def ask(title,body,**kwargs):
            if title=='New proofs detected': alerts.append(body); return True
            if title=='Publish reviewed proof' and not qa_only: return True
            raise AssertionError((title,body))
        messagebox.askyesno=ask
        messagebox.showinfo=lambda *a,**k:notices.append(a)
        messagebox.showerror=lambda *a,**k:errors.append(str(a))
        def walk(w):
            yield w
            for ch in w.winfo_children():yield from walk(ch)
        class TestWindow(base):
            def mainloop(self,*args,**kwargs):
                def wait_for(pred,then,limit=25):
                    deadline=time.monotonic()+limit
                    def step():
                        try:
                            if errors:raise RuntimeError(errors)
                            if pred():then()
                            elif time.monotonic()>deadline:raise AssertionError('Condition timed out: '+str(then))
                            else:self.after(100,step)
                        except Exception:errors.append(traceback.format_exc());self.destroy()
                    self.after(100,step)
                tabs=next(w for w in walk(self) if isinstance(w,ttk.Notebook));pages=[self.nametowidget(n) for n in tabs.tabs()]; search,monitor=pages
                lookup=next(w for w in walk(search) if isinstance(w,ttk.Treeview)); pending=next(w for w in walk(monitor) if isinstance(w,ttk.Treeview))
                pub=next(w for w in walk(monitor) if isinstance(w,ttk.Button) and w.cget('text')=='Publish Selected Reviewed Proof')
                def initial():
                    assert tabs.select()==str(search),tabs.select(); assert len(lookup.get_children())==808
                    assert len(alerts)==0;make_pdf('new.pdf',612)
                    wait_for(lambda:len(alerts)==1 and len(pending.get_children())==1,detected)
                def detected():
                    assert tabs.select()==str(monitor);assert pending.selection();assert sha256(book)==digest
                    if qa_only:
                        assert str(pub.cget('state'))=='disabled';pub.invoke();assert sha256(book)==digest
                        print('Integrated QA mode: background detection, prompt, tab navigation, publishing disabled, workbook unchanged.');self.destroy();return
                    controls=[w for w in walk(monitor) if isinstance(w,ttk.Entry)]
                    assert len(controls)==5,len(controls)
                    for w,v in zip(controls,['New Customer','001234567890','4 x 6 in','UPC','Test proof']):
                        if isinstance(w,ttk.Combobox):w.set(v)
                        else:w.delete(0,'end');w.insert(0,v)
                    tabs.select(search)
                    self.after(2400,lambda:wait_for(lambda:len(pending.get_children())==1,repeat))
                def repeat():
                    assert len(alerts)==1,alerts;assert tabs.select()==str(search)
                    assert sha256(book)==digest; tabs.select(monitor)
                    controls=[w for w in walk(monitor) if isinstance(w,ttk.Entry)]
                    assert controls[1].get()=='001234567890';assert controls[2].get()=='4 x 6 in';assert str(pub.cget('state'))=='normal'
                    pub.invoke();wait_for(lambda:len(lookup.get_children())==809 and any(a[0]=='Published' for a in notices),published,limit=40)
                def published():
                    after=load_library(book);assert after.records[:-1]==old.records;assert after.records[-1].item=='001234567890';assert len(after.records)==809
                    assert list(book.parent.glob('master_Backup_*.xlsx'));tabs.select(search)
                    print('Integrated admin mode: initial search, background alert, review navigation, no repeat alert, draft preservation, publishing and automatic lookup refresh (809 records).');self.destroy()
                wait_for(lambda:len(lookup.get_children())==808,initial)
                self.after(65000,lambda:(errors.append('GUI test overall timeout'),self.destroy()));super().mainloop(*args,**kwargs)
            def report_callback_exception(self,*exc):errors.append(''.join(traceback.format_exception(*exc)));self.destroy()
        tk.Tk=TestWindow
        try:launch_gui(str(book),str(root),interval=0.8,allow_publish=not qa_only)
        finally:tk.Tk=base
        if errors:raise RuntimeError('\n'.join(errors))

if __name__=='__main__':
    import sys
    run('--qa-only' in sys.argv)
