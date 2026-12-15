from test_fixture_approval import fixture_publish
import unittest, tempfile, hashlib, shutil, zipfile, dataclasses
from pathlib import Path
from unittest.mock import patch
from new_proof_scanner import *
from pypdf import PdfWriter
from proof_lookup import resolve_pdf, matches

class IncrementalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'Proofs'; self.root.mkdir();self.book=Path(self.tmp.name)/'Proof_Registry.xlsx'; shutil.copy2(HERE/'Proof_Registry_Optimized.xlsx',self.book)
    def pdf(self,rel,w=612):
        p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);wr=PdfWriter();wr.add_blank_page(width=w,height=792);wr.write(p);return p
    def check(self,verify=False): return scan(self.book,self.root,verify_known=verify)[0]
    def test_02_skip_master_and_historical(self):
        lib=load_library(self.book);p=lib.records[0]; known=map_path(p.path,self.root);self.pdf(known.relative_to(self.root))
        pid=next(x for x in lib.inventory if x not in {p.id for p in lib.records}); historical=map_path(lib.inventory[pid][0][0],self.root);self.pdf(historical.relative_to(self.root),613)
        self.assertEqual(self.check(),[]);self.assertEqual(len([c for c in self.check(True) if c.status=='Conflict']),2)
    def test_03_new_and_publish(self):
        p=self.pdf('New Customer/New label.pdf');old=load_library(self.book);before=sha256(self.book); c=self.check()[0];self.assertEqual(c.status,'New');self.assertEqual(c.id,'PF-'+sha256(p)[:16].upper())
        c=replace(c,item='001234567890',size='4 x 6 in',classification='UPC');backup=fixture_publish(self.book,self.root,c,approval_confirmed=True);self.assertEqual(sha256(backup),before)
        after=load_library(self.book);self.assertEqual(after.records[:-1],old.records);self.assertEqual(after.inventory,old.inventory);self.assertEqual(len(after.records),809);self.assertTrue(matches(after.records[-1],'001234567890'));self.assertEqual(resolve_pdf(after.records[-1],after,self.root),(p.with_name(f'{c.customer} - {c.id} - {c.date}.pdf').resolve(),False));self.assertFalse(p.exists());self.assertEqual(self.check(),[])
        import openpyxl
        wb=openpyxl.load_workbook(self.book); self.assertEqual(wb['Proof Search'].tables['ProofSearchTable'].ref,'A4:K813'); self.assertEqual(wb['Proof Registry']['D813'].value,'001234567890');self.assertIn('$D$813',wb['Proof Search']['B813'].value);wb.close()
        with self.assertRaises(ValueError):fixture_publish(self.book,self.root,c,approval_confirmed=True)
    def test_04_duplicates_and_conflicts(self):
        a=self.pdf('A/new.pdf');b=self.root/'B'/'copy.pdf';b.parent.mkdir();shutil.copy2(a,b);self.assertTrue(all(c.status=='Conflict' for c in self.check()))
        b.unlink(); pid=load_library(self.book).records[0].id;self.pdf(f'B/{pid}.pdf',613);self.assertTrue(any(c.status=='Conflict' for c in self.check()))
    def test_05_revision_and_word_and_invalid(self):
        self.pdf('A/new.pdf'); (self.root/'A'/'left.docx').write_bytes(b'Word');(self.root/'A'/'invalid.pdf').write_bytes(b'bad');(self.root/'_private').mkdir();self.pdf('_private/hidden.pdf',700)
        self.assertCountEqual([c.status for c in self.check()],['New','Word only','Error']); c=next(c for c in self.check() if c.status=='New'); self.pdf('A/new.pdf',620); before=sha256(self.book)
        with self.assertRaises(ValueError): fixture_publish(self.book,self.root,replace(c,item='X1',size='4x6',classification='Non-UPC'),approval_confirmed=True)
        self.assertEqual(sha256(self.book),before)
    def test_06_hints(self):
        c=Candidate('x');hints(c,'UPC: 001234567890\nItem Description: RFID Label 4 x 6 in');self.assertEqual((c.item,c.size,c.classification),('001234567890','4 x 6 in','UPC'))
        c=Candidate('x');hints(c,'UPC: 001234567890\nUPC: 009876543210\n');self.assertEqual(c.item,'')
    def test_07_no_unreviewed_write(self):
        self.pdf('A/new.pdf');c=self.check()[0];before=sha256(self.book)
        with self.assertRaises(ValueError): fixture_publish(self.book,self.root,c,approval_confirmed=True)
        self.assertEqual(sha256(self.book),before)
        c=replace(c,item='X1',size='2x3',classification='Non-UPC');self.book.with_name('~$'+self.book.name).touch()
        with self.assertRaises(PermissionError):fixture_publish(self.book,self.root,c,approval_confirmed=True)
        self.assertEqual(sha256(self.book),before)
    def test_08_cancel(self):
        self.pdf('A/new.pdf');before=sha256(self.book)
        with self.assertRaises(InterruptedError):scan(self.book,self.root,stop=lambda:True)
        self.assertEqual(sha256(self.book),before)
if __name__=='__main__':unittest.main(verbosity=2)
