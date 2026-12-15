"""V2.22.1 fillable proof form regression tests; disposable data only."""
import shutil, tempfile, unittest
from pathlib import Path
from new_proof_scanner import scan, HERE, read_pdf
import proof_info

TEMPLATE = HERE.parent / 'templates' / 'Proof_Template.pdf'
FILLED = {'Proof ID': '12/15/2026', 'Customer': 'Acme Foods', 'Part Description': 'RFID shipping label',
          'UPC or Item Number': '0123-4567-8905', 'Label Size': '4" x 6"', 'PO': '45001', 'Inlay': 'M781',
          'Approved By': 'J. Smith', 'Approval Date': '12/10/2026', 'Item Type': 'UPC'}


def filled(path, values):
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=PdfReader(str(TEMPLATE)))
    w.update_page_form_field_values(w.pages[0], values, auto_regenerate=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('wb') as f:
        w.write(f)
    return path


class FieldTests(unittest.TestCase):
    def test_fields_map_to_review_values(self):
        v, src = proof_info.read('', {'Customer': 'Beta Co', 'UPC or Item Number': 'AB-77', 'Item Type': '/Non-UPC',
                                      'Label Size': '101.6 x 152.4 mm', 'Approval Date': '1/5/2027',
                                      'Approved By': 'Pat Lee', 'Replaces Proof ID': 'pf-1a2b3c4d5e6f7a8b'})
        self.assertEqual(src, 'form')
        self.assertEqual(v, {'customer': 'Beta Co', 'item': 'AB-77', 'classification': 'Non-UPC', 'size': '101.6 x 152.4 mm',
                             'approval_date': '2027-01-05', 'approval_reference': 'Signed proof, approved by Pat Lee',
                             'replaces': 'PF-1A2B3C4D5E6F7A8B'})

    def test_reference_wins_over_approved_by_and_blank_form_falls_back(self):
        v, _ = proof_info.read('', {'Approved By': 'Pat', 'Approval Reference': 'Ticket 42', 'Approval Date': '13/40/2026'})
        self.assertEqual(v, {'approval_reference': 'Ticket 42'})
        text = 'PROOF INFO\nCustomer: From Text'
        self.assertEqual(proof_info.read(text, {'Customer': None, 'Item Type': ' '}), ({'customer': 'From Text'}, 'text'))
        self.assertEqual(proof_info.read(text, {'Signature1': 'x'}), ({'customer': 'From Text'}, 'text'))


@unittest.skipUnless(TEMPLATE.is_file(), 'proof template not in this install')
class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'Proofs'; self.root.mkdir()
        self.book = Path(self.tmp.name) / 'Proof_Registry.xlsx'
        shutil.copy2(HERE / 'Proof_Registry_Optimized.xlsx', self.book)

    def test_blank_template_reads_nothing(self):
        text, fields = read_pdf(TEMPLATE)
        self.assertIn('Customer', fields)
        self.assertEqual(proof_info.read(text, fields), ({}, ''))

    def test_filled_template_prefills_new_proof(self):
        filled(self.root / 'Acme' / 'proof.pdf', FILLED)
        cache = {}
        for _ in range(2):  # second scan uses cached extraction
            c = next(c for c in scan(self.book, self.root, optimization=cache)[0] if c.status == 'New')
            self.assertEqual((c.customer, c.item, c.classification, c.size, c.description, c.approval_date, c.approval_reference, c.form),
                             ('Acme Foods', '012345678905', 'UPC', '4 x 6 in', 'RFID shipping label', '2026-12-10',
                              'Signed proof, approved by J. Smith', 'form'))
            self.assertTrue(c.issue.startswith('Proof form fields read.'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
