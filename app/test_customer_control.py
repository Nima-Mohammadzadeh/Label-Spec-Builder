"""Policy tests: no real customer approvals or network changes."""
import unittest,tempfile,shutil,os,csv,threading,http.client,re
from datetime import date,timedelta
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlencode
from proof_lookup import DEMO_BOOK,load_library,sha256,Library,resolve_pdf
from customer_policy import assessment,approval,approval_note,validate_approval,record_existing_approval
from customer_control import rows,read_state,add_items,item_record,save_followup,import_items,export_csv,store_path,filtered,web_page,remove_item,history_csv
from new_proof_scanner import scan,publish
from pypdf import PdfWriter

class CustomerControlTests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);self.base=Path(td.name);self.root=self.base/'Proofs';self.root.mkdir();self.book=self.base/'registry.xlsx';shutil.copy2(DEMO_BOOK,self.book);self.lib=load_library(self.book);self.original=sha256(self.book)
    def pdf(self,name='new.pdf'):
        path=self.root/'New Customer'/name;path.parent.mkdir(exist_ok=True);w=PdfWriter();w.add_blank_page(width=331,height=451);w.write(path);return path
    def candidate(self):
        p=self.pdf();return replace(scan(self.book,self.root)[0][0],item='001234567890',size='4 x 6',classification='UPC')
    def test_actual_date_required_reference_optional(self):
        today=date.today();t=today.isoformat();c=self.candidate()
        for a,r in [('', 'ref'),(t,'two\nlines'),((today+timedelta(days=1)).isoformat(),'ref'),((today-timedelta(days=10)).isoformat(),'ref')]:
            with self.assertRaises(ValueError):publish(self.book,self.root,replace(c,approval_date=a,approval_reference=r),approval_confirmed=True)
            self.assertEqual(sha256(self.book),self.original);self.assertTrue(Path(c.path).is_file())
    def test_publish_with_evidence_and_auto_coverage(self):
        c=self.candidate();key,i=item_record(c.customer,c.item,c.size);state=add_items(self.book,0,[(key,i)]);self.assertIn('proof needed',next(r for r in rows(self.lib,state) if r['key']==key)['policy']);self.assertEqual(sha256(self.book),self.original)
        publish(self.book,self.root,replace(c,approval_date=date.today().isoformat(),approval_reference='TEST email 123'),approval_confirmed=True)
        lib=load_library(self.book);self.assertEqual(lib.records[:-1],self.lib.records);p=lib.records[-1];self.assertEqual(approval(p),(date.today(),'TEST email 123'));self.assertEqual(assessment(p)[0],'Current — approval documented');self.assertEqual(next(r for r in rows(lib,state) if r['key']==key)['pid'],p.id);self.assertTrue(resolve_pdf(p,lib,self.root)[0].exists())
    def test_date_alone_documents_approval(self):
        c=self.candidate();publish(self.book,self.root,replace(c,approval_date=date.today().isoformat(),approval_reference=''),approval_confirmed=True)
        p=load_library(self.book).records[-1];self.assertEqual(approval(p),(date.today(),''));self.assertEqual(assessment(p)[0],'Current — approval documented')
    def test_legacy_not_falsely_approved(self):
        p=replace(self.lib.records[0],date='2026-11-24',notes='Legacy');self.assertEqual(assessment(p,date(2026,11,24))[0],'Approval date not recorded');self.assertEqual(assessment(replace(p,date='2024-11-24',notes=approval_note('2026-10-01','email')),date(2026,11,24))[0],'Renewal required')
    def test_renewal_boundaries(self):
        p=self.lib.records[0];d=date(2026,11,24)
        for age,label in [('2024-12-01','Due within 30 days'),('2025-01-15','Due within 60 days'),('2025-02-15','Due within 90 days'),('2025-03-01','Current — approval documented')]:
            x=replace(p,date=age,notes=approval_note(age,'email'));self.assertEqual(assessment(x,d)[0],label)
    def test_persistent_queue_and_concurrency(self):
        key,i=item_record('New Customer','000123','4x6');state=add_items(self.book,0,[(key,i)]);self.assertEqual(state['revision'],1)
        with self.assertRaises(ValueError):add_items(self.book,0,[(key,i)])
        state=save_followup(self.book,1,key,'Sent to customer','QA lead',date.today().isoformat(),'email sent');self.assertEqual(read_state(self.book),state);self.assertEqual(len(state['history']),2);self.assertEqual(sha256(self.book),self.original);self.assertIn(b'000123',export_csv(rows(self.lib,state)));self.assertTrue(list(self.base.glob('*_Backup_*.json')))
    def test_remove_active_item_preserves_proofs_and_history(self):
        key,i=item_record('New Customer','000123','4x6');add_items(self.book,0,[(key,i)]);save_followup(self.book,1,key,'Awaiting approval','QA','2026-11-24','email');state=remove_item(self.book,2,key);self.assertNotIn(key,state['items']);self.assertIn(key,state['followups']);self.assertIn(b'Removed active item',history_csv(state));self.assertEqual(sha256(self.book),self.original);self.assertEqual(len(rows(self.lib,state)),808)
        with self.assertRaises(ValueError):remove_item(self.book,3,'PROOF-'+self.lib.records[0].id)
    def test_size_mismatch(self):
        p=self.lib.records[0];key,i=item_record(p.customer,p.item,'999 x 999 mm');state=add_items(self.book,0,[(key,i)]);r=next(r for r in rows(self.lib,state) if r['key']==key);self.assertIn('mismatch',r['policy']);self.assertIn(r,filtered(rows(self.lib,state),'','missing'))
    def test_import_preserves_zero_and_ignores_history(self):
        p=self.base/'items.csv';p.write_text('Customer,UPC / Item Number,Label Size\nNew Customer,000123,4x6\nNew Customer,000123,4 x 6\n',encoding='utf-8');v=import_items(p);self.assertEqual(len(v),1);state=add_items(self.book,0,v);data=rows(self.lib,state);self.assertEqual(len(data),809);self.assertEqual(len({r['pid'] for r in data if r['source']=='Registry'}),808);self.assertEqual(len(filtered(data,'','missing')),1);self.assertEqual(v[0][1]['item'],'000123')
    def test_existing_documentation_does_not_rewrite_other_records(self):
        # Publish a fixture, then remove only its synthetic evidence from temp workbook
        c=self.candidate();publish(self.book,self.root,replace(c,approval_date=date.today().isoformat(),approval_reference='TEST fixture'),approval_confirmed=True)
        import openpyxl
        from new_proof_scanner import restore_numeric_payload
        prior=self.base/'prior.xlsx';shutil.copy2(self.book,prior);lib=load_library(self.book);p=lib.records[-1];w=openpyxl.load_workbook(self.book);w['Proof Registry'].cell(p.row,16).value='Legacy note';w.save(self.book);w.close();restore_numeric_payload(prior,self.book)
        old=load_library(self.book);p=old.records[-1];before=sha256(self.book);b=record_existing_approval(self.book,self.root,p.id,p.sha,date.today().isoformat(),'TEST documented email');self.assertEqual(sha256(b),before);new=load_library(self.book);self.assertEqual(new.records[:-1],old.records[:-1]);self.assertTrue(new.records[-1].notes.startswith('Legacy note\n'));self.assertEqual(approval(new.records[-1])[1],'TEST documented email');self.assertEqual(new.records[-1].date,p.date)
        with self.assertRaises(ValueError):record_existing_approval(self.book,self.root,p.id,p.sha,date.today().isoformat(),'different')
    def test_hosted_control_protected_and_usable(self):
        from web_host import Server,RegistryCache
        from hosted_management import Management,password_record
        m=Management(RegistryCache(self.book,self.root),password_record('test password 1234'));s=Server(('127.0.0.1',0),m.cache,[],m);threading.Thread(target=s.serve_forever,daemon=True).start();self.addCleanup(s.server_close);self.addCleanup(s.shutdown);base='http://127.0.0.1:'+str(s.server_port)
        def request(path,data=None,cookie=''):
            co=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=30);h={'Cookie':cookie} if cookie else {}
            if data is not None:h.update({'Origin':base,'Content-Type':'application/x-www-form-urlencoded'})
            try:co.request('POST' if data is not None else 'GET',path,urlencode(data) if data is not None else None,h);r=co.getresponse();return r.status,r.read().decode('utf-8','replace'),dict(r.getheaders())
            finally:co.close()
        self.assertIn('Management password',request('/manage/customer-control')[1]);self.assertEqual(request('/manage/control/item',{'csrf':'x'})[0],401);code,_,headers=request('/manage/login',{'password':'test password 1234'});self.assertEqual(code,303);cookie=headers['Set-Cookie'].split(';')[0];code,body,_=request('/manage/customer-control',cookie=cookie);self.assertEqual(code,200);self.assertIn('Customer control center',body);csrf=re.search(r'name="csrf" value="([^"]+)"',body).group(1);d=dict(csrf=csrf,revision='0',customer='New Customer',item='000123',size='4x6');self.assertEqual(request('/manage/control/item',dict(d,csrf='bad'),cookie)[0],403);self.assertEqual(request('/manage/control/item',d,cookie)[0],200);self.assertIn('000123',request('/manage/customer-control?scope=missing',cookie=cookie)[1]);self.assertIn('000123',request('/manage/customer-control.csv',cookie=cookie)[1]);self.assertEqual(sha256(self.book),self.original)

if __name__=='__main__':unittest.main(verbosity=2)
