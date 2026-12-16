"""V2.24 Spec Builder handoff: proofs on hold, hidden from QA, published with one confirmation."""
import base64, io, json, shutil, tempfile, threading, unittest
from datetime import date, timedelta
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from bundled_runtime import bootstrap
bootstrap()
from pypdf import PdfReader
import proof_handoff as ph
import label_specs as ls
from new_proof_scanner import scan, HERE, load_library
from proof_lookup import sha256, map_path
from test_fixture_approval import fixture_publish
from dataclasses import replace
from pypdf import PdfWriter

TODAY = date.today().isoformat()


def fields_of(data):
    return {k: v.get('/V') for k, v in (PdfReader(io.BytesIO(data)).get_fields() or {}).items()}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'Proofs'; self.root.mkdir()
        self.book = Path(self.tmp.name) / 'Proof_Registry.xlsx'
        shutil.copy2(HERE / 'Proof_Registry_Optimized.xlsx', self.book)

    def register(self, rel='Acme Foods/label.pdf', item='ABC123X'):
        """An active proof to replace, made from the template so it carries printer settings."""
        p = self.root / rel; p.parent.mkdir(parents=True, exist_ok=True)
        pdf, _ = ls.fill_template({'Customer': 'Acme Foods', 'Font Type and Size': 'Arial 8 pt', 'Printer Speed': '4 ips',
                                   'Printer Darkness': '18', 'Rewind Orientation': 'Out, top first', 'Print': 'Thermal transfer'})
        p.write_bytes(pdf)
        c = next(c for c in scan(self.book, self.root)[0] if c.status == 'New')
        c = replace(c, customer='Acme Foods', item=item, size='4 x 6 in', classification='Non-UPC')
        fixture_publish(self.book, self.root, c, approval_confirmed=True)
        return next(r for r in load_library(self.book).records if r.id == c.id)

    def values(self, **extra):
        v = {'Customer': 'Acme Foods', 'Part Description': '16 oz jar', 'UPC or Item Number': 'ABC123X', 'Label Size': '4 x 6 in',
             'Item Type': 'Non-UPC', 'Inlay': 'M4E', 'Encoding Scheme': 'SGTIN-96', 'Production Notes': 'Wind out\n500 per roll'}
        v.update(extra)
        return v


class HoldTests(Base):
    def test_new_item_goes_on_hold_hidden_from_qa_and_monitor(self):
        job, pdf = ph.submit(self.book, self.root, self.values(), spec_name='spec_Acme.json')
        pid = job['id']
        self.assertRegex(pid, r'^PF-[0-9A-F]{16}$')
        self.assertEqual(job['status'], ph.HOLDING)
        f = fields_of(pdf)
        self.assertEqual(f['Proof ID'], pid)  # the Proof ID is printed on the proof
        self.assertEqual(f['Production Notes'], 'Wind out\n500 per roll')
        self.assertIn('Font Type and Size', job['missing'])
        self.assertTrue((self.root / ph.FOLDER / pid / ph.PROOF).is_file())
        # Not visible to the monitor, the cleanup or QA (registry unchanged)
        self.assertEqual(scan(self.book, self.root)[0], [])
        self.assertFalse(any(r.id == pid for r in load_library(self.book).records))
        status = ph.public_status(ph.get(self.root, pid))
        self.assertNotIn('fields', status); self.assertNotIn('spec_name', status)
        self.assertEqual(status['status_text'], ph.STATUS_TEXT[ph.HOLDING])

    def test_core_fields_and_bad_values_are_refused(self):
        for bad in ({'Customer': ''}, {'Item Type': 'Maybe'}, {'Item Type': 'UPC', 'UPC or Item Number': '12AB'},
                    {'Label Size': ''}, {'Customer': 'Acme PF-0123456789ABCDEF'}):
            with self.assertRaises(ValueError, msg=bad):
                ph.submit(self.book, self.root, self.values(**bad))
        self.assertFalse((self.root / ph.FOLDER).exists())

    def test_resend_keeps_proof_id_and_versions(self):
        job, _ = ph.submit(self.book, self.root, self.values())
        again, pdf = ph.submit(self.book, self.root, self.values(**{'Part Description': '24 oz jar'}), job_id=job['id'])
        self.assertEqual(again['id'], job['id'])
        self.assertEqual(again['version'], 2)
        self.assertEqual(fields_of(pdf)['Part Description'], '24 oz jar')
        self.assertEqual(len(list((self.root / ph.FOLDER / job['id'] / ph.VERSIONS).iterdir())), 1)
        ph.cancel(self.root, job['id'], 'customer changed the layout')
        third, _ = ph.submit(self.book, self.root, self.values(), job_id=job['id'])
        self.assertNotEqual(third['id'], job['id'])  # cancelled jobs are never reused
        self.assertTrue((self.root / ph.FOLDER / job['id'] / ph.PROOF).is_file())  # nothing deleted

    def test_replaces_is_checked_against_the_library(self):
        old = self.register()
        with self.assertRaisesRegex(ValueError, 'not an active proof'):
            ph.submit(self.book, self.root, self.values(**{'Replaces Proof ID': 'PF-0000000000000000'}))
        with self.assertRaisesRegex(ph.ConfirmSupersede, 'is for item ABC123X'):  # V3.4.1: refused unless confirmed
            ph.submit(self.book, self.root, self.values(**{'Replaces Proof ID': old.id, 'UPC or Item Number': 'OTHER1'}))
        job, pdf = ph.submit(self.book, self.root, self.values(**{'Replaces Proof ID': old.id.lower(), 'Customer': 'ACME foods'}))
        self.assertEqual(job['replaces'], old.id)
        self.assertEqual(job['customer'], 'Acme Foods')  # the library's spelling
        self.assertEqual(fields_of(pdf)['Replaces Proof ID'], old.id)

    def test_builder_lookups(self):
        old = self.register()
        lib = load_library(self.book)
        hits = ph.library_matches(lib, item='abc123x')
        self.assertEqual([h['id'] for h in hits], [old.id])
        self.assertEqual(ph.library_matches(lib), [])
        d = ph.record_details(lib, self.root, old.id)
        self.assertEqual(d['settings']['Printer Darkness'], '18')
        self.assertEqual(d['settings']['Font Type and Size'], 'Arial 8 pt')
        with self.assertRaises(LookupError):
            ph.record_details(lib, self.root, 'PF-0000000000000000')


class ReleaseTests(Base):
    def test_approve_publishes_and_replaces_old_proof(self):
        old = self.register()
        old_pdf = map_path(old.path, self.root)
        job, _ = ph.submit(self.book, self.root, self.values(**{'Replaces Proof ID': old.id}))
        pid = job['id']
        with self.assertRaisesRegex(ValueError, 'Confirm'):
            ph.release(self.book, self.root, pid, approval_date=TODAY, approval_reference='Email 12/15', confirmed=False)
        with self.assertRaises(ValueError):  # approval cannot come before the proof was made
            ph.release(self.book, self.root, pid, approval_date=(date.today() - timedelta(days=3)).isoformat(),
                       approval_reference='Email', confirmed=True)
        done = ph.release(self.book, self.root, pid, approval_date=TODAY, approved_by='J. Smith', confirmed=True)
        self.assertEqual(done['status'], ph.PUBLISHED)
        self.assertEqual(done['published']['replaced'], old.id)
        lib = load_library(self.book)
        ids = [r.id for r in lib.records]
        self.assertIn(pid, ids); self.assertNotIn(old.id, ids)
        new = next(r for r in lib.records if r.id == pid)
        self.assertEqual((new.customer, new.item, new.classification), ('Acme Foods', 'ABC123X', 'Non-UPC'))
        published = map_path(new.path, self.root)
        self.assertEqual(published.parent, old_pdf.parent)  # same customer folder
        self.assertIn(pid, published.name)
        f = fields_of(published.read_bytes())
        self.assertNotIn('Approval Reference', f)  # V2.24.1: only the approval date is kept
        self.assertEqual(f['Approval Date'], date.today().strftime('%m/%d/%Y'))
        self.assertEqual(f['Approved By'], 'J. Smith')
        self.assertFalse(old_pdf.exists())
        self.assertEqual(len(list((self.root / '_Superseded_Proofs').rglob('*.pdf'))), 1)  # archived, not deleted
        self.assertEqual(scan(self.book, self.root)[0], [])  # nothing left over for the monitor
        with self.assertRaisesRegex(ValueError, 'not on hold'):
            ph.release(self.book, self.root, pid, approval_date=TODAY, approval_reference='x', confirmed=True)

    def test_new_item_goes_to_customer_folder(self):
        job, _ = ph.submit(self.book, self.root, self.values(**{'Customer': 'Beta Labs', 'UPC or Item Number': 'B-1'}))
        ph.release(self.book, self.root, job['id'], approval_date=TODAY, approval_reference='Ticket 42', confirmed=True)
        rec = next(r for r in load_library(self.book).records if r.id == job['id'])
        self.assertEqual(map_path(rec.path, self.root).parent.name, 'Beta Labs')

    def test_replaced_elsewhere_first_is_refused_and_leaves_nothing_behind(self):
        old = self.register()
        job, _ = ph.submit(self.book, self.root, self.values(**{'Replaces Proof ID': old.id}))
        other, _ = ph.submit(self.book, self.root, self.values(**{'Replaces Proof ID': old.id}))
        ph.release(self.book, self.root, other['id'], approval_date=TODAY, approval_reference='x', confirmed=True)
        with self.assertRaisesRegex(ValueError, 'no longer an active proof'):
            ph.release(self.book, self.root, job['id'], approval_date=TODAY, approval_reference='x', confirmed=True)
        self.assertEqual(ph.get(self.root, job['id'])['status'], ph.HOLDING)
        self.assertEqual(scan(self.book, self.root)[0], [])

    def test_failed_publish_removes_its_copy(self):
        job, _ = ph.submit(self.book, self.root, self.values())
        lock = self.book.with_name(self.book.name + '.publish.lock'); lock.write_text('busy')
        with self.assertRaises(PermissionError):
            ph.release(self.book, self.root, job['id'], approval_date=TODAY, approval_reference='x', confirmed=True)
        lock.unlink()
        self.assertEqual(list(self.root.rglob('Acme Foods - *.pdf')), [])
        self.assertEqual(ph.get(self.root, job['id'])['status'], ph.HOLDING)

    def test_signed_copy_must_be_this_proof(self):
        job, pdf = ph.submit(self.book, self.root, self.values())
        other, other_pdf = ph.submit(self.book, self.root, self.values(**{'UPC or Item Number': 'X-2'}))
        with self.assertRaisesRegex(ValueError, 'not ' + job['id']):
            ph.release(self.book, self.root, job['id'], approval_date=TODAY, approval_reference='x', confirmed=True, signed_pdf=other_pdf)
        done = ph.release(self.book, self.root, job['id'], approval_date=TODAY, approval_reference='Signed', confirmed=True, signed_pdf=pdf)
        self.assertTrue(done['published']['signed_copy'])

    def test_monitor_keeps_printed_proof_id(self):
        """A builder proof dropped straight into a customer folder keeps the Proof ID printed on it."""
        pdf, _ = ls.fill_template(self.values(), proof_id='PF-00000000000000AB')
        p = self.root / 'Acme Foods' / 'new label.pdf'; p.parent.mkdir(); p.write_bytes(pdf)
        rows = scan(self.book, self.root)[0]
        self.assertEqual([(c.status, c.id) for c in rows], [('New', 'PF-00000000000000AB')])


class HostTests(Base):
    def setUp(self):
        super().setUp()
        from web_host import Server, RegistryCache
        self.server = Server(('127.0.0.1', 0), RegistryCache(self.book, self.root), [])
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.url = 'http://127.0.0.1:' + str(self.server.server_port)
        self.addCleanup(lambda: (self.server.shutdown(), self.server.server_close(), self.thread.join(3)))

    def call(self, path, method='GET', body=None, origin=True):
        headers = {'Origin': self.url} if origin else {}
        if body is not None:
            headers['Content-Type'] = 'application/json'
        try:
            with urlopen(Request(self.url + path, data=body, method=method, headers=headers), timeout=30) as r:
                return r.status, r.read()
        except HTTPError as e:
            with e:
                return e.code, e.read()

    def test_send_status_and_lookup(self):
        old = self.register()
        self.server.cache.invalidate()
        self.assertTrue(json.loads(self.call('/label-spec/proof-template.json')[1])['handoff'])
        status, body = self.call('/label-spec/api/library?item=ABC123X')
        self.assertEqual(json.loads(body)['proofs'][0]['id'], old.id)
        status, body = self.call('/label-spec/api/library/' + old.id)
        self.assertEqual(json.loads(body)['settings']['Printer Speed'], '4 ips')
        payload = json.dumps({'fields': self.values(**{'Replaces Proof ID': old.id, 'Proof ID': 'PF-FFFFFFFFFFFFFFFF'}),
                              'spec_name': 'spec_Acme.json'}).encode()
        self.assertEqual(self.call('/label-spec/api/jobs', 'POST', payload, origin=False)[0], 403)
        status, body = self.call('/label-spec/api/jobs', 'POST', payload)
        self.assertEqual(status, 200, body)
        j = json.loads(body)
        pid = j['job']['id']
        self.assertNotEqual(pid, 'PF-FFFFFFFFFFFFFFFF')  # the builder cannot choose the Proof ID
        self.assertEqual(fields_of(base64.b64decode(j['pdf']))['Proof ID'], pid)
        status, body = self.call('/label-spec/api/jobs/' + pid)
        self.assertEqual(json.loads(body)['status'], ph.HOLDING)
        # QA cannot reach the held proof
        self.assertEqual(self.call('/pdf/' + pid)[0], 404)
        self.assertEqual(self.call('/proof/' + pid)[0], 404)
        self.assertNotIn(pid.encode(), self.call('/?q=ABC123X')[1])
        bad = json.dumps({'fields': self.values(**{'Customer': ''})}).encode()
        self.assertEqual(self.call('/label-spec/api/jobs', 'POST', bad)[0], 400)

    def test_turned_off(self):
        self.server.proof_handoff = False
        self.assertEqual(self.call('/label-spec/api/jobs', 'POST', json.dumps({'fields': self.values()}).encode())[0], 404)
        self.assertEqual(self.call('/label-spec/api/library?item=x')[0], 404)
        self.assertFalse((self.root / ph.FOLDER).exists())


class ManagementTests(Base):
    def test_holding_page_and_release(self):
        from hosted_management import Management, holding_page
        from web_host import RegistryCache
        m = Management(RegistryCache(self.book, self.root), {'salt': '0' * 32, 'digest': '0' * 64})
        session = {'csrf': 'token'}
        self.assertIn('No proofs on hold', holding_page(m, session))
        job, _ = ph.submit(self.book, self.root, self.values(), spec_name='spec_Acme.json')
        page = holding_page(m, session)
        self.assertIn(job['id'], page); self.assertIn('Approve and publish', page); self.assertIn('open=spec_Acme.json', page)
        self.assertNotIn('approval_reference', holding_page(m, session))
        done, _ = m.release(job['id'], approval_date=TODAY, confirmed=True)
        self.assertEqual(done['status'], ph.PUBLISHED)
        self.assertIn('Recently published', holding_page(m, session))


class DesktopTests(Base):
    def test_hold_window_lists_proofs(self):
        try:
            import tkinter as tk
            win = tk.Tk()
        except Exception as e:
            self.skipTest(f'no display: {e}')
        try:
            win.withdraw()
            job, _ = ph.submit(self.book, self.root, self.values())
            import handoff_gui
            w = handoff_gui.desktop(win, self.book, self.root)
            tree = next(c for c in w.winfo_children()[0].winfo_children() if c.winfo_class() == 'Treeview')
            self.assertEqual(list(tree.get_children()), [job['id']])
            w.destroy()
        finally:
            win.destroy()
        self.assertIn("'Proofs on hold'", (HERE / 'new_proof_scanner.py').read_text(encoding='utf-8'))


class BridgeTests(unittest.TestCase):
    def test_bridge_sends_to_library(self):
        js = ls.BRIDGE.read_text(encoding='utf-8')
        for needle in ('/label-spec/api/jobs', '/label-spec/api/library', 'Send to Proof Library', 'Replaces Proof ID',
                       'Production Notes', 'Font Type and Size', 'Rewind Orientation'):
            self.assertIn(needle, js)

    def test_template_has_new_fields(self):
        names = set(PdfReader(str(ls.TEMPLATE)).get_fields())
        self.assertTrue({'Production Notes', 'Replaces Proof ID', 'Proof ID'} <= names)
        self.assertFalse(set(ls.TEMPLATE_FIELDS) - names)


if __name__ == '__main__':
    unittest.main()
