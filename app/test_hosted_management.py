import unittest, tempfile, shutil, threading, json, ipaddress, re, http.client
from pathlib import Path
from urllib.parse import urlencode
from unittest.mock import patch
from bundled_runtime import bootstrap
bootstrap()
from pypdf import PdfWriter
from proof_lookup import DEMO_BOOK,load_library,sha256
from web_host import Server,RegistryCache,settings
from hosted_management import Management,password_record,verify_password,access_settings,save_access
import new_proof_scanner as sc

class HostedTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);d=Path(self.tmp.name);self.root=d/'Proofs';self.root.mkdir();self.book=d/'master.xlsx';shutil.copy2(DEMO_BOOK,self.book);self.cache=RegistryCache(self.book,self.root);self.record=password_record('test password 1234');self.original=load_library(self.book).records
    def pdf(self,name,width):
        p=self.root/'Test Customer'/name;p.parent.mkdir(exist_ok=True);w=PdfWriter();w.add_blank_page(width=width,height=400);w.write(p);return p
    def server(self,management=None):
        s=Server(('127.0.0.1',0),self.cache,[],management);t=threading.Thread(target=s.serve_forever,daemon=True);t.start();self.addCleanup(s.server_close);self.addCleanup(s.shutdown);self.base='http://127.0.0.1:'+str(s.server_port);self.port=s.server_port;return s
    def request(self,path,form=None,cookie=None,origin=True):
        con=http.client.HTTPConnection('127.0.0.1',self.port,timeout=90);headers={}
        if cookie:headers['Cookie']=cookie
        if form is not None:
            headers['Content-Type']='application/x-www-form-urlencoded'
            if origin:headers['Origin']=self.base
        try:
            con.request('POST' if form is not None else 'GET',path,urlencode(form) if form is not None else None,headers);r=con.getresponse();return r.status,r.read().decode('utf-8',errors='replace'),dict(r.getheaders())
        finally:con.close()
    def login(self):
        status,_,headers=self.request('/manage/login',{'password':'test password 1234'});self.assertEqual(status,303);cookie=headers['Set-Cookie'].split(';')[0];self.assertIn('HttpOnly',headers['Set-Cookie']);self.assertIn('SameSite=Strict',headers['Set-Cookie']);status,body,_=self.request('/manage',cookie=cookie);self.assertEqual(status,200);csrf=re.search(r'name="csrf" value="([^"]+)"',body).group(1);return cookie,csrf
    def preview(self,m,cookie,csrf,item='001234567890',size='4 x 6'):
        token=next(iter(m.candidates));status,body,_=self.request('/manage/preview',dict(csrf=csrf,token=token,customer='Test Customer',item=item,size=size,classification='UPC',description='Example'),cookie);self.assertEqual(status,200,body);nonce=re.search(r'name="plan" value="([^"]+)"',body).group(1);return token,nonce,body
    def test_password_and_remote_https(self):
        self.assertTrue(verify_password('test password 1234',self.record));self.assertFalse(verify_password('wrong',self.record));self.assertNotIn('test password',str(self.record))
        with self.assertRaises(ValueError):password_record('short')
        c={'host_access':'management','management_password':self.record};self.assertEqual(access_settings(c,ipaddress.IPv4Address('127.0.0.1')),'management')
        with self.assertRaises(ValueError):access_settings(c,ipaddress.IPv4Address('10.44.4.5'))
        c.update(tls_certificate='cert.pem',tls_private_key='key.pem');self.assertEqual(access_settings(c,ipaddress.IPv4Address('10.44.4.5')),'management')
        cfg=self.root/'host.json';cfg.write_text(json.dumps({'bind':'127.0.0.1'}));save_access(cfg,'management','test password 1234');self.assertTrue(verify_password('test password 1234',json.loads(cfg.read_text())['management_password']));save_access(cfg,'read-only');self.assertEqual(json.loads(cfg.read_text())['host_access'],'read-only')
    def test_session_expiry_and_login_limit(self):
        m=Management(self.cache,self.record);self.server(m);cookie,csrf=self.login()
        with m.lock:
            for session in m.sessions.values():session['expires']=0
        self.assertEqual(self.request('/manage/scan',{'csrf':csrf},cookie)[0],401)
        for _ in range(5):self.assertIsNone(m.login('wrong'))
        self.assertIsNone(m.login('test password 1234'))
    def test_readonly(self):
        self.server();before=sha256(self.book);status,body,_=self.request('/search');self.assertIn('808 reviewed proofs',body);self.assertNotIn('href="/manage"',body);self.assertEqual(self.request('/manage')[0],404);self.assertEqual(self.request('/manage/publish',{})[0],405);self.assertEqual(sha256(self.book),before)
    def test_auth_csrf_and_logout(self):
        m=Management(self.cache,self.record);self.pdf('test.pdf',300);m.refresh();self.server(m);before=sha256(self.book)
        self.assertIn('Management password',self.request('/manage')[1]);self.assertEqual(self.request('/manage/publish',{'csrf':'x'})[0],401);self.assertEqual(self.request('/manage/login',{'password':'test password 1234'},origin=False)[0],403);self.assertEqual(self.request('/manage/login',{'password':'bad'})[0],401)
        cookie,csrf=self.login();self.assertEqual(self.request('/manage/scan',{'csrf':'bad'},cookie)[0],403);self.assertEqual(self.request('/manage/scan',{'csrf':csrf},cookie,origin=False)[0],403);self.assertEqual(self.request('/manage/logout',{'csrf':csrf},cookie)[0],303);self.assertEqual(self.request('/manage/scan',{'csrf':csrf},cookie)[0],401);self.assertEqual(sha256(self.book),before)
    def test_browser_publish_and_revision(self):
        m=Management(self.cache,self.record);p=self.pdf('test.pdf',300);m.refresh();self.server(m);cookie,csrf=self.login();token,nonce,body=self.preview(m,cookie,csrf)
        self.assertEqual(self.request('/manage/pdf?t='+token,cookie=cookie)[0],200);status,body,_=self.request('/manage/publish',dict(csrf=csrf,plan=nonce,choice='keep',artwork_confirmed='yes',approval_date=__import__('datetime').date.today().isoformat(),approval_reference='TEST FIXTURE'),cookie);self.assertEqual(status,200,body);self.assertIn('Published',body);self.assertFalse(p.exists());lib=load_library(self.book);self.assertEqual(lib.records[:-1],self.original);old=lib.records[-1];self.assertEqual(old.item,'001234567890');self.assertIn('809 reviewed proofs',self.request('/search')[1]);self.assertEqual(self.request('/manage/publish',dict(csrf=csrf,plan=nonce,choice='keep',artwork_confirmed='yes',approval_date=__import__('datetime').date.today().isoformat(),approval_reference='TEST FIXTURE'),cookie)[0],409)
        self.pdf('revision.pdf',320);m.refresh();token,nonce,body=self.preview(m,cookie,csrf,size='5 x 6');self.assertIn(old.id,body);status,body,_=self.request('/manage/publish',dict(csrf=csrf,plan=nonce,choice='0',artwork_confirmed='yes',approval_date=__import__('datetime').date.today().isoformat(),approval_reference='TEST FIXTURE'),cookie);self.assertEqual(status,200,body);lib=load_library(self.book);self.assertEqual(len(lib.records),809);self.assertEqual(lib.records[:-1],self.original);self.assertNotEqual(lib.records[-1].id,old.id);self.assertTrue(list((self.root/'_Superseded_Proofs').rglob('*.pdf')));self.assertEqual(self.request('/pdf/'+old.id)[0],404)
    def test_cache_invalidation_and_force(self):
        p=self.pdf('test.pdf',300);memo={}
        with patch.object(sc,'load_library',wraps=sc.load_library) as load,patch.object(sc,'validate_pdf',wraps=sc.validate_pdf) as extract:
            first=sc.scan(self.book,self.root,optimization=memo)[0];second=sc.scan(self.book,self.root,optimization=memo)[0];self.assertEqual(first,second);self.assertEqual(load.call_count,1);self.assertEqual(extract.call_count,1)
            self.pdf('test.pdf',400);third=sc.scan(self.book,self.root,optimization=memo)[0];self.assertNotEqual(first[0].sha,third[0].sha);self.assertEqual(extract.call_count,2)
            sc.scan(self.book,self.root,verify_known=True,optimization=memo);self.assertEqual(load.call_count,2);self.assertEqual(extract.call_count,3)
    def test_scan_failure_and_publish_lock(self):
        m=Management(self.cache,self.record);self.pdf('test.pdf',300);m.refresh();self.server(m);cookie,csrf=self.login();token,nonce,body=self.preview(m,cookie,csrf);before=sha256(self.book);lock=self.book.with_name('~$'+self.book.name);lock.touch();status,body,_=self.request('/manage/publish',dict(csrf=csrf,plan=nonce,choice='keep',artwork_confirmed='yes',approval_date=__import__('datetime').date.today().isoformat(),approval_reference='TEST FIXTURE'),cookie);self.assertEqual(status,409);self.assertIn('Close Excel',body);self.assertEqual(sha256(self.book),before);self.assertTrue((self.root/'Test Customer'/'test.pdf').exists());lock.unlink()
        self.book.unlink();self.assertRaises(OSError,m.refresh);self.assertFalse(m.candidates);self.assertEqual(self.request('/search')[0],503)

if __name__=='__main__':unittest.main()
