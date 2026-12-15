import json, shutil, tempfile, unittest
from pathlib import Path
from dataclasses import replace
from bundled_runtime import bootstrap
bootstrap()
from proof_lookup import DEMO_BOOK,load_library,sha256
from registry_source import inspect,source,save_source
from web_host import page

class RegistrySourceTests(unittest.TestCase):
    def test_completed_snapshot(self):
        info=inspect(Path('unused'),DEMO_BOOK)
        self.assertEqual((info['total'],info['reviewed'],info['missing'],info['not_reviewed']),(808,808,0,0))
        lib=load_library(DEMO_BOOK)
        self.assertIn('808 reviewed proofs',page(lib,1,{}))
    def test_one_visible_reports_real_count(self):
        lib=load_library(DEMO_BOOK)
        lib.records=[replace(p,status='Needs Review') for p in lib.records[:-1]]+[lib.records[-1]]
        html=page(lib,1,{})
        self.assertIn('1 reviewed proofs',html);self.assertIn('808 total',html)
        self.assertNotIn(lib.records[0].id,html)
    def test_config_preserves_network_settings(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);book=root/'master.xlsx';shutil.copy2(DEMO_BOOK,book);orig=sha256(book)
            cfg=root/'config.json';cfg.write_text(json.dumps({'bind':'127.0.0.1','port':9876,'allowed_clients':[]}))
            info=save_source(root,book,cfg)
            self.assertEqual(info['reviewed'],808);self.assertEqual(source(cfg),(root,book));self.assertEqual(sha256(book),orig)
            self.assertEqual(json.loads(cfg.read_text())['port'],9876)
            with self.assertRaises(ValueError):save_source(root,DEMO_BOOK,cfg)
    def test_actual_old_registry(self):
        import openpyxl
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);book=root/'master.xlsx';shutil.copy2(DEMO_BOOK,book)
            wb=openpyxl.load_workbook(book);ws=wb['Proof Registry'];ws.cell(5,15).value='Needs Review';wb.save(book);wb.close()
            info=inspect(root,book);self.assertEqual(info['reviewed'],807);self.assertEqual(info['not_reviewed'],1)
            self.assertEqual(info['missing'],0)
if __name__=='__main__':unittest.main()
