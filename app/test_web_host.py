from test_fixture_approval import fixture_publish
import concurrent.futures, json, shutil, tempfile, threading, unittest
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from dataclasses import replace
from bundled_runtime import bootstrap
bootstrap()
from web_host import Server, RegistryCache, settings
from proof_lookup import DEMO_BOOK, load_library, sha256
from new_proof_scanner import scan, publish
from pypdf import PdfWriter

class WebHostTests(unittest.TestCase):
    def test_configuration(self):
        with tempfile.TemporaryDirectory() as td:
            cfg=Path(td)/'host.json'
            for bind,approval,clients,ok in [('127.0.0.1',False,[],True),('0.0.0.0',True,['10.0.0.0/24'],False),('8.8.8.8',True,['10.0.0.0/24'],False),('10.0.0.1',False,['10.0.0.0/24'],False),('10.0.0.1',True,[],False),('10.0.0.1',True,['0.0.0.0/0'],False),('10.0.0.1',True,['10.0.0.0/24'],True)]:
                cfg.write_text(json.dumps(dict(bind=bind,lan_approved=approval,allowed_clients=clients)))
                if ok:settings(cfg)
                else:
                    with self.assertRaises(ValueError):settings(cfg)
    def test_host_publish_refresh_and_simultaneous_clients(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'Proofs';root.mkdir();book=Path(td)/'book.xlsx';shutil.copy2(DEMO_BOOK,book)
            before=load_library(book);original=sha256(book);cache=RegistryCache(book,root);server=Server(('127.0.0.1',0),cache,[])
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url='http://127.0.0.1:'+str(server.server_port)
            def get(p='/search'):
                with urlopen(url+p,timeout=20) as r:return r.read()
            def rejected(p,code,method='GET'):
                with self.assertRaises(HTTPError) as e:urlopen(Request(url+p,method=method),timeout=20)
                self.assertEqual(e.exception.code,code);e.exception.close()
            try:
                self.assertIn(b'/favicon.ico',get());self.assertTrue(get('/logo.png').startswith(b'\x89PNG'));self.assertTrue(get('/favicon.ico').startswith(b'\x00\x00\x01\x00'));self.assertIn(b'808 reviewed proofs',get()); self.assertIn(b'087818100634',get('/?q=087818100634'))
                self.assertIn(b'No matching proofs',get('/?q=%3Cscript%3E'))
                self.assertNotIn(b'<script>',get('/?q=%3Cscript%3E'))
                rejected('/pdf/../../book.xlsx',404);rejected('/book.xlsx',404);rejected('/publish',405,'POST');self.assertEqual(sha256(book),original)
                with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
                    self.assertTrue(all(b'808 reviewed proofs' in x for x in ex.map(lambda _:get(),range(12))))
                oldrev=json.loads(get('/revision'))['revision']
                p=root/'New customer'/'new.pdf';p.parent.mkdir();wr=PdfWriter();wr.add_blank_page(width=612,height=792);wr.write(p)
                c=replace(scan(book,root)[0][0],item='000123456789',size='4 x 6 in',classification='UPC')
                rejected('/pdf/'+c.id,404);backup=fixture_publish(book,root,c,approval_confirmed=True);self.assertEqual(sha256(backup),original)
                self.assertGreater(json.loads(get('/revision'))['revision'],oldrev);self.assertIn(b'809 reviewed proofs',get());self.assertIn(b'000123456789',get('/?q=000123456789'))
                self.assertFalse(p.exists());p=p.with_name(f'{c.customer} - {c.id} - {c.date}.pdf');self.assertEqual(get('/pdf/'+c.id),p.read_bytes());self.assertEqual(load_library(book).records[:-1],before.records)
                p.write_bytes(b'%PDF- changed');rejected('/pdf/'+c.id,409)
                book.unlink();rejected('/search',503);rejected('/api/search',503)
            finally:server.shutdown();server.server_close();thread.join(3)
if __name__=='__main__':unittest.main()
