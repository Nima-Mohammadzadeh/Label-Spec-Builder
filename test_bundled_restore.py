import tempfile, unittest, shutil
from pathlib import Path
from bundled_runtime import bootstrap
bootstrap()
from proof_lookup import DEMO_BOOK,sha256,load_library
from restore_bundled import preview,restore
from web_host import RegistryCache,page

class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.book=self.root/'Proof_Registry.xlsx'
    def old(self):
        import openpyxl
        shutil.copy2(DEMO_BOOK,self.book);wb=openpyxl.load_workbook(self.book);ws=wb['Proof Registry'];ws.cell(5,15).value='Needs Review';wb.save(self.book);wb.close()
    def test_replace_backup_exact(self):
        self.old();old=sha256(self.book);plan=preview(self.book);self.assertIn('807 Reviewed',plan[4]);self.assertIsNone(restore(plan,'NO'));self.assertEqual(sha256(self.book),old)
        target,backup=restore(plan,'REPLACE');self.assertEqual(sha256(backup),old);self.assertEqual(sha256(target),sha256(DEMO_BOOK));lib,_=RegistryCache(self.book,self.root).snapshot();self.assertIn('808 reviewed proofs',page(lib,1,{}))
    def test_missing_and_repeat(self):
        self.assertIsNone(restore(preview(self.book),'REPLACE')[1]);self.assertEqual(sha256(self.book),sha256(DEMO_BOOK));self.assertIsNone(restore(preview(self.book),'REPLACE')[1])
    def test_changed_after_preview(self):
        self.old();plan=preview(self.book);self.book.write_bytes(b'new contents');before=sha256(self.book)
        with self.assertRaises(ValueError):restore(plan,'REPLACE')
        self.assertEqual(sha256(self.book),before)
    def test_publish_lock_and_excel_lock(self):
        self.old();plan=preview(self.book);before=sha256(self.book)
        for lock in (self.book.with_name(self.book.name+'.publish.lock'),self.book.with_name('~$'+self.book.name)):
            lock.touch()
            with self.assertRaises(PermissionError):restore(plan,'REPLACE')
            self.assertTrue(lock.exists());lock.unlink();self.assertEqual(sha256(self.book),before)
    def test_corrupt_existing_is_backed_up(self):
        self.book.write_bytes(b'bad file');before=sha256(self.book);plan=preview(self.book);self.assertIn('could not be indexed',plan[4]);target,backup=restore(plan,'REPLACE');self.assertEqual(sha256(backup),before);self.assertEqual(len(load_library(target).records),808)
    def test_network_only_record_disclosed(self):
        import openpyxl
        shutil.copy2(DEMO_BOOK,self.book);wb=openpyxl.load_workbook(self.book);ws=wb['Proof Registry'];row=[c.value for c in ws[5]];row[0]='PF-0000000000000000';ws.append(row);wb.save(self.book);wb.close()
        plan=preview(self.book);self.assertIn('PF-0000000000000000',plan[4]);before=sha256(self.book);target,backup=restore(plan,'REPLACE');self.assertEqual(sha256(backup),before);self.assertEqual(len(load_library(target).records),808)
if __name__=='__main__':unittest.main()
