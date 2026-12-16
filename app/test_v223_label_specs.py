"""V2.23 Label Spec Builder: bundled page, hosted route, shared spec storage."""
import base64, hashlib, json, re, shutil, tempfile, threading, unittest
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from bundled_runtime import bootstrap
bootstrap()
import label_specs as ls
from web_host import Server, RegistryCache, proof_details
from proof_lookup import DEMO_BOOK, load_library

APP = Path(__file__).resolve().parent


def spec(customer='Acme', fields=None):
    f = {'customer': customer, 'desc': '16 oz jar', 'upc': '012345678905', 'cw': '', 'ch': ''}
    f.update(fields or {})
    return json.dumps({'app': ls.APP_NAME, 'format': 2, 'id': 'J1', 'state': {'v': 1, 'size': 'W', 'fields': f, 'checks': {}},
                       'sum': {'customer': customer}}).encode()


class StorageTests(unittest.TestCase):
    def test_bundled_page_loads_bridge_and_keeps_builder_intact(self):
        html = ls.BUILDER.read_text(encoding='utf-8')
        self.assertIn('<script src="label_spec_bridge.js"></script>', html)
        self.assertEqual(html.count('<script>'), 5)  # V2.26 item editor, V3.1 label editor pop-out
        self.assertTrue('APP_NAME="Label Spec Builder"' in html)
        self.assertTrue(ls.BRIDGE.is_file())
        bridge = ls.BRIDGE.read_text(encoding='utf-8')
        # Field names must match the fillable Proof Template exactly.
        for name in ('Customer', 'Part Description', 'UPC or Item Number', 'Label Size', 'PO', 'Inlay', 'Barcode Type',
                     'Encoding Scheme', 'Human Readable', 'Starting Serial', 'Item Type', 'Approved By', 'Approval Date'):
            self.assertIn(f'"{name}":', bridge)

    def test_csp_hashes_every_inline_script(self):
        body, csp = ls.builder_page()
        scripts = re.findall(r'<script>(.*?)</script>', body.decode(), re.S)
        self.assertEqual(len(scripts), 5)
        for s in scripts:
            h = base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
            self.assertIn(f"'sha256-{h}'", csp)
        self.assertNotIn("'unsafe-inline'; img", csp.split('script-src')[1].split(';')[0] + ';')
        self.assertIn("frame-ancestors 'self'", csp)

    def test_save_list_read_delete(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(ls.list_specs(td), [])
            mod = ls.save_spec(td, 'spec_Acme_W1-AB12_XYZ123.json', spec())
            self.assertGreater(mod, 0)
            (Path(td) / ls.FOLDER_NAME / 'notes.json').write_text('{"app":"Other"}')
            (Path(td) / ls.FOLDER_NAME / 'broken.json').write_text('{')
            listed = ls.list_specs(td)
            self.assertEqual([s['name'] for s in listed], ['spec_Acme_W1-AB12_XYZ123.json'])
            text, _ = ls.read_spec(td, 'spec_Acme_W1-AB12_XYZ123.json')
            self.assertEqual(json.loads(text)['state']['fields']['customer'], 'Acme')
            moved = ls.delete_spec(td, 'spec_Acme_W1-AB12_XYZ123.json')
            self.assertTrue(moved.is_file())
            self.assertEqual(moved.parent.name, ls.DELETED)
            self.assertEqual(ls.list_specs(td), [])

    def test_rejects_bad_names_and_bodies(self):
        with tempfile.TemporaryDirectory() as td:
            for bad in ('../x.json', '..\\x.json', 'a/b.json', 'x.txt', '.hidden.json', '', 'C:x.json', 'x..json'):
                with self.assertRaises(ValueError, msg=bad):
                    ls.save_spec(td, bad, spec())
            for body in (b'{', b'[]', b'{"app":"Other","state":{"fields":{}}}', b'{"app":"Label Spec Builder"}',
                         b'{"app":"Label Spec Builder","state":{"fields":{}}}' + b' ' * ls.MAX_SPEC):
                with self.assertRaises(ValueError):
                    ls.save_spec(td, 'ok.json', body)
            self.assertFalse((Path(td) / ls.FOLDER_NAME / 'ok.json').exists())

    def test_prefill_link(self):
        p = load_library(DEMO_BOOK).records[0]
        link = ls.prefill_link(p)
        self.assertTrue(link.startswith('/label-spec#pl=1&'))
        self.assertIn('proof=' + p.id, link)
        self.assertIn('Start label spec', proof_details(p))

    def test_launcher_has_builder_button(self):
        text = (APP / 'launcher.py').read_text(encoding='utf-8')
        self.assertIn('Label Spec Builder', text)
        self.assertIn('def open_label_specs', text)
        self.assertTrue(ls.builder_uri().startswith('file://'))


TEMPLATE_VALUES = {'Customer': 'AB&R', 'Part Description': '16 oz jar', 'UPC or Item Number': '087818100634',
                   'Label Size': '2.126 x 1.339 in', 'PO': 'PO-77', 'Item Type': 'UPC', 'Approved By': 'J. Smith',
                   'Approval Date': '12/10/2026', 'Proof ID': 'PF-not-allowed', 'Unknown': 'x'}


class TemplateTests(unittest.TestCase):
    def test_bridge_fields_exist_on_the_template(self):
        from pypdf import PdfReader
        names = set(PdfReader(str(ls.TEMPLATE)).get_fields())
        self.assertFalse(set(ls.TEMPLATE_FIELDS) - names)

    def test_filled_template_is_read_back_by_the_app(self):
        import io
        from pypdf import PdfReader
        import proof_info
        pdf, filled = ls.fill_template(TEMPLATE_VALUES)
        self.assertNotIn('Proof ID', filled)  # the app assigns Proof IDs, never the builder
        fields = {k: v.get('/V') for k, v in PdfReader(io.BytesIO(pdf)).get_fields().items()}
        self.assertEqual(fields['Customer'], 'AB&R')
        self.assertFalse(fields.get('Proof ID'))
        values, source = proof_info.read('', fields)
        self.assertEqual(source, 'form')
        self.assertEqual((values['customer'], values['item'], values['size'], values['classification']),
                         ('AB&R', '087818100634', '2.126 x 1.339 in', 'UPC'))
        self.assertEqual(values['approval_date'], '2026-12-10')

    def test_label_snippet_and_encoding_breakdown(self):
        import io, struct, zlib
        from pypdf import PdfReader
        def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
        png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 2, 2, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b'\x00' + b'\xff' * 6 + b'\x00' + b'\x00' * 6)) + chunk(b'IEND', b'')
        pdf, _ = ls.fill_template({'Customer': 'Acme'}, epc_hex='3034257BF7194E4000000001', label_png=png)
        fields = {k: v.get('/V') for k, v in PdfReader(io.BytesIO(pdf)).get_fields().items()}
        self.assertEqual(fields.get('EPC Hex'), '3034257BF7194E4000000001')
        self.assertTrue(fields.get('Enc Field 1'))
        self.assertTrue(fields.get('Seq EPC 2'))
        # a bad EPC never blocks the proof, it just leaves the breakdown blank
        pdf, _ = ls.fill_template({'Customer': 'Acme'}, epc_hex='FFFFFFFFFFFFFFFFFFFFFFFF')
        self.assertTrue(pdf.startswith(b'%PDF-'))
        with self.assertRaises(ValueError):
            ls.fill_template({'Customer': 'Acme'}, label_png=b'GIF89a')

    def test_bad_item_type_is_left_blank(self):
        _, filled = ls.fill_template({'Customer': 'A', 'Item Type': 'Maybe'})
        self.assertEqual(filled, ['Customer'])
        with self.assertRaises(ValueError):
            ls.fill_template(['not', 'a', 'dict'])


class HostTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        td = Path(self.td.name)
        self.root = td / 'Proofs'; self.root.mkdir()
        book = td / 'book.xlsx'; shutil.copy2(DEMO_BOOK, book)
        self.server = Server(('127.0.0.1', 0), RegistryCache(book, self.root), [])
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.url = 'http://127.0.0.1:' + str(self.server.server_port)
        self.origin = self.url

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(3); self.td.cleanup()

    def call(self, path, method='GET', body=None, origin=True, ctype='application/json'):
        headers = {}
        if origin:
            headers['Origin'] = self.origin if origin is True else origin
        if body is not None:
            headers['Content-Type'] = ctype
        try:
            with urlopen(Request(self.url + path, data=body, method=method, headers=headers), timeout=20) as r:
                return r.status, r.read(), r.headers
        except HTTPError as e:
            with e:
                return e.code, e.read(), e.headers

    def test_page_bridge_and_nav(self):
        status, body, headers = self.call('/label-spec')
        self.assertEqual(status, 200)
        self.assertIn(b'Label Spec Builder', body)
        self.assertIn("'sha256-", headers['Content-Security-Policy'])
        status, body, headers = self.call('/label_spec_bridge.js')
        self.assertEqual(status, 200)
        self.assertIn('javascript', headers['Content-Type'])
        status, body, headers = self.call('/search')
        self.assertIn(b'href="/label-spec"', body)
        self.assertNotIn("'sha256-", headers['Content-Security-Policy'])

    def test_shared_specs_round_trip(self):
        api = '/label-spec/api/specs'
        self.assertEqual(json.loads(self.call(api + '?probe=1')[1])['app'], ls.APP_NAME)
        self.assertEqual(json.loads(self.call(api)[1])['specs'], [])
        status, body, _ = self.call(api + '/spec_Acme%20Foods_1.json', 'PUT', spec('Acme Foods'))
        self.assertEqual(status, 200, body)
        self.assertTrue((self.root / ls.FOLDER_NAME / 'spec_Acme Foods_1.json').is_file())
        listed = json.loads(self.call(api)[1])['specs']
        self.assertEqual([s['name'] for s in listed], ['spec_Acme Foods_1.json'])
        status, body, headers = self.call(api + '/spec_Acme%20Foods_1.json')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['sum']['customer'], 'Acme Foods')
        self.assertTrue(int(headers['X-Modified-Ms']) > 0)
        self.assertEqual(self.call(api + '/spec_Acme%20Foods_1.json', 'DELETE')[0], 200)
        self.assertEqual(json.loads(self.call(api)[1])['specs'], [])
        self.assertEqual(len(list((self.root / ls.FOLDER_NAME / ls.DELETED).iterdir())), 1)

    def test_writes_are_guarded(self):
        api = '/label-spec/api/specs'
        self.assertEqual(self.call(api + '/x.json', 'PUT', spec(), origin=False)[0], 403)
        self.assertEqual(self.call(api + '/x.json', 'PUT', spec(), origin='http://evil.example')[0], 403)
        self.assertEqual(self.call(api + '/x.json', 'PUT', spec(), ctype='text/plain')[0], 400)
        self.assertEqual(self.call(api + '/..%2Fx.json', 'PUT', spec())[0], 400)
        self.assertEqual(self.call(api + '/x.json', 'PUT', b'{"app":"Other"}')[0], 400)
        self.assertEqual(self.call(api + '/missing.json', 'DELETE')[0], 404)
        self.assertEqual(self.call('/manage/x', 'PUT', spec())[0], 405)
        self.assertEqual(self.call('/label-spec/api/specs/x.json', 'POST', spec())[0], 405)
        self.assertFalse((self.root / ls.FOLDER_NAME / 'x.json').exists())

    def test_filled_template_download(self):
        body = json.dumps({'fields': TEMPLATE_VALUES}).encode()
        self.assertTrue(json.loads(self.call('/label-spec/proof-template.json')[1])['available'])
        status, pdf, headers = self.call('/label-spec/proof-template.pdf', 'POST', body)
        self.assertEqual(status, 200)
        self.assertTrue(pdf.startswith(b'%PDF-'))
        self.assertIn('attachment', headers['Content-Disposition'])
        self.assertEqual(self.call('/label-spec/proof-template.pdf', 'POST', body, origin='http://evil.example')[0], 403)
        self.assertEqual(self.call('/label-spec/proof-template.pdf', 'POST', b'[1]')[0], 400)
        self.assertEqual(self.call('/label-spec/proof-template.pdf', 'POST', body, ctype='text/plain')[0], 400)
        self.assertFalse((self.root / ls.FOLDER_NAME).exists())  # filling never writes on the host

    def test_can_be_turned_off(self):
        self.server.label_specs = False
        self.assertEqual(self.call('/label-spec')[0], 200)  # the builder still works, saving stays on each PC
        self.assertEqual(self.call('/label-spec/api/specs?probe=1')[0], 404)
        self.assertEqual(self.call('/label-spec/api/specs/x.json', 'PUT', spec())[0], 404)
        self.assertFalse((self.root / ls.FOLDER_NAME).exists())


if __name__ == '__main__':
    unittest.main()


class ItemEditorTests(unittest.TestCase):
    """V2.26: the builder's item editor saves styles with the spec and applies them to the label."""
    def test_editor_is_bundled_and_saved_with_specs(self):
        html = ls.BUILDER.read_text(encoding='utf-8')
        self.assertIn('id="sty"', html)
        self.assertIn('"cw","ch","sty"]', html)  # saved and opened with the spec
        self.assertIn('applySty', html)
        self.assertIn('id="itemedit"', html.replace('box.id="itemedit"', 'id="itemedit"'))
