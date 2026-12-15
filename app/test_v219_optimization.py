"""Focused V2.19 regressions. Only disposable registry copies and synthetic PDFs."""
import unittest, tempfile, shutil, re, threading, http.client, ssl, socket, subprocess, time, os
from pathlib import Path
from datetime import date
from dataclasses import replace
from unittest.mock import patch
from urllib.parse import urlencode
from bundled_runtime import bootstrap
bootstrap()
import new_proof_scanner as sc
from proof_lookup import DEMO_BOOK,load_library,sha256,registry_stamp,dimensions_match,Library
from pypdf import PdfWriter
from web_host import Server,RegistryCache
from hosted_management import Management,password_record
from customer_control import rows,filtered,item_record

class Optimization219Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.root=self.base/'Proofs';self.root.mkdir();self.book=self.base/'master.xlsx';shutil.copy2(DEMO_BOOK,self.book)
    def pdf(self,name,width=300):
        p=self.root/'New customer'/name;p.parent.mkdir(exist_ok=True);w=PdfWriter();w.add_blank_page(width=width,height=400);w.write(p);return p
    def test_cache_survives_registry_change_but_not_pdf_change(self):
        p=self.pdf('new.pdf');memo={}
        with patch.object(sc,'validate_pdf',wraps=sc.validate_pdf) as extract,patch.object(sc,'sha256',wraps=sc.sha256) as h:
            first=sc.scan(self.book,self.root,optimization=memo)[0];oldstamp=registry_stamp(self.book)
            os.utime(self.book,ns=(oldstamp[0]+10_000_000,oldstamp[0]+10_000_000))
            self.assertNotEqual(oldstamp,registry_stamp(self.book));self.assertEqual(sc.scan(self.book,self.root,optimization=memo)[0],first)
            self.assertEqual(extract.call_count,1);self.assertEqual(h.call_count,1)
            self.pdf('new.pdf',400);changed=sc.scan(self.book,self.root,optimization=memo)[0]
            self.assertNotEqual(changed[0].sha,first[0].sha);self.assertEqual(extract.call_count,2)
    def test_cached_conflicting_file_is_reclassified(self):
        p=self.pdf('a.pdf');q=self.root/'New customer'/'b.pdf';shutil.copy2(p,q);memo={}
        self.assertTrue(all(x.status=='Conflict' for x in sc.scan(self.book,self.root,optimization=memo)[0]))
        q.unlink()
        with patch.object(sc,'sha256',wraps=sc.sha256) as h:
            result=sc.scan(self.book,self.root,optimization=memo)[0];self.assertEqual(result[0].status,'New');self.assertEqual(h.call_count,0)
    def test_control_filter_deterministic_and_preserves_registry(self):
        before=sha256(self.book);lib=load_library(self.book);key,item=item_record('New customer','0000123','4x6')
        state={'items':{key:item},'followups':{key:{'next_date':'2026-11-24','status':'Awaiting approval'}}}
        data=rows(lib,state,date(2026,11,24));self.assertEqual([r['key'] for r in filtered(data,'0000123','followup',date(2026,11,24))],[key]);self.assertEqual(filtered(data,'0000123','followup',date(2026,11,23)),[]);self.assertEqual(sha256(self.book),before)
    def test_explicit_units_and_duplicate_coverage(self):
        from coverage_audit import expected_rows
        lib=load_library(self.book);p=replace(lib.records[0],size='4.00 x 2.00',units='in');self.assertTrue(dimensions_match('4 x 2 in',p));self.assertTrue(dimensions_match('4" x 2"',p));self.assertFalse(dimensions_match('4 x 2 mm',p));self.assertFalse(dimensions_match('4 x 2 in',replace(p,units='')))
        lib=Library([p],{},[],self.book);key,item=item_record(p.customer,p.item,'4 x 2 in');state={'items':{key:item},'followups':{}};r=next(r for r in rows(lib,state) if r['key']==key);self.assertEqual(r['pid'],p.id)
        key,item=item_record(p.customer,p.item,'4 x 2 mm');r=next(r for r in rows(lib,{'items':{key:item},'followups':{}}) if r['key']==key);self.assertIn('mismatch',r['policy'])
        import csv
        inp=self.base/'items.csv'
        with inp.open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['Customer','UPC / Item Number','Label Size']);w.writerow([p.customer,p.item,'4 x 2 in'])
        self.assertNotIn('Label size needs review',expected_rows(lib,inp)[0][0]);lib.records.append(replace(p,row=p.row+1,customer='Different customer'));self.assertEqual(expected_rows(lib,inp)[0][0],'Multiple reviewed matches')
    def start_server(self,m=None,tls=None):
        s=Server(('127.0.0.1',0),RegistryCache(self.book,self.root),[],m);s.tls_context=tls;t=threading.Thread(target=s.serve_forever,daemon=True);t.start();self.addCleanup(s.server_close);self.addCleanup(s.shutdown);return s
    def test_retry_locked_workbook_preserves_approval_and_single_publish(self):
        p=self.pdf('new.pdf');m=Management(RegistryCache(self.book,self.root),password_record('test password 1234'));m.refresh();s=self.start_server(m);origin='http://127.0.0.1:'+str(s.server_port)
        def request(path,data=None,cookie=''):
            con=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=30);headers={'Cookie':cookie}
            if data is not None:headers.update({'Origin':origin,'Content-Type':'application/x-www-form-urlencoded'})
            try:con.request('POST' if data is not None else 'GET',path,urlencode(data) if data is not None else None,headers);r=con.getresponse();return r.status,r.read().decode('utf-8'),dict(r.getheaders())
            finally:con.close()
        code,_,heads=request('/manage/login',{'password':'test password 1234'});self.assertEqual(code,303);cookie=heads['Set-Cookie'].split(';')[0];csrf=re.search(r'name="csrf" value="([^"]+)"',request('/manage',cookie=cookie)[1])[1]
        code,body,_=request('/manage/preview',dict(csrf=csrf,token=next(iter(m.candidates)),customer='New customer',item='000123',size='4x6',classification='Non-UPC',description='Test'),cookie);self.assertEqual(code,200);nonce=re.search(r'name="plan" value="([^"]+)"',body)[1]
        fields=dict(csrf=csrf,plan=nonce,choice='keep',artwork_confirmed='yes',approval_date=date.today().isoformat(),approval_reference='TEST & evidence');lock=self.book.with_name('~$'+self.book.name);lock.touch();digest=sha256(self.book)
        code,body,_=request('/manage/publish',fields,cookie);self.assertEqual(code,409);self.assertIn('name="approval_date" type="date" value="'+date.today().isoformat()+'"',body);self.assertIn('Close Excel',body);self.assertNotIn('name="artwork_confirmed" value="yes" checked',body);self.assertEqual(sha256(self.book),digest);self.assertTrue(p.exists());newnonce=re.search(r'name="plan" value="([^"]+)"',body)[1];self.assertNotEqual(nonce,newnonce)
        lock.unlink();self.assertEqual(request('/manage/publish',fields,cookie)[0],409);fields['plan']=newnonce;self.assertEqual(request('/manage/publish',fields,cookie)[0],200);self.assertEqual(len(load_library(self.book).records),809);self.assertEqual(request('/manage/publish',fields,cookie)[0],409)
    @unittest.skipUnless(shutil.which('openssl'),'OpenSSL is optional for TLS fixture generation; verify corporate TLS onsite')
    def test_slow_tls_client_does_not_block_qa(self):
        cert=self.base/'cert.pem';key=self.base/'key.pem';subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-keyout',str(key),'-out',str(cert),'-days','1','-nodes','-subj','/CN=localhost'],check=True,capture_output=True)
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key);s=self.start_server(tls=ctx)
        # Unresponsive raw client holds a worker rather than the accepting thread.
        raw=socket.create_connection(('127.0.0.1',s.server_port),timeout=2);self.addCleanup(raw.close)
        client=http.client.HTTPSConnection('127.0.0.1',s.server_port,context=ssl._create_unverified_context(),timeout=3)
        try:client.request('GET','/revision');r=client.getresponse();self.assertEqual(r.status,200);self.assertIn(b'revision',r.read())
        finally:client.close()

if __name__=='__main__':unittest.main(verbosity=2)
