"""Offline tests on the supplied workbook and temporary, synthetic proof files."""
import collections, dataclasses, hashlib, json, pathlib, tempfile, unittest, zipfile
from proof_lookup import *

class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib=load_library(DEMO_BOOK)

    def test_01_actual_master(self):
        p=self.lib.records
        self.assertEqual(len(p),808); self.assertEqual(len({r.id for r in p}),808)
        self.assertEqual(collections.Counter(r.classification for r in p),{'UPC':545,'Non-UPC':252,'Review':11})
        self.assertTrue(all(r.customer and r.item and r.size and r.path and r.status=='Reviewed' for r in p))
        self.assertFalse(self.lib.warnings)
        self.assertEqual(len(self.lib.inventory),1981)

    def test_02_preserved_original_data(self):
        expected={'Proof Registry':(5,'b7c485b6ad5c4cb836963377a525d76a19d19a41c44fc3744be2c2bf5d62b98d'),
                  'PDF Inventory':(5,'c0c1326d78b30282a8f071c1f79fdfd9432e7ba901b8d0bad83f88b576f2bffa'),
                  'Scan Issues':(4,'6ff6bb4de70a8f1811d2b0130bef2b2e321b910362eb41c2a70613bbf9ce25a5')}
        with zipfile.ZipFile(DEMO_BOOK) as z:
            self.assertIsNone(z.testzip())
            for name,(start,digest) in expected.items():
                rows=[r for r in read_sheet(z,name) if r[0]>=start]
                self.assertEqual(hashlib.sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),digest,name)

    def test_03_search_values_and_formulas(self):
        with zipfile.ZipFile(DEMO_BOOK) as z:
            master=[r for n,r in read_sheet(z,'Proof Registry') if n>=5 and r.get('A')]
            search=[r for n,r in read_sheet(z,'Proof Search') if n>=5 and r.get('E')]
            self.assertEqual(len(master),len(search)); self.assertEqual(len(search),808)
            for r,s in zip(master,search):
                for target,source in zip('ABCDEFGHIJK','BDETA CIOJUS'.replace(' ','')):
                    self.assertEqual(r.get(source,''),s.get(target,''))
            tables=[ET.fromstring(z.read(n)) for n in z.namelist() if re.fullmatch(r'xl/tables/[^/]+\.xml',n)]
            self.assertEqual(next(t.get('ref') for t in tables if t.get('name')=='ProofSearchTable'),'A4:K812')
            wb=ET.fromstring(z.read('xl/workbook.xml')); sh=next(t for t in wb.find(S+'sheets') if t.get('name')=='Proof Search')
            rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels')); target=next(r.get('Target') for r in rels if r.get('Id')==sh.get(R+'id'))
            xml=ET.fromstring(z.read(target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join('xl',target))))
            self.assertEqual(len(list(xml.iter(S+'f'))),808*11)

    def test_04_customer_search_and_filters(self):
        rows=[p for p in self.lib.records if matches(p,customer='mcc')]
        self.assertEqual(len(rows),sum('mcc' in p.customer.casefold() for p in self.lib.records))
        self.assertTrue(any(p.customer=='MCC' for p in rows))
        self.assertEqual(sum(matches(p,classification='UPC',status='Reviewed') for p in self.lib.records),545)

    def test_05_upc_and_leading_zero(self):
        p=next(p for p in self.lib.records if p.item=='087818100634')
        self.assertTrue(matches(p,'087818100634'));self.assertTrue(matches(p,'87818100634'))
        self.assertTrue(matches(p,'087818100634',customer=p.customer,classification='UPC'))
        self.assertEqual(p.item,'087818100634')
        self.assertFalse(matches(p,'087818100634',classification='Non-UPC'))

    def test_06_label_size(self):
        p=next(p for p in self.lib.records if p.size=='4.00 x 2.00')
        self.assertTrue(matches(p,size='4x2'));self.assertTrue(matches(p,size='4 × 2 in'))
        self.assertFalse(matches(p,size='4x2 mm'))
        self.assertFalse(matches(p,size='2x4'))

    def test_07_proof_id_and_multi_term(self):
        p=self.lib.records[0]; self.assertTrue(matches(p,p.id.lower()))
        self.assertTrue(matches(p,'AB&R Older Layout')); self.assertFalse(matches(p,'does-not-exist-abc-123'))

    def test_08_historical_paths(self):
        diffs=[p for p in self.lib.records if all(normal(a)!=normal(p.path) for a,_ in self.lib.inventory[p.id])]
        self.assertEqual(len(diffs),6)
        for p in diffs: self.assertTrue(any(s==p.sha for _,s in self.lib.inventory[p.id]))

    def mock_proof(self,root):
        payload=b'%PDF-1.4\nsynthetic QA fixture\n%%EOF\n'; p=self.lib.records[0]
        p=dataclasses.replace(p,path=rf'Z:\Proofs\Customer\{p.id}.pdf',sha=hashlib.sha256(payload).hexdigest())
        lib=Library([p],{},[],DEMO_BOOK)
        path=root/'Customer'/f'{p.id}.pdf';path.parent.mkdir();path.write_bytes(payload)
        return p,lib,path,payload

    def test_09_verified_pdf_open_target(self):
        with tempfile.TemporaryDirectory() as t:
            p,lib,path,content=self.mock_proof(Path(t));self.assertEqual(resolve_pdf(p,lib,t),(path.resolve(),False));self.assertEqual(path.read_bytes(),content)

    def test_10_changed_or_missing_pdf_blocked(self):
        with tempfile.TemporaryDirectory() as t:
            p,lib,path,_=self.mock_proof(Path(t));path.write_bytes(b'%PDF-1.4\nchanged')
            with self.assertRaises(FileNotFoundError):resolve_pdf(p,lib,t)
            path.unlink()
            with self.assertRaises(FileNotFoundError):resolve_pdf(p,lib,t)

    def test_11_safe_historical_fallback(self):
        with tempfile.TemporaryDirectory() as t:
            p,lib,path,payload=self.mock_proof(Path(t));old=Path(t)/'Old'/path.name;old.parent.mkdir();path.rename(old)
            lib.inventory={p.id:[(rf'\\server\share\Proofs\Old\{path.name}',p.sha)]}
            self.assertEqual(resolve_pdf(p,lib,t),(old.resolve(),True))
            old.write_bytes(payload+b'change')
            with self.assertRaises(FileNotFoundError):resolve_pdf(p,lib,t)

    def test_12_duplicate_id_and_unsafe_path(self):
        with tempfile.TemporaryDirectory() as t:
            p,lib,path,_=self.mock_proof(Path(t));lib.records.append(dataclasses.replace(p,row=99))
            with self.assertRaises(ValueError):resolve_pdf(p,lib,t)
            for bad in [r'Z:\Other\test.pdf',r'Z:\Proofs\..\test.pdf',r'Z:\Proofs\test.exe',r'relative.pdf']:
                with self.assertRaises(ValueError):map_path(bad,t)

    def test_13_read_only_reload(self):
        before=sha256(DEMO_BOOK); a=load_library(DEMO_BOOK); b=load_library(DEMO_BOOK)
        self.assertEqual(a.records,b.records);self.assertEqual(sha256(DEMO_BOOK),before)

    def test_14_missing_workbook(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(FileNotFoundError):load_library(Path(t)/'not-found.xlsx')

if __name__=='__main__': unittest.main(verbosity=2)
