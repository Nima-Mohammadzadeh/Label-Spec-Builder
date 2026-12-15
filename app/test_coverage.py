"""Current customer coverage and approval policy regressions."""
from test_fixture_approval import fixture_publish
import csv,tempfile,shutil,unittest,os,time,zipfile
from dataclasses import replace
from pathlib import Path
from proof_lookup import load_library,DEMO_BOOK,sha256,map_path,read_sheet,get_mapping
from new_proof_scanner import scan,publish,restore_numeric_payload,Candidate
from proof_age import age_status
from coverage_audit import expected_rows,inventory_rows
from pypdf import PdfWriter

class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.base=Path(self.tmp.name); self.root=self.base/'Proofs'; self.root.mkdir(); self.book=self.base/'Registry.xlsx'; shutil.copy2(DEMO_BOOK,self.book)
    def pdf(self):
        p=self.root/'New Customer'/'proof.pdf';p.parent.mkdir();w=PdfWriter();w.add_blank_page(width=321,height=456);w.write(p);return p
    def test_current_inventory_only(self):
        lib=load_library(self.book);rows=inventory_rows(lib,self.root);ids={p.id for p in lib.records};self.assertTrue(all(r[4] in ids for r in rows));self.assertEqual(len(rows),sum(age_status(p.date)!='current' for p in lib.records))
    def test_removed_proof_never_recovers(self):
        lib=load_library(self.book);pid=next(k for k in lib.inventory if k not in {p.id for p in lib.records});path=map_path(lib.inventory[pid][0][0],self.root);path.parent.mkdir(parents=True,exist_ok=True);w=PdfWriter();w.add_blank_page(width=321,height=456);w.write(path)
        before=sha256(self.book);self.assertEqual(scan(self.book,self.root,include_historical=True)[0],[])
        with self.assertRaisesRegex(ValueError,'historical'):fixture_publish(self.book,self.root,Candidate(str(path),pid,'Customer','X','4 x 6','Non-UPC',sha=sha256(path),historical=True),approval_confirmed=True)
        self.assertEqual(sha256(self.book),before)
    def test_new_customer_requires_approval(self):
        path=self.pdf();lib=load_library(self.book);before=sha256(self.book);c=replace(scan(self.book,self.root)[0][0],item='001234567890',size='4 x 6',classification='UPC')
        with self.assertRaisesRegex(ValueError,'customer approval'):publish(self.book,self.root,c)
        self.assertEqual(before,sha256(self.book));self.assertTrue(path.exists())
        fixture_publish(self.book,self.root,c,approval_confirmed=True);after=load_library(self.book);self.assertEqual(after.records[:-1],lib.records);self.assertEqual(after.records[-1].item,'001234567890');self.assertIn('customer approval',after.records[-1].notes.lower());self.assertFalse(scan(self.book,self.root)[0])
    def test_old_new_pdf_blocked(self):
        path=self.pdf();os.utime(path,(time.time()-86400*800,)*2);before=sha256(self.book);c=scan(self.book,self.root)[0][0];self.assertEqual(c.status,'Renewal required')
        with self.assertRaisesRegex(ValueError,'renewal required'):fixture_publish(self.book,self.root,replace(c,status='New',item='ITEM',size='4 x 6',classification='Non-UPC'),approval_confirmed=True)
        self.assertEqual(before,sha256(self.book));self.assertTrue(path.exists())
    def test_expected_items(self):
        lib=load_library(self.book);p=next(p for p in lib.records if age_status(p.date)=='due');recent=next(p for p in lib.records if age_status(p.date)=='current');f=self.base/'expected.csv'
        with f.open('w',newline='') as o:
            w=csv.writer(o);w.writerow(['Customer','UPC / Item Number','Label Size']);w.writerow([p.customer,p.item,p.size]);w.writerow([recent.customer,recent.item,recent.size]);w.writerow(['Missing customer','001000000000','4 x 6']);w.writerow([p.customer,'NEVER-REGISTERED','2x3']);w.writerow([p.customer,p.item,'10000 x 10000 mm'])
        rows=expected_rows(lib,f);self.assertIn(rows[0][0],('Artwork renewal required','Multiple reviewed matches'));self.assertIn(rows[1][0],('Within review window','Multiple reviewed matches'));self.assertEqual([r[0] for r in rows[2:]],['New customer — proof needed','New item — proof needed','Label size needs review']);self.assertEqual(rows[2][2],'001000000000')
    def test_missing_link(self):
        lib=load_library(self.book);rows=inventory_rows(lib,self.root,True);self.assertEqual(sum(r[0]=='Active link needs verification' for r in rows),808)
    def test_hosted_approval_and_recovery_disabled(self):
        from hosted_management import Management,password_record
        from web_host import Server,RegistryCache
        import threading,http.client,re
        from urllib.parse import urlencode
        self.pdf();m=Management(RegistryCache(self.book,self.root),password_record('test password 1234'));m.refresh();server=Server(('127.0.0.1',0),m.cache,[],m);threading.Thread(target=server.serve_forever,daemon=True).start();self.addCleanup(server.server_close);self.addCleanup(server.shutdown);base='http://127.0.0.1:'+str(server.server_port)
        def req(url,data=None,cookie=None):
            con=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=40);hdr={}
            if data is not None:hdr.update({'Origin':base,'Content-Type':'application/x-www-form-urlencoded'})
            if cookie:hdr['Cookie']=cookie
            try:
                con.request('POST' if data is not None else 'GET',url,urlencode(data) if data is not None else None,hdr);r=con.getresponse();return r.status,r.read().decode('utf-8','replace'),dict(r.getheaders())
            finally:con.close()
        self.assertEqual(req('/manage/recovery',{'enabled':'1'})[0],401)
        code,_,hdr=req('/manage/login',{'password':'test password 1234'});self.assertEqual(code,303);cookie=hdr['Set-Cookie'].split(';')[0];body=req('/manage',cookie=cookie)[1];csrf=re.search(r'name="csrf" value="([^"]+)"',body).group(1)
        self.assertNotIn('Check historical inventory',body);self.assertEqual(req('/manage/recovery',{'enabled':'1','csrf':csrf},cookie)[0],410)
        token=next(iter(m.candidates));form=dict(csrf=csrf,token=token,customer='New Customer',item='NEW-ITEM',size='4 x 6',classification='Non-UPC',description='')
        def preview():
            code,body,_=req('/manage/preview',form,cookie);self.assertEqual(code,200,body);self.assertIn('artwork_confirmed',body);return re.search(r'name="plan" value="([^"]+)"',body).group(1)
        nonce=preview();self.assertEqual(req('/manage/publish',dict(csrf=csrf,plan=nonce,choice='keep'),cookie)[0],400)
        nonce=preview();code,body,_=req('/manage/publish',dict(csrf=csrf,plan=nonce,choice='keep',artwork_confirmed='yes',approval_date=__import__('datetime').date.today().isoformat(),approval_reference='TEST FIXTURE'),cookie);self.assertEqual(code,200,body);self.assertIn('809 reviewed proofs',req('/search')[1]);self.assertEqual(len(load_library(self.book).records),809)
if __name__=='__main__':unittest.main(verbosity=2)
