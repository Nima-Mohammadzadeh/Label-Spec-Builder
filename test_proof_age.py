import csv, io, re, unittest, tempfile, shutil, threading, http.client
from datetime import date
from dataclasses import replace
from proof_age import age_status, counts, csv_report, anniversary
from proof_lookup import DEMO_BOOK, load_library, Library, sha256
from web_host import page, RegistryCache, Server
from hosted_management import Management, password_record, queue_page
from pathlib import Path
from unittest.mock import patch

class ProofAgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.lib=load_library(DEMO_BOOK);cls.today=date(2026,11,24)
    def test_calendar_boundary(self):
        self.assertEqual(age_status('2024-11-24',self.today),'due')
        self.assertEqual(age_status('2024-11-25',self.today),'current')
        self.assertEqual(age_status('2024-02-29',date(2026,2,28)),'due')
        self.assertEqual(age_status('2025-02-28',date(2027,2,27)),'current')
    def test_unreliable_dates(self):
        for v in ('','not a date','2024-02-30','2027-01-01','45000'):
            self.assertEqual(age_status(v,self.today),'unknown')
        self.assertEqual(age_status('11/24/2024',self.today),'due')
        self.assertEqual(age_status('2024-11-24 13:00:00',self.today),'due')
    def test_bundled_counts_and_export(self):
        before=sha256(DEMO_BOOK);self.assertEqual(counts(self.lib.records,self.today),dict(due=461,current=347,unknown=0))
        rows=list(csv.DictReader(io.StringIO(csv_report(self.lib.records,self.today).decode('utf-8-sig'))));self.assertEqual(len(rows),461)
        self.assertEqual({r['Proof ID'] for r in rows},{p.id for p in self.lib.records if age_status(p.date,self.today)=='due'})
        self.assertEqual(sha256(DEMO_BOOK),before)
    def test_unapproved_and_csv_injection(self):
        p=self.lib.records[0];records=[replace(p,date='2023-01-01',item='00123',customer='=unsafe'),replace(p,date='2023-01-01',status='Pending'),replace(p,date='unknown')]
        rows=list(csv.DictReader(io.StringIO(csv_report(records,self.today).decode('utf-8-sig'))));self.assertEqual(len(rows),2);self.assertTrue(any(r['Customer']=="'=unsafe" and r['UPC / Item Number']=='00123' for r in rows));self.assertTrue(any(r['Artwork Age Status']=='Date needs verification' for r in rows))
    def test_browser_filters_and_warnings(self):
        p=self.lib.records[0];items=[replace(p,id='PF-1111111111111111',item='OLD-ITEM',date='2023-01-01'),replace(p,id='PF-2222222222222222',item='RECENT-ITEM',date=date.today().isoformat()),replace(p,id='PF-3333333333333333',item='UNKNOWN-ITEM',date=''),replace(p,id='PF-4444444444444444',item='PENDING-ITEM',status='Pending')]
        lib=Library(items,{},[],DEMO_BOOK)
        all_=page(lib,1,{});self.assertEqual(all_.count('>Open PDF</a>'),3);self.assertNotIn('PENDING-ITEM',all_)
        due=page(lib,1,{'age':['due']});self.assertIn('OLD-ITEM',due);self.assertNotIn('RECENT-ITEM',due);self.assertEqual(due.count('>Open PDF</a>'),1);self.assertIn('age=due',due)
        self.assertIn('UNKNOWN-ITEM',page(lib,1,{'age':['unknown']}));self.assertIn('RECENT-ITEM',page(lib,1,{'age':['current']}));self.assertIn('No matching proofs',page(lib,1,{'age':['due'],'q':['RECENT-ITEM']}))
    def test_report_auth_and_no_write(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);book=root/'registry.xlsx';shutil.copy2(DEMO_BOOK,book);before=sha256(book);cache=RegistryCache(book,root);m=Management(cache,password_record('test password 1234'));token=m.login('test password 1234');session=m.sessions[token]
            self.assertIn('Artwork reconfirmation',queue_page(m,session));s=Server(('127.0.0.1',0),cache,[],m);threading.Thread(target=s.serve_forever,daemon=True).start()
            def get(cookie):
                c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=20)
                try:c.request('GET','/manage/age-report.csv',headers={'Cookie':'pl_session='+token} if cookie else {});r=c.getresponse();return r.status,r.getheader('Content-Type'),r.read()
                finally:c.close()
            try:
                self.assertNotIn('text/csv',get(False)[1]);status,ctype,body=get(True);self.assertEqual(status,200);self.assertIn('text/csv',ctype);self.assertIn(b'Artwork Age Status',body);self.assertEqual(sha256(book),before)
            finally:s.shutdown();s.server_close()
    def test_day_change_invalidates_browser_revision(self):
        cache=RegistryCache(DEMO_BOOK,DEMO_BOOK.parent);_,r=cache.snapshot();cache.age_day=date(2000,1,1);_,new=cache.snapshot();self.assertEqual(new,r+1)
if __name__=='__main__':unittest.main()
