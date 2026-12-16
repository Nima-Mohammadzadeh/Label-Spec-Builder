"""Proof builder and encoding breakdown tests (Brett's epc_engine); disposable data only."""
import base64, shutil, struct, tempfile, unittest, zlib
from pathlib import Path
import encoding_breakdown, epc_engine, proof_builder, proof_info
from new_proof_scanner import scan, HERE, validate_pdf

JPEG = base64.b64decode('/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDABALDA4MChAODQ4SERATGCgaGBYWGDEjJR0oOjM9PDkzODdASFxOQERXRTc4UG1RV19iZ2hnPk1xeXBkeFxlZ2P/2wBDARESEhgVGC8aGi9jQjhCY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2P/wAARCAAIABADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwBtFFFeWeyf/9k=')


def png(path, w, h, ctype, pixel):
    raw = b''.join(b'\x00' + bytes(pixel) * w for _ in range(h))
    def chunk(k, d): return struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d) & 0xffffffff)
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, ctype, 0, 0, 0))
                     + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))
    return path


class BreakdownTests(unittest.TestCase):
    def test_gs1_example_decodes(self):
        b = encoding_breakdown.breakdown({'epc_hex': '3074257BF7194E4000001A85'})
        self.assertEqual((b['scheme'], b['uri'], b['gtin']), ('SGTIN-96', 'urn:epc:tag:sgtin-96:3.0614141.812345.6789', '80614141123458'))
        self.assertEqual([r['bits'] for r in b['rows']], [8, 3, 3, 24, 20, 38])
        self.assertEqual(''.join(r['binary'] for r in b['rows']), epc_engine.decode('3074257BF7194E4000001A85')['binary'])
        self.assertEqual([t['serial'] for t in b['tags']], ['6789', '6790', '6791', '6792', '6793'])

    def test_upc_encodes_sequence(self):
        b = encoding_breakdown.breakdown({'upc': '0123-4567-8905', 'starting_serial': '1001', 'count': '3'})
        self.assertEqual([t['epc_hex'] for t in b['tags']], ['303400C0E4424C80000003E9', '303400C0E4424C80000003EA', '303400C0E4424C80000003EB'])

    def test_other_schemes_and_errors(self):
        self.assertEqual(encoding_breakdown.breakdown({'scheme': 'USDOD-96', 'identifier': '2S194', 'starting_serial': '12345'})['rows'][2]['value'], '2S194')
        self.assertEqual(len(encoding_breakdown.breakdown({'scheme': 'SSCC-96', 'identifier': '106141412345678908'})['tags']), 1)
        with self.assertRaises(ValueError):
            encoding_breakdown.breakdown({'upc': '012345678900'})  # bad check digit
        with self.assertRaises(ValueError):
            encoding_breakdown.breakdown({})


@unittest.skipUnless(proof_builder.TEMPLATE.is_file(), 'proof template not in this install')
class BuilderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.tmp)

    def test_built_proof_is_read_by_the_monitor(self):
        jpg = self.tmp / 'label.jpg'; jpg.write_bytes(JPEG)
        root = self.tmp / 'Proofs'; book = self.tmp / 'Proof_Registry.xlsx'
        shutil.copy2(HERE / 'Proof_Registry_Optimized.xlsx', book)
        out = proof_builder.build_proof({'Customer': 'Acme Foods', 'Part Description': 'RFID label', 'Label Size': '4 x 2 in',
                                         'Approved By': 'J. Smith', 'Approval Date': '12/10/2026'},
                                        root / 'Acme' / 'proof.pdf', jpg,
                                        [png(self.tmp / 'a.png', 5, 4, 6, (10, 20, 30, 128)), png(self.tmp / 'b.png', 5, 4, 2, (1, 2, 3))],
                                        {'upc': '012345678905', 'starting_serial': '7'})
        text, fields = validate_pdf(out, fields=True)
        self.assertEqual((fields['Breakdown EPC'], fields['Seq Serial 2'], fields['Enc Field 6'], fields['Starting Serial']),
                         ('303400C0E4424C8000000007', '8', 'Serial Number', '7'))
        v, src = proof_info.read(text, fields)
        self.assertEqual((src, v['item'], v['classification']), ('form', '012345678905', 'UPC'))  # item from the encoding
        c = next(c for c in scan(book, root)[0] if c.status == 'New')
        self.assertEqual((c.customer, c.size, c.approval_date, c.form), ('Acme Foods', '4 x 2 in', '2026-12-10', 'form'))

    def test_unknown_field_refused(self):
        with self.assertRaises(ValueError):
            proof_builder.build_proof({'Customr': 'x'}, self.tmp / 'x.pdf')
        self.assertFalse((self.tmp / 'x.pdf').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
