"""V2.22 PROOF INFO block regression tests; disposable data only."""
from test_fixture_approval import fixture_publish
import shutil, tempfile, unittest
from dataclasses import replace
from pathlib import Path
from new_proof_scanner import scan, HERE, load_library
import proof_info


def text_pdf(path, lines):
    """Minimal one-page PDF with live Helvetica text, one line per entry."""
    def esc(s): return s.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
    ops = ['BT /F1 10 Tf 12 TL 40 750 Td'] + [f'({esc(l)}) Tj T*' for l in lines] + ['ET']
    stream = '\n'.join(ops).encode('latin-1')
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>',
            b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>',
            b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream',
            b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    out = bytearray(b'%PDF-1.4\n'); offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out)); out += b'%d 0 obj\n' % i + o + b'\nendobj\n'
    xref = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1)
    out += b''.join(b'%010d 00000 n \n' % o for o in offsets)
    out += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, xref)
    path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(bytes(out)); return path


BLOCK = ['NET WT 16 OZ', 'Type: glossy finish', 'PROOF INFO', 'Customer: Acme Foods', 'Type: UPC',
         'UPC / Item Number: 0123 4567 8905', 'Item Description: Peanut Butter 16 oz', 'Label Size: 4" x 6"',
         'Approval Date: 2026-12-10', 'Approval Reference: Email from buyer 12/10']


class ParseTests(unittest.TestCase):
    def test_full_block(self):
        v, src = proof_info.read('\n'.join(BLOCK))
        self.assertEqual(src, 'text')
        self.assertEqual(v, {'customer': 'Acme Foods', 'classification': 'UPC', 'item': '012345678905',
                             'description': 'Peanut Butter 16 oz', 'size': '4 x 6 in',
                             'approval_date': '2026-12-10', 'approval_reference': 'Email from buyer 12/10'})

    def test_split_lines_and_run_together(self):
        v, _ = proof_info.read('PROOF INFO\nCustomer:\nBeta Co\nLabel Size:\n101.6 x 152.4 mm')
        self.assertEqual((v['customer'], v['size']), ('Beta Co', '101.6 x 152.4 mm'))
        v, _ = proof_info.read('PROOF INFO Customer: Beta Co Type: Non-UPC UPC / Item Number: AB-77 Replaces: PF-1a2b3c4d5e6f7a8b')
        self.assertEqual((v['customer'], v['classification'], v['item'], v['replaces']), ('Beta Co', 'Non-UPC', 'AB-77', 'PF-1A2B3C4D5E6F7A8B'))

    def test_no_guessing(self):
        self.assertEqual(proof_info.read('Customer: Someone\nType: matte'), ({}, ''))  # generic labels need the heading
        v, _ = proof_info.read('PROOF INFO\nType: UPC\nUPC / Item Number: ABC-1\nApproval Date: 12/10/2026\nType: UPC or Non-UPC')
        self.assertNotIn('classification', v)  # UPC type with a non-UPC number, and conflicting Type lines
        self.assertNotIn('approval_date', v)  # only YYYY-MM-DD is accepted
        v, _ = proof_info.read('PROOF INFO\nCustomer: A\nCustomer: B')
        self.assertNotIn('customer', v)


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'Proofs'; self.root.mkdir()
        self.book = Path(self.tmp.name) / 'Proof_Registry.xlsx'
        shutil.copy2(HERE / 'Proof_Registry_Optimized.xlsx', self.book)

    def new(self):
        return [c for c in scan(self.book, self.root)[0] if c.status == 'New']

    def test_block_prefills_new_proof_and_survives_cache(self):
        text_pdf(self.root / 'Acme' / 'label.pdf', BLOCK)
        cache = {}
        for _ in range(2):  # second scan uses cached extraction
            c = next(c for c in scan(self.book, self.root, optimization=cache)[0] if c.status == 'New')
            self.assertEqual((c.customer, c.item, c.classification, c.size, c.description, c.approval_date, c.approval_reference, c.form),
                             ('Acme Foods', '012345678905', 'UPC', '4 x 6 in', 'Peanut Butter 16 oz', '2026-12-10', 'Email from buyer 12/10', 'text'))
            self.assertTrue(c.issue.startswith('PROOF INFO block read.'))

    def test_replaces_id_links_to_existing_proof(self):
        text_pdf(self.root / 'Acme' / 'first.pdf', ['PROOF INFO', 'Customer: Acme Foods', 'Type: Non-UPC', 'UPC / Item Number: ZX-100', 'Label Size: 2 x 3 in'])
        c = self.new()[0]
        fixture_publish(self.book, self.root, c, approval_confirmed=True)
        old = load_library(self.book).records[-1]
        text_pdf(self.root / 'Acme' / 'artwork v2.pdf', ['PROOF INFO', f'Replaces Proof ID: {old.id}', 'Label Size: 2 x 3.5 in'])
        c = self.new()[0]
        self.assertEqual((c.replaces, c.customer, c.item, c.classification, c.size), (old.id, 'Acme Foods', 'ZX-100', 'Non-UPC', '2 x 3.5 in'))
        fixture_publish(self.book, self.root, c, replacement=old, approval_confirmed=True)
        self.assertNotIn(old.id, [p.id for p in load_library(self.book).records])

    def test_unknown_replaces_id_is_flagged_not_used(self):
        text_pdf(self.root / 'Acme' / 'x.pdf', ['PROOF INFO', 'Replaces Proof ID: PF-FFFFFFFFFFFFFFFF', 'UPC / Item Number: QQ-1'])
        c = self.new()[0]
        self.assertEqual(c.replaces, '')
        self.assertIn('not an active proof', c.issue)


if __name__ == '__main__':
    unittest.main(verbosity=2)
