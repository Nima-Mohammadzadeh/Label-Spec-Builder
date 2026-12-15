"""V2.14 focused tests: UI semantics and safe I/O optimizations."""
import collections, tempfile, shutil, re, threading, http.client, unittest, time, json
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode
from bundled_runtime import bootstrap
bootstrap()
from proof_lookup import DEMO_BOOK, load_library, Library, sha256, searchable, resolve_pdf, matches
from web_host import page, RegistryCache, Server
from hosted_management import Management,password_record,review_page,queue_page
from new_proof_scanner import scan
from pypdf import PdfWriter

class OptimizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.lib=load_library(DEMO_BOOK)
    def test_search_sort_filters_and_pagination(self):
        lib=self.lib
        text=page(lib,1,{},True)
        self.assertIn('808 reviewed proofs',text);self.assertEqual(text.count('>Open PDF</a>'),50)
        self.assertIn('aria-sort="ascending"',text);self.assertIn('customer-options',text);self.assertIn('size-options',text);self.assertIn('href="/manage"',text)
        second=page(lib,1,{'page':['2']},False);self.assertIn('51–100',second);self.assertNotIn('href="/manage"',second)
        found=page(lib,1,{'q':['087818100634']},False);self.assertIn('087818100634',found)
        self.assertIn('No matching proofs',page(lib,1,{'q':['<script>']},False));self.assertNotIn('<script>',page(lib,1,{'q':['<script>']},False))
        asc=page(lib,1,{'sort':['customer'],'dir':['asc']});desc=page(lib,1,{'sort':['customer'],'dir':['desc']});self.assertNotEqual(re.findall(r'<td><strong>([^<]+)',asc)[0],re.findall(r'<td><strong>([^<]+)',desc)[0])
    def test_pending_and_duplicate_do_not_get_open_button(self):
        p=self.lib.records[0];other=replace(p,status='Pending')
        lib=Library([p,other],{},[],DEMO_BOOK);text=page(lib,1,{})
        self.assertIn('1 reviewed proofs',text);self.assertNotIn('>Open PDF</a>',text);self.assertIn('Review required',text)
    def test_cached_search_not_stale_on_change(self):
        searchable.cache_clear();p=self.lib.records[0];matches(p,'example');matches(p,'example');self.assertEqual(searchable.cache_info().hits,1)
        changed=replace(p,description='EXTRA-UNIQUE-TEST');self.assertTrue(matches(changed,'EXTRA-UNIQUE-TEST'));self.assertFalse(matches(p,'EXTRA-UNIQUE-TEST'))
    def test_single_reader_fallback_and_hash_check(self):
        p=self.lib.records[0];data=b'%PDF-1.7\nverified';import hashlib
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'Customer').mkdir();first=root/'Customer'/'primary.pdf';second=root/'Customer'/'old.pdf';first.write_bytes(b'%PDF- bad');second.write_bytes(data)
            h=hashlib.sha256(data).hexdigest();p=replace(p,path=r'Z:\Proofs\Customer\primary.pdf',sha=h)
            lib=Library([p],{p.id:[(r'Z:\Proofs\Customer\old.pdf',h)]},[],DEMO_BOOK)
            calls=[]
            def reader(path,p):
                calls.append(path);b=path.read_bytes()
                if hashlib.sha256(b).hexdigest()!=p.sha:raise ValueError('Failed integrity check')
                return b
            self.assertEqual(resolve_pdf(p,lib,root,reader=reader),(data,True));self.assertEqual(calls,[first,second]);first.write_bytes(data);calls.clear();self.assertEqual(resolve_pdf(p,lib,root,reader=reader),(data,False));self.assertEqual(calls,[first])
            with patch('proof_lookup.sha256',side_effect=AssertionError('Double read')):self.assertEqual(resolve_pdf(p,lib,root,reader=reader),(data,False))
    def test_queue_change_revision_and_session_status(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'Proofs';root.mkdir();book=Path(d)/'book.xlsx';shutil.copy2(DEMO_BOOK,book);cache=RegistryCache(book,root);m=Management(cache,password_record('test password 1234'))
            m.refresh();rev=m.queue_revision;m.refresh();self.assertEqual(m.queue_revision,rev)
            p=root/'Customer'/'new.pdf';p.parent.mkdir();w=PdfWriter();w.add_blank_page(width=300,height=400);w.write(p);m.refresh();self.assertGreater(m.queue_revision,rev);rev=m.queue_revision;m.refresh();self.assertEqual(m.queue_revision,rev)
            token=m.login('test password 1234');session=m.sessions[token];expiry=session['expires'];s=Server(('127.0.0.1',0),cache,[],m);t=threading.Thread(target=s.serve_forever,daemon=True);t.start();self.addCleanup(s.server_close);self.addCleanup(s.shutdown)
            def request(path,data=None,cookie=True):
                con=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=15);headers={}
                if cookie:headers['Cookie']='pl_session='+token
                if data is not None:headers.update({'Content-Type':'application/x-www-form-urlencoded','Origin':f'http://127.0.0.1:{s.server_port}'})
                try:con.request('POST' if data else 'GET',path,urlencode(data) if data else None,headers);r=con.getresponse();return r.status,r.read().decode()
                finally:con.close()
            self.assertEqual(request('/manage/status',cookie=False)[0],401);self.assertEqual(request('/manage/status')[0],200);self.assertEqual(session['expires'],expiry)
            candidate=next(iter(m.candidates));fields=dict(csrf=session['csrf'],token=candidate,customer='Corrected Customer',item='not a UPC',size='4 x 6',classification='UPC',description='Draft description')
            status,body=request('/manage/preview',fields);self.assertEqual(status,409);self.assertIn('not a UPC',body);self.assertIn('UPC must contain',body)
            status,body=request('/manage/review?t='+candidate);self.assertEqual(status,200);self.assertIn('Corrected Customer',body);self.assertIn('Draft description',body)
            fields.update(classification='Non-UPC');self.assertEqual(request('/manage/preview',fields)[0],200);self.assertIn('not a UPC',request('/manage/review?t='+candidate)[1]);self.assertEqual(len(load_library(book).records),808)
if __name__=='__main__':unittest.main()
