from test_fixture_approval import fixture_publish
import os,tempfile,shutil,unittest,zipfile
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
import new_proof_scanner as sc
from pypdf import PdfWriter
from proof_lookup import DEMO_BOOK,load_library,resolve_pdf,sha256
class RevisionTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)/'Proofs';self.folder=self.root/'Test';self.folder.mkdir(parents=True);self.book=Path(t.name)/'master.xlsx';shutil.copy2(DEMO_BOOK,self.book)
        self.original=load_library(self.book).records;self.old=self.make('first.pdf',601,'4 x 6');fixture_publish(self.book,self.root,self.old,approval_confirmed=True)
        self.lib=load_library(self.book);self.prev=self.lib.records[-1];self.oldpath=resolve_pdf(self.prev,self.lib,self.root)[0];self.new=self.make('revision.pdf',602,'4 x 5');self.digest=sha256(self.book)
    def make(self,name,width,size):
        p=self.folder/name;w=PdfWriter();w.add_blank_page(width=width,height=792);w.write(p)
        c=next(x for x in sc.scan(self.book,self.root)[0] if x.path==str(p));return replace(c,customer='Test QA',item='000123456789',classification='UPC',size=size)
    def intact(self):
        self.assertEqual(sha256(self.book),self.digest);self.assertEqual(sha256(self.oldpath),self.old.sha);self.assertEqual(sha256(self.new.path),self.new.sha)
    def test_replace(self):
        self.assertEqual(sc.replacement_matches(self.lib,self.new),[self.prev]);backup=fixture_publish(self.book,self.root,self.new,replacement=self.prev,approval_confirmed=True)
        lib=load_library(self.book);self.assertEqual(lib.records[:-1],self.original);self.assertEqual(len(lib.records),809);self.assertEqual(lib.records[-1].id,self.new.id);self.assertEqual(lib.records[-1].size,'4 x 5');self.assertEqual(lib.records[-1].item,'000123456789');self.assertFalse(self.oldpath.exists());self.assertFalse(Path(self.new.path).exists());self.assertEqual(sha256(backup),self.digest)
        arc=list((self.root/'_Superseded_Proofs').rglob('*.pdf'));self.assertEqual(len(arc),1);self.assertEqual(sha256(arc[0]),self.old.sha);self.assertEqual(sha256(resolve_pdf(lib.records[-1],lib,self.root)[0]),self.new.sha)
        with zipfile.ZipFile(self.book) as z:
            h=sc.revision_rows(z);self.assertEqual(len(h),1);self.assertEqual(h[0][1]['A'],self.old.id);self.assertEqual(h[0][1]['W'],self.new.id);self.assertEqual(h[0][1]['D'],'000123456789')
        # Hosted lookup immediately uses the active master, not archived revisions.
        from web_host import Server, RegistryCache
        import threading
        from urllib.request import urlopen
        from urllib.error import HTTPError
        server=Server(('127.0.0.1',0),RegistryCache(self.book,self.root),[]);th=threading.Thread(target=server.serve_forever,daemon=True);th.start();url=f'http://127.0.0.1:{server.server_port}'
        try:
            with urlopen(url+'/pdf/'+self.new.id,timeout=10) as resp:self.assertEqual(resp.read(),resolve_pdf(lib.records[-1],lib,self.root)[0].read_bytes())
            with self.assertRaises(HTTPError) as exc:urlopen(url+'/pdf/'+self.old.id,timeout=10)
            self.assertEqual(exc.exception.code,404);exc.exception.close()
            with urlopen(url+'/?q=000123456789',timeout=10) as resp:
                data=resp.read();self.assertIn(self.new.id.encode(),data);self.assertNotIn(self.old.id.encode(),data)
        finally:server.shutdown();server.server_close();th.join(3)
        self.assertEqual(sc.scan(self.book,self.root)[0],[]);shutil.copy2(arc[0],self.oldpath);self.assertEqual(sc.scan(self.book,self.root)[0],[])
        third=self.make('third.pdf',603,'4 x 4');fixture_publish(self.book,self.root,third,replacement=lib.records[-1],approval_confirmed=True);self.assertEqual(len(load_library(self.book).records),809)
        with zipfile.ZipFile(self.book) as z:self.assertEqual(len(sc.revision_rows(z)),2)
    def test_keep_both(self):
        fixture_publish(self.book,self.root,self.new,approval_confirmed=True);lib=load_library(self.book);self.assertEqual(len(lib.records),810);self.assertTrue(self.oldpath.exists());self.assertEqual(len(sc.replacement_matches(lib,self.new)),2)
    def test_wrong_target(self):
        with self.assertRaises(ValueError):fixture_publish(self.book,self.root,self.new,replacement=self.original[0],approval_confirmed=True)
        self.intact()
    def test_stale_target(self):
        with self.assertRaises(ValueError):fixture_publish(self.book,self.root,self.new,replacement=replace(self.prev,size='different'),approval_confirmed=True)
        self.intact()
    def test_locked_workbook(self):
        self.book.with_name('~$'+self.book.name).touch()
        with self.assertRaises(PermissionError):fixture_publish(self.book,self.root,self.new,replacement=self.prev,approval_confirmed=True)
        self.intact()
    def test_failed_commit(self):
        real=os.replace
        def fail(src,dst):
            if Path(dst)==self.book:raise PermissionError('simulated')
            return real(src,dst)
        with patch.object(sc.os,'replace',side_effect=fail):
            with self.assertRaises(PermissionError):fixture_publish(self.book,self.root,self.new,replacement=self.prev,approval_confirmed=True)
        self.intact();self.assertFalse(list((self.root/'_Superseded_Proofs').rglob('*.pdf')))
    def test_locked_old_pdf(self):
        real=Path.unlink;notes=[]
        def fail(p,*a,**k):
            if p==self.oldpath:raise PermissionError('simulated viewer lock')
            return real(p,*a,**k)
        with patch.object(Path,'unlink',fail):fixture_publish(self.book,self.root,self.new,replacement=self.prev,on_warning=notes.append,approval_confirmed=True)
        self.assertTrue(notes);self.assertTrue(self.oldpath.exists());self.assertEqual(sc.scan(self.book,self.root)[0],[]);self.assertEqual(load_library(self.book).records[-1].id,self.new.id)
    def test_not_same_item(self):
        for c in [replace(self.new,item='123456789'),replace(self.new,customer='Other'),replace(self.new,classification='Non-UPC')]:self.assertEqual(sc.replacement_matches(self.lib,c),[])
