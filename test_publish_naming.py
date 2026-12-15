from test_fixture_approval import fixture_publish
import time
"""Verify publication with a normalized name using actual bundled workbook copies."""
import os, shutil, tempfile, unittest
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
from pypdf import PdfWriter
import new_proof_scanner as scanner
from proof_lookup import load_library, resolve_pdf, sha256, DEMO_BOOK

class PublishNamingTests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup)
        self.root=Path(td.name)/'Proofs';self.folder=self.root/'New Customer';self.folder.mkdir(parents=True)
        self.book=Path(td.name)/'Proof_Registry.xlsx';shutil.copy2(DEMO_BOOK,self.book)
        self.original=sha256(self.book);self.before=load_library(self.book)
        self.pdf=self.folder/'unfiled.pdf';w=PdfWriter();w.add_blank_page(width=620,height=792);w.write(self.pdf)
        os.utime(self.pdf,(time.time()-86400,time.time()-86400));self.stamp=self.pdf.stat().st_mtime_ns
        self.c=replace(scanner.scan(self.book,self.root)[0][0],customer='QA: A/B',item='000123456789',size='4 x 6',classification='UPC')
        self.target=self.folder/f'QA_ A_B - {self.c.id} - {self.c.date}.pdf'
    def intact(self):
        self.assertEqual(sha256(self.book),self.original);self.assertEqual(sha256(self.pdf),self.c.sha);self.assertFalse(self.target.exists())
    def test_name_date_registry_and_rescan(self):
        backup=fixture_publish(self.book,self.root,self.c,approval_confirmed=True)
        lib=load_library(self.book);r=lib.records[-1]
        self.assertEqual(lib.records[:-1],self.before.records);self.assertEqual(len(lib.records),809)
        self.assertEqual(r.id,self.c.id);self.assertEqual(r.customer,'QA: A/B');self.assertEqual(r.item,'000123456789')
        self.assertEqual(resolve_pdf(r,lib,self.root),(self.target.resolve(),False));self.assertFalse(self.pdf.exists())
        self.assertEqual(self.target.stat().st_mtime_ns,self.stamp);self.assertEqual(sha256(self.target),self.c.sha);self.assertEqual(sha256(backup),self.original)
        self.assertEqual(scanner.scan(self.book,self.root)[0],[])
    def test_collision_does_not_overwrite(self):
        self.target.write_bytes(b'Existing file');before=self.target.read_bytes()
        with self.assertRaises(FileExistsError):fixture_publish(self.book,self.root,self.c,approval_confirmed=True)
        self.assertEqual(self.target.read_bytes(),before);self.assertEqual(sha256(self.pdf),self.c.sha);self.assertEqual(sha256(self.book),self.original)
    def test_locked_workbook_no_rename(self):
        self.book.with_name('~$'+self.book.name).touch()
        with self.assertRaises(PermissionError):fixture_publish(self.book,self.root,self.c,approval_confirmed=True)
        self.intact()
    def test_failed_commit_rolls_back_name(self):
        real=os.replace
        def fail(src,dst):
            if Path(dst)==self.book:raise PermissionError('Simulated workbook write rejection')
            return real(src,dst)
        with patch.object(scanner.os,'replace',side_effect=fail):
            with self.assertRaises(PermissionError):fixture_publish(self.book,self.root,self.c,approval_confirmed=True)
        self.intact()
    def test_already_canonical_file_not_removed(self):
        self.pdf.rename(self.target);c=replace(self.c,path=str(self.target))
        fixture_publish(self.book,self.root,c,approval_confirmed=True);self.assertEqual(sha256(self.target),c.sha)
        self.assertEqual(resolve_pdf(load_library(self.book).records[-1],load_library(self.book),self.root)[0],self.target.resolve())
    def test_old_file_locked_after_commit(self):
        real=Path.unlink;notes=[]
        def fail(p,*a,**k):
            if p==self.pdf:raise PermissionError('Simulated PDF viewer lock')
            return real(p,*a,**k)
        with patch.object(Path,'unlink',fail):fixture_publish(self.book,self.root,self.c,on_warning=notes.append,approval_confirmed=True)
        self.assertEqual(sha256(self.pdf),self.c.sha);self.assertEqual(sha256(self.target),self.c.sha);self.assertTrue(notes)
        lib=load_library(self.book);self.assertEqual(resolve_pdf(lib.records[-1],lib,self.root)[0],self.target.resolve())
        self.assertEqual([c.status for c in scanner.scan(self.book,self.root)[0]],['Known copy'])
    def test_changed_pdf_not_renamed(self):
        self.pdf.write_bytes(b'%PDF- changed');before=self.pdf.read_bytes()
        with self.assertRaises(ValueError):fixture_publish(self.book,self.root,self.c,approval_confirmed=True)
        self.assertEqual(self.pdf.read_bytes(),before);self.assertFalse(self.target.exists());self.assertEqual(sha256(self.book),self.original)
if __name__=='__main__':unittest.main(verbosity=2)
