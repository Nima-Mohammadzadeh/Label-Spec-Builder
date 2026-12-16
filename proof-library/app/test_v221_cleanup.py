"""V2.21 auto-match and duplicate cleanup regression tests; disposable data only."""
from test_fixture_approval import fixture_publish
import os, shutil, tempfile, unittest
from dataclasses import replace
from pathlib import Path
from new_proof_scanner import scan, HERE, sha256, load_library, replacement_matches
from pypdf import PdfWriter
import proof_cleanup


class CleanupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'Proofs'; self.root.mkdir()
        self.book = Path(self.tmp.name) / 'Proof_Registry.xlsx'
        shutil.copy2(HERE / 'Proof_Registry_Optimized.xlsx', self.book)

    def pdf(self, rel, w=612):
        p = self.root / rel; p.parent.mkdir(parents=True, exist_ok=True)
        wr = PdfWriter(); wr.add_blank_page(width=w, height=792); wr.write(p); return p

    def check(self):
        return scan(self.book, self.root)[0]

    def register(self, rel, item='ABC123X', w=612):
        self.pdf(rel, w)
        c = next(c for c in self.check() if c.status == 'New')
        c = replace(c, item=item, size='4 x 6 in', classification='Non-UPC')
        fixture_publish(self.book, self.root, c, approval_confirmed=True)
        lib = load_library(self.book)
        return lib.records[-1], next(self.root.joinpath(rel).parent.glob(f'*{c.id}*.pdf'))

    def test_copy_of_registered_proof_moves_and_restores(self):
        rec, registered = self.register('Acme/label.pdf')
        copy = self.root / 'Acme' / 'old stuff' / 'label - Copy.pdf'; copy.parent.mkdir()
        shutil.copy2(registered, copy)
        rows = self.check()
        self.assertEqual([c.status for c in rows], ['Known copy'])
        moved, skipped = proof_cleanup.run(self.book, self.root, rows)
        self.assertEqual((len(moved), skipped), (1, []))
        self.assertFalse(copy.exists()); self.assertTrue(registered.exists())
        dest = moved[0][1]
        self.assertTrue(dest.is_relative_to(self.root / '_Cleanup'))
        self.assertEqual(sha256(dest), rec.sha.lower())
        self.assertEqual(self.check(), [])  # cleaned copies are no longer listed
        batch = proof_cleanup.batches(self.root)[0]
        self.assertIn('Copy of the current registered proof', (batch / 'cleanup_log.csv').read_text())
        restored, skipped = proof_cleanup.restore(batch)
        self.assertEqual((restored, skipped), ([str(copy)], []))
        self.assertEqual(sha256(copy), rec.sha.lower())

    def test_only_copy_is_never_moved(self):
        rec, registered = self.register('Acme/label.pdf')
        moved_away = self.root / 'Elsewhere' / 'label.pdf'; moved_away.parent.mkdir()
        registered.rename(moved_away)  # registered path missing: this is the only copy
        rows = self.check()
        self.assertEqual([c.status for c in rows], ['Known copy'])
        self.assertEqual(proof_cleanup.plan(self.book, self.root, rows), [])
        self.assertTrue(moved_away.exists())

    def test_identical_new_files_same_folder_keep_one(self):
        a = self.pdf('Acme/new label.pdf')
        b = self.root / 'Acme' / 'new label - Copy.pdf'; shutil.copy2(a, b)
        rows = self.check()
        self.assertTrue(all(c.status == 'Conflict' for c in rows))
        moved, _ = proof_cleanup.run(self.book, self.root, rows)
        self.assertEqual([m[0].path for m in moved], [str(b)])
        self.assertTrue(a.exists())
        self.assertEqual([c.status for c in self.check()], ['New'])

    def test_identical_new_files_different_customers_left_for_review(self):
        a = self.pdf('Acme/new.pdf'); b = self.root / 'Beta' / 'new.pdf'; b.parent.mkdir(); shutil.copy2(a, b)
        self.assertEqual(proof_cleanup.plan(self.book, self.root, self.check()), [])

    def test_changed_file_and_publish_lock_skip(self):
        rec, registered = self.register('Acme/label.pdf')
        copy = self.root / 'Acme' / 'dup.pdf'; shutil.copy2(registered, copy)
        items = proof_cleanup.plan(self.book, self.root, self.check())
        lock = self.book.with_name(self.book.name + '.publish.lock'); lock.touch()
        moved, skipped = proof_cleanup.apply(self.book, self.root, items)
        self.assertEqual(moved, []); self.assertIn('Publishing is in progress', skipped[0])
        lock.unlink()
        copy.write_bytes(copy.read_bytes() + b'\n%changed')
        moved, skipped = proof_cleanup.apply(self.book, self.root, items)
        self.assertEqual(moved, []); self.assertIn('changed since the scan', skipped[0])
        self.assertTrue(copy.exists())

    def test_new_version_recognised_and_replaces_in_one_step(self):
        rec, registered = self.register('Acme/first.pdf', item='ABC123X')
        new = self.pdf('Acme/ABC123X rev 2.pdf', w=700)
        c = next(c for c in self.check() if c.status == 'New')
        self.assertEqual(c.replaces, rec.id)
        self.assertEqual((c.customer, c.item, c.size, c.classification), (rec.customer, rec.item, rec.size, rec.classification))
        self.assertIn('Updated version of', c.issue)
        lib = load_library(self.book)
        self.assertEqual([p.id for p in replacement_matches(lib, c)], [rec.id])
        fixture_publish(self.book, self.root, c, replacement=rec, approval_confirmed=True)
        after = load_library(self.book)
        self.assertNotIn(rec.id, [p.id for p in after.records])
        self.assertFalse(registered.exists())  # old PDF archived, not left for operators
        self.assertTrue(any((self.root / '_Superseded_Proofs').rglob('*.pdf')))
        self.assertEqual(self.check(), [])

    def test_no_guess_when_ambiguous_or_unrelated(self):
        self.register('Acme/one.pdf', item='ABC123X')
        self.register('Acme/two.pdf', item='ZZZ999Y', w=650)
        self.pdf('Acme/unrelated artwork.pdf', w=720)
        self.pdf('Acme/ABC123X and ZZZ999Y combo.pdf', w=730)
        rows = [c for c in self.check() if c.status == 'New']
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(c.replaces == '' for c in rows))


if __name__ == '__main__':
    unittest.main(verbosity=2)
