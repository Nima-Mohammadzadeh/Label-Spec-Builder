import unittest, tempfile, shutil
from dataclasses import replace
from pathlib import Path
from new_proof_scanner import Candidate, scan, sha256, HERE, index_path
from monitor_state import MonitorState, fingerprint, identity
from pypdf import PdfWriter
class MonitorTests(unittest.TestCase):
    def test_01_alert_once(self):
        m=MonitorState();m.switch(('book','root'));a=Candidate('a.pdf',id='PF-1',sha='abc');self.assertEqual(m.new_alerts([a]),[a]);self.assertEqual(m.new_alerts([a]),[])
        b=replace(a,path='b.pdf',sha='xyz');self.assertEqual(m.new_alerts([a,b]),[b]);self.assertEqual(m.new_alerts([b,a]),[])
    def test_02_conflicts_not_publish_alerts(self):
        m=MonitorState();a=Candidate('a.pdf',status='Conflict');b=Candidate('b.docx',status='Word only');self.assertEqual(m.new_alerts([a,b]),[]);self.assertEqual(m.new_alerts([replace(a,status='New')]),[replace(a,status='New')])
    def test_03_scope_and_version(self):
        m=MonitorState();m.switch(('A','R'));a=Candidate('a.pdf',sha='abc');m.new_alerts([a]);m.switch(('A','R'));self.assertEqual(m.new_alerts([a]),[]);b=replace(a,sha='def');self.assertEqual(m.new_alerts([b]),[b]);m.switch(('B','R'));self.assertEqual(m.new_alerts([a]),[a])
    def test_04_report_signature_order_independent(self):
        a,b=Candidate('a.pdf'),Candidate('b.pdf');self.assertEqual(fingerprint([a,b]),fingerprint([b,a]));self.assertNotEqual(fingerprint([a,b]),fingerprint([replace(a,issue='changed'),b]))
    def test_05_passive_real_discovery_read_only(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t)/'Proofs';r.mkdir();b=Path(t)/'master.xlsx';shutil.copy2(HERE/'Proof_Registry_Optimized.xlsx',b);original=sha256(b);m=MonitorState();m.switch((str(b),str(r)))
            self.assertEqual(m.new_alerts(scan(b,r)[0]),[])
            p=r/'New Customer'/'new.pdf';p.parent.mkdir();w=PdfWriter();w.add_blank_page(width=612,height=792);w.write(p)
            result=scan(b,r)[0];self.assertEqual(len(result),1);self.assertEqual(m.new_alerts(result),result);self.assertEqual(m.new_alerts(scan(b,r)[0]),[]);self.assertEqual(sha256(b),original)
    def test_06_lexical_paths(self):
        root=Path('/tmp/Proofs');self.assertEqual(index_path(r'Z:\Proofs\A\x.pdf',root),root/'A'/'x.pdf');self.assertEqual(index_path(r'\\server\share\Proofs\A\x.pdf',root),root/'A'/'x.pdf')
        with self.assertRaises(ValueError):index_path(r'Z:\Proofs\..\hidden.pdf',root)
    def test_07_no_print_dependency(self):
        text=(HERE/'proof_lookup.py').read_text();self.assertNotIn('print_dialog',text);self.assertNotIn('Open & Print',text);self.assertNotIn('auto_print',text);self.assertIn('os.startfile',text)
if __name__=='__main__':unittest.main(verbosity=2)
