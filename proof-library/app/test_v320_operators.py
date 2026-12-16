"""V3.3.0: the browser app is easier for operators.

Static checks on app/web (the behaviour itself was checked in a browser; see WHAT_IS_NEW_V3_3.txt).
"""
import ipaddress, json, re, shutil, tempfile, unittest
from pathlib import Path
from bundled_runtime import bootstrap
bootstrap()

HERE = Path(__file__).resolve().parent
WEB = HERE / 'web'


class OperatorTabsTests(unittest.TestCase):
    def setUp(self):
        self.html = (WEB / 'index.html').read_text(encoding='utf-8')
        self.main = (WEB / 'js' / 'main.js').read_text(encoding='utf-8')

    def tab(self, name):
        m = re.search(r'<a class="ws-tab[^"]*" href="#%s" data-tab="%s"[^>]*>' % (name, name), self.html)
        self.assertIsNotNone(m, name)
        return m.group(0)

    def test_admin_tabs_start_hidden_behind_one_administrators_tab(self):
        for name in ('hold', 'new', 'customers', 'reports', 'admin'):
            self.assertIn(' hidden', self.tab(name))
        for name in ('find', 'build'):
            self.assertNotIn(' hidden', self.tab(name))
        self.assertIn('id="panel-admin"', self.html)

    def test_sign_in_and_out_switch_the_tabs(self):
        self.assertIn('function adminTabs(signed)', self.main)
        self.assertIn("then: tab", self.main)  # an admin link while signed out signs in, then goes there
        self.assertIn("adminTabs(false)", self.main)
        self.assertIn('admin-only', self.html)  # review chips and More filters only after sign-in


class ScanAndGoTests(unittest.TestCase):
    def setUp(self):
        self.find = (WEB / 'js' / 'find.js').read_text(encoding='utf-8')

    def test_one_match_opens_and_search_text_stays_selected(self):
        self.assertIn('d.total === 1', self.find)
        self.assertIn("$('#q').select()", self.find)
        self.assertIn("e.key === 'Escape'", self.find)

    def test_next_step_covers_every_tone(self):
        step = self.find[self.find.index('function nextStep'):self.find.index('function clearPick')]
        for words in ('success', 'danger', 'Approval not documented', 'Due within', 'Ask your lead'):
            self.assertIn(words, step)
        self.assertNotIn('innerHTML', self.find)


class AdminLoginTests(unittest.TestCase):
    """Brett, 2026-12-16: user Admin, password ADMIN1234 until Job Manager integration."""
    def test_temporary_login(self):
        from hosted_management import Management, password_record
        m = Management(None, None, temporary=True)
        self.assertTrue(m.login('ADMIN1234', 'Admin')); self.assertTrue(m.login('ADMIN1234', ' admin '))
        self.assertIsNone(m.login('ADMIN1234', 'Bob')); self.assertIsNone(m.login('admin1234', 'Admin'))

    def test_configured_password_when_temporary_is_off(self):
        from hosted_management import Management, password_record, access_settings
        m = Management(None, password_record('a long test password'), temporary=False)
        self.assertIsNone(m.login('ADMIN1234', 'Admin')); self.assertTrue(m.login('a long test password', 'Admin'))
        lo = ipaddress.IPv4Address('127.0.0.1')
        self.assertEqual(access_settings({'host_access': 'management'}, lo), 'management')  # temporary login needs no stored password
        with self.assertRaises(ValueError):
            access_settings({'host_access': 'management', 'temporary_admin_login': False}, lo)
        with self.assertRaises(ValueError):  # remote management still needs HTTPS
            access_settings({'host_access': 'management'}, ipaddress.IPv4Address('10.0.0.5'))


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from proof_lookup import load_library
        from new_proof_scanner import HERE as APP
        cls.lib = load_library(APP / 'Proof_Registry_Optimized.xlsx')

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def links(self, text):
        import job_links
        (self.root / job_links.FOLDER).mkdir(exist_ok=True)
        (self.root / job_links.FOLDER / job_links.FILE).write_text(text, encoding='utf-8')

    def search(self, **params):
        import workspace
        return workspace.search(self.lib, {k: [v] for k, v in params.items()}, root=self.root)

    def test_label_size_in_the_main_box(self):
        d = self.search(q='2.126x1.339')
        self.assertTrue(d['total'] >= 1)
        self.assertTrue(all(r['size'].replace(' ', '') in ('2.126×1.339', '2.126x1.339') for r in d['results']), d['results'][:3])
        self.assertEqual(self.search(q='2.126 x 1.339 in')['total'] >= 1, True)

    def test_job_numbers(self):
        self.links('Job Number,Proof ID,UPC / Item,Customer,Label Size\n10001,PF-87CC81B2C2E6CBFE,,,\n10002,,087818100634,,\n10003,,,AB&R,4 x 2\n')
        for q in ('10001', 'Job 10001', 'job #10001', ' JOB  10001 '):
            d = self.search(q=q)
            self.assertEqual([r['id'] for r in d['results']], ['PF-87CC81B2C2E6CBFE'], q)
            self.assertEqual(d['job'], {'number': '10001', 'linked': True})
        self.assertEqual(self.search(job='10002')['total'], 1)
        d = self.search(q='Job 10003')
        self.assertTrue(d['total'] >= 1 and all(r['customer'] == 'AB&R' and r['size'].replace('×', 'x') == '4.00 x 2.00' for r in d['results']))
        d = self.search(q='Job 999')
        self.assertEqual((d['total'], d['job']), (0, {'number': '999', 'linked': False}))
        self.assertIsNone(self.search(q='087818100634')['job'])  # plain searches are unchanged

    def test_job_manager_numbers(self):
        """Job Manager's job numbers look like JOB-0777 (V3.4.2)."""
        import job_links
        self.links('Job Number,UPC / Item\nJOB-0777,087818100634\n')
        for q in ('JOB-0777', 'job-0777', 'job 0777', 'Job #0777', 'Job: 0777', '0777'):
            self.assertEqual(job_links.job_key(q), '0777', q)
            d = self.search(q=q)
            self.assertEqual((d['total'], d['job']), (1, {'number': '0777', 'linked': True}), q)
        self.assertEqual(self.search(job='JOB-0777')['total'], 1)

    def test_no_links_file(self):
        self.assertEqual(self.search(q='Job 10001')['job'], {'number': '10001', 'linked': False})
        self.assertGreater(self.search(q='AB&R')['total'], 0)

    def test_api_job_for_job_manager(self):
        import workspace
        self.links('Job Number,UPC / Item\n77,087818100634\n')
        out = workspace.job(self.lib, self.root, '77')
        self.assertEqual(out['total'], 1); self.assertEqual(out['proofs'][0]['pdf'], '/pdf/PF-87CC81B2C2E6CBFE')


class BogleFontTests(unittest.TestCase):
    """Brett, 2026-12-16: Bogle in the label editor, on every PC and in the proof PDF snippet."""
    FILES = ('Regular', 'RegularItalic', 'Bold', 'BoldItalic', 'Black', 'BlackItalic')

    def test_fonts_bundled_and_offered(self):
        for f in self.FILES:
            data = (WEB / 'fonts' / f'Bogle-{f}.otf').read_bytes()
            self.assertEqual(data[:4], b'OTTO', f)
        html = (WEB / 'label-spec' / 'label_spec_builder.html').read_text(encoding='utf-8')
        self.assertEqual(html.count('@font-face{font-family:Bogle;'), 6)
        self.assertIn('"Bogle"]', html); self.assertIn('"Bogle Black"]', html)
        bridge = (WEB / 'label-spec' / 'label_spec_bridge.js').read_text(encoding='utf-8')
        self.assertIn('data:font/otf;base64', bridge)  # embedded in the PNG snippet for the proof PDF

    def test_host_serves_fonts_and_builder_may_load_them(self):
        import label_specs, web_host
        self.assertEqual(web_host.WEB_TYPES['.otf'], 'font/otf')
        self.assertIn("font-src 'self' data:", label_specs.builder_page()[1])

    def test_updater_may_install_fonts(self):
        src = (HERE.parent / 'updater' / 'updater.py').read_text(encoding='utf-8')
        self.assertIn("'.otf'", src)


class SupersedeOtherItemTests(unittest.TestCase):
    """V3.4.1 (Brett): a confirmed proof may supersede a proof for a slightly different item ("087958235302 LSC")."""
    def setUp(self):
        import test_v224_handoff as t
        self.t = t.ReleaseTests('test_new_item_goes_to_customer_folder'); self.t.setUp(); self.addCleanup(self.t.tmp.cleanup)

    def test_confirmed_supersede_publishes_with_the_new_item(self):
        import proof_handoff as ph
        from datetime import date
        from proof_lookup import load_library
        t = self.t; old = t.register(item='087958235302 LSC')
        v = t.values(**{'Replaces Proof ID': old.id, 'UPC or Item Number': '087958235302', 'Item Type': 'UPC'})
        with self.assertRaises(ph.ConfirmSupersede) as e:
            ph.submit(t.book, t.root, dict(v))
        self.assertEqual(e.exception.old.id, old.id)
        job, _ = ph.submit(t.book, t.root, dict(v), confirm_other=True, sender='10.0.0.7')
        self.assertEqual(job['replaces'], old.id); self.assertIn('087958235302 LSC', job['replaces_other_item'])
        self.assertEqual((job['item'], job['type'], job['customer']), ('087958235302', 'UPC', 'Acme Foods'))
        self.assertEqual(ph.public_status(job)['replaces_other_item'], job['replaces_other_item'])
        done = ph.release(t.book, t.root, job['id'], approval_date=date.today().isoformat(), confirmed=True)
        self.assertEqual(done['published']['replaced'], old.id)
        recs = {r.id: r for r in load_library(t.book).records}
        self.assertNotIn(old.id, recs)
        self.assertEqual((recs[job['id']].item, recs[job['id']].classification), ('087958235302', 'UPC'))
        self.assertEqual(len(list((t.root / '_Superseded_Proofs').rglob('*.pdf'))), 1)  # old PDF archived, not deleted

    def test_same_item_needs_no_confirmation(self):
        import proof_handoff as ph
        t = self.t; old = t.register()
        job, _ = ph.submit(t.book, t.root, t.values(**{'Replaces Proof ID': old.id}))
        self.assertEqual(job['replaces_other_item'], '')


if __name__ == '__main__':
    unittest.main()
