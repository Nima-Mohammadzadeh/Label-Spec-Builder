"""Verify deliberate replacement from the integrated review UI while scanning."""
from tkinter import simpledialog
from datetime import date
simpledialog.askstring=lambda title,*a,**k: date.today().isoformat() if title=='Customer approval date' else 'TEST FIXTURE'
from test_fixture_approval import fixture_publish
import os, shutil, tempfile, time, threading, traceback
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
from unittest.mock import patch
from proof_lookup import launch_gui, DEMO_BOOK, load_library, sha256
from pypdf import PdfWriter
import new_proof_scanner as scanner

def run():
    errors=[]; notices=[]; scan_started=threading.Event(); release=threading.Event(); count=[0]; base=tk.Tk; actual_scan=scanner.scan
    with tempfile.TemporaryDirectory() as td, patch.dict(os.environ,{'LOCALAPPDATA':td}):
        root=Path(td)/'Proofs'; folder=root/'Excelta';folder.mkdir(parents=True);book=Path(td)/'master.xlsx';shutil.copy2(DEMO_BOOK,book);before=load_library(book);digest=sha256(book)
        old=folder/'old.pdf';w=PdfWriter();w.add_blank_page(width=611,height=792);w.write(old)
        from dataclasses import replace
        prior=replace(actual_scan(book,root)[0][0],customer='Excelta',item='TEST-REV-100',size='1.764 x 0.7188',classification='Non-UPC')
        fixture_publish(book,root,prior,approval_confirmed=True);before=load_library(book);digest=sha256(book);oldpath=folder/f'Excelta - {prior.id} - {prior.date}.pdf'
        pdf=folder/'new.pdf';w=PdfWriter();w.add_blank_page(width=612,height=792);w.write(pdf)
        def slow_scan(*a,**k):
            count[0]+=1
            if count[0]==2:
                scan_started.set();assert release.wait(25),'Test scan gate timed out'
            return actual_scan(*a,**k)
        def walk(w):
            yield w
            for ch in w.winfo_children():yield from walk(ch)
        class Window(base):
            def mainloop(self,*a,**kw):
                tabs=next(x for x in walk(self) if isinstance(x,ttk.Notebook));monitor=self.nametowidget(tabs.tabs()[1]);tree=next(x for x in walk(monitor) if isinstance(x,ttk.Treeview));button=next(x for x in walk(monitor) if isinstance(x,ttk.Button) and x.cget('text')=='Publish Selected Reviewed Proof');entries=[x for x in walk(monitor) if isinstance(x,ttk.Entry)]
                def wait(pred,then,limit=45):
                    end=time.monotonic()+limit
                    def tick():
                        try:
                            if errors:raise AssertionError(errors)
                            if pred():then()
                            elif time.monotonic()>end:raise AssertionError('Wait timeout')
                            else:self.after(100,tick)
                        except Exception:errors.append(traceback.format_exc());release.set();self.destroy()
                    self.after(100,tick)
                def fill():
                    tabs.select(monitor);tree.selection_set('0');self.update();assert str(button.cget('state'))=='disabled'
                    for x,val in zip(entries,['Excelta','TEST-REV-100','1.764 x 0.7188','Non-UPC','Harmoni Like Run']):
                        if isinstance(x,ttk.Combobox):x.set(val)
                        else:x.delete(0,'end');x.insert(0,val)
                    wait(scan_started.is_set,queue_publish)
                def queue_publish():
                    assert str(button.cget('state'))=='normal','Cannot publish while monitoring'
                    button.invoke();assert str(button.cget('state'))=='disabled';assert sha256(book)==digest
                    release.set();wait(lambda:any(x[0]=='Published' for x in notices),done)
                def done():
                    after=load_library(book);assert len(after.records)==809;assert after.records[:-1]==before.records[:-1];assert after.records[-1].id!=prior.id;assert not oldpath.exists();assert len(list((root/'_Superseded_Proofs').rglob('*.pdf')))==1
                    assert after.records[-1].item=='TEST-REV-100';assert after.records[-1].size=='1.764 x 0.7188';assert after.records[-1].classification=='Non-UPC'
                    assert len(list(book.parent.glob('master_Backup_*.xlsx')))==2
                    assert not pdf.exists();target=next(folder.glob('Excelta - PF-*.pdf'));assert after.records[-1].id in target.name;assert target.name in after.records[-1].path;assert tree.set('0','name')==target.name
                    print('PASS: Non-UPC fields enable publish during active scan, queue once, replace the selected active proof; preserve 808 unrelated records; archive previous PDF and update queue filename.');self.destroy()
                wait(lambda:bool(tree.get_children()),fill);self.after(90000,lambda:(errors.append('overall timeout'),release.set(),self.destroy()));super().mainloop(*a,**kw)
            def report_callback_exception(self,*args):errors.append(''.join(traceback.format_exception(*args)));release.set();self.destroy()
        with patch.object(scanner,'scan',slow_scan),patch.object(tk,'Tk',Window),patch.object(messagebox,'askyesno',return_value=True),patch.object(messagebox,'askyesnocancel',return_value=True),patch.object(messagebox,'showinfo',side_effect=lambda *a,**k:notices.append(a)),patch.object(messagebox,'showerror',side_effect=lambda *a,**k:errors.append(str(a))),patch.object(messagebox,'showwarning',side_effect=lambda *a,**k:errors.append(str(a))):
            launch_gui(str(book),str(root),interval=1,allow_publish=True)
        if errors:raise RuntimeError('\n'.join(errors))
if __name__=='__main__':run()
