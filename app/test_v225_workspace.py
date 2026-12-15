"""V2.25 one-page workspace: same read-only rules as QA search, admin panels only with management."""
import json, shutil, tempfile, threading, unittest
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from bundled_runtime import bootstrap
bootstrap()
import workspace as ws
import proof_handoff as ph
from new_proof_scanner import HERE, load_library
from registry_source import approved


def FIELDS(item='X1'):
    return {'Customer': 'Acme Foods', 'Part Description': 'Test label', 'UPC or Item Number': item, 'Label Size': '4 x 6 in', 'Item Type': 'Non-UPC'}


class WorkspaceHost(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'Proofs'; self.root.mkdir()
        self.book = Path(self.tmp.name) / 'Proof_Registry.xlsx'
        shutil.copy2(HERE / 'Proof_Registry_Optimized.xlsx', self.book)
        from web_host import Server, RegistryCache
        self.server = Server(('127.0.0.1', 0), RegistryCache(self.book, self.root), [])
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.url = 'http://127.0.0.1:' + str(self.server.server_port)
        self.addCleanup(lambda: (self.server.shutdown(), self.server.server_close(), self.thread.join(3)))

    def call(self, path, method='GET'):
        try:
            with urlopen(Request(self.url + path, method=method), timeout=30) as r:
                return r.status, r.read(), r.headers
        except HTTPError as e:
            with e:
                return e.code, e.read(), e.headers

    def test_home_is_one_page_workspace(self):
        status, body, headers = self.call('/')
        self.assertEqual(status, 200)
        self.assertIn(b'data-tab="find"', body); self.assertIn(b'data-tab="build"', body)
        self.assertIn(b'/workspace.js', body)
        # Read-only host: no administrator panels at all
        for tab in (b'data-tab="hold"', b'data-tab="new"', b'data-tab="customers"', b'/manage'):
            self.assertNotIn(tab, body)
        self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        self.assertIn("frame-src 'self'", headers['Content-Security-Policy'])
        for path in ('/workspace.js', '/workspace.css', '/embed.js'):
            self.assertEqual(self.call(path)[0], 200)
        # Old QA bookmarks with a search still work, and the classic page has its own address
        self.assertIn(b'808 reviewed proofs', self.call('/search')[1])
        self.assertIn(b'reviewed proofs', self.call('/?q=000123456789')[1])
        self.server.home = 'classic'
        self.assertIn(b'808 reviewed proofs', self.call('/')[1])

    def test_search_api_matches_qa_rules(self):
        lib = load_library(self.book)
        data = json.loads(self.call('/api/search')[1])
        self.assertEqual(data['reviewed'], sum(1 for p in lib.records if approved(p)))
        self.assertEqual(data['all'], len(lib.records))
        self.assertEqual(len(data['results']), 50)
        p = next(p for p in lib.records if approved(p) and p.item)
        found = json.loads(self.call('/api/search?q=' + quote(p.item))[1])
        self.assertIn(p.id, [r['id'] for r in found['results']])
        details = json.loads(self.call('/api/proof/' + p.id)[1])
        self.assertEqual(details['pdf'], '/pdf/' + p.id)
        self.assertTrue(details['builder'].startswith('/label-spec#'))
        self.assertEqual(self.call('/api/proof/not-an-id')[0], 404)
        # Read-only: nothing on the API changes anything
        self.assertEqual(self.call('/api/search', 'POST')[0], 405)
        self.assertEqual(self.call('/manage/api/summary')[0], 404)  # management is off on this host

    def test_held_proofs_stay_hidden(self):
        job, _ = ph.submit(self.book, self.root, FIELDS(item='HOLD123'))
        self.server.cache.invalidate()
        found = json.loads(self.call('/api/search?q=HOLD123')[1])
        self.assertEqual(found['results'], [])
        self.assertEqual(self.call('/api/proof/' + job['id'])[0], 404)

    def test_pages_can_sit_in_workspace_panels(self):
        _, _, headers = self.call('/search')
        self.assertEqual(headers['X-Frame-Options'], 'SAMEORIGIN')
        self.assertIn("frame-ancestors 'self'", headers['Content-Security-Policy'])
        self.assertIn(b'/embed.js', self.call('/search')[1])


class AdminTabs(unittest.TestCase):
    def test_management_host_shows_admin_panels(self):
        page = ws.page_html(management=True)
        for k in ('hold', 'new', 'customers', 'reports'):
            self.assertIn(f'data-tab="{k}"', page)
        self.assertIn('data-src="/manage/holding"', page)
        self.assertIn('/manage/age-report.csv', page)

    def test_summary_counts(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / 'Proofs'; root.mkdir(); book = Path(tmp.name) / 'Proof_Registry.xlsx'
        shutil.copy2(HERE / 'Proof_Registry_Optimized.xlsx', book)
        from hosted_management import Management
        from web_host import RegistryCache
        m = Management(RegistryCache(book, root), {'salt': '0' * 32, 'digest': '0' * 64})
        s = ws.summary(m)
        self.assertEqual(s['holds'], 0); self.assertEqual(s['pending'], 0); self.assertIsInstance(s['followups'], int)
        ph.submit(book, root, FIELDS())
        self.assertEqual(ws.summary(m)['holds'], 1)


if __name__ == '__main__':
    unittest.main()
