from test_fixture_approval import fixture_publish
import unittest, tempfile, shutil, os, sys, subprocess
from pathlib import Path
from dataclasses import replace
from bundled_runtime import bootstrap, VENDOR
from new_proof_scanner import scan,publish,sha256,HERE
from proof_lookup import load_library,registry_stamp

class V26Tests(unittest.TestCase):
    def test_01_private_dependencies(self):
        self.assertEqual(set(bootstrap()), {'openpyxl','et_xmlfile','typing_extensions','pypdf'})
        env=dict(os.environ,PYTHONPATH=str(VENDOR))
        r=subprocess.run([sys.executable,'-S',str(HERE/'bundled_runtime.py')],env=env,capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr);self.assertIn('PASS',r.stdout)
    def test_02_stale_search_and_lock_retry(self):
        import openpyxl
        from pypdf import PdfWriter
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);root=folder/'Proofs';customer=root/'New';customer.mkdir(parents=True);book=folder/'master.xlsx';shutil.copy2(HERE/'Proof_Registry_Optimized.xlsx',book)
            w=openpyxl.load_workbook(book);s=w['Proof Search'];s['A813']='Obsolete';s['B813']='old item';s.tables['ProofSearchTable'].ref='A4:K813';w.save(book);w.close()
            before=load_library(book);digest=sha256(book);stamp=registry_stamp(book)
            p=customer/'New.pdf';writer=PdfWriter();writer.add_blank_page(width=601,height=700);writer.write(p)
            c=replace(scan(book,root)[0][0],item='001234567890',size='4 x 6',classification='UPC');lock=book.with_name('~$'+book.name);lock.touch()
            with self.assertRaises(PermissionError):fixture_publish(book,root,c,approval_confirmed=True)
            self.assertEqual(sha256(book),digest);lock.unlink();backup=fixture_publish(book,root,c,approval_confirmed=True)
            self.assertEqual(sha256(backup),digest);self.assertNotEqual(registry_stamp(book),stamp)
            after=load_library(book);self.assertEqual(after.records[:-1],before.records);self.assertEqual(after.records[-1].item,'001234567890')
            w=openpyxl.load_workbook(book);self.assertEqual(w['Proof Search'].tables['ProofSearchTable'].ref,'A4:K813');self.assertIn('$D$813',w['Proof Search']['B813'].value);w.close()
            self.assertEqual(scan(book,root)[0],[])
if __name__=='__main__':unittest.main()
