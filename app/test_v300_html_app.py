"""V3.0 single HTML app: static files from app/web plus the JSON management API.

The API must keep every rule of the classic management pages: sign-in, same origin,
CSRF token, approval date and explicit confirmation, a fresh review before publishing,
held proofs never visible to QA, and nothing reachable outside app/web.
"""
import json, shutil, tempfile, threading, unittest
from datetime import date
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from bundled_runtime import bootstrap
bootstrap()
import label_specs as ls
import proof_handoff as ph
from new_proof_scanner import HERE, load_library

PASSWORD = 'test password 1234'


def FIELDS(item='ABC123X'):
    return {'Customer': 'Acme Foods', 'Part Description': '16 oz jar', 'UPC or Item Number': item, 'Label Size': '4 x 6 in',
            'Item Type': 'Non-UPC', 'Inlay': 'M4E', 'Encoding Scheme': 'SGTIN-96'}


class Base(unittest.TestCase):
    management = True

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'Proofs'; self.root.mkdir()
        self.book = Path(self.tmp.name) / 'Proof_Registry.xlsx'
        shutil.copy2(HERE / 'Proof_Registry_Optimized.xlsx', self.book)
        from web_host import Server, RegistryCache
        from hosted_management import Management, password_record
        cache = RegistryCache(self.book, self.root)
        self.m = Management(cache, password_record(PASSWORD)) if self.management else None
        self.server = Server(('127.0.0.1', 0), cache, [], self.m)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.host = '127.0.0.1:' + str(self.server.server_port); self.url = 'http://' + self.host
        self.cookie = ''; self.csrf = ''
        self.addCleanup(lambda: (self.server.shutdown(), self.server.server_close(), self.thread.join(3)))

    def call(self, path, body=None, headers=None, raw=None):
        h = {'Host': self.host}
        if self.cookie: h['Cookie'] = self.cookie
        data = None
        if body is not None or raw is not None:
            data = raw if raw is not None else json.dumps(body).encode()
            h.update({'Content-Type': 'application/json', 'Origin': self.url, 'X-CSRF-Token': self.csrf})
        h.update(headers or {})
        try:
            with urlopen(Request(self.url + path, data=data, headers=h, method='POST' if data is not None else 'GET'), timeout=60) as r:
                return r.status, r.read(), r.headers
        except HTTPError as e:
            with e:
                return e.code, e.read(), e.headers

    def js(self, path, body=None, **kw):
        status, data, headers = self.call(path, body, **kw)
        return status, json.loads(data or b'{}'), headers

    def login(self):
        status, data, headers = self.js('/manage/api/login', {'password': PASSWORD})
        self.assertEqual(status, 200)
        self.cookie = headers['Set-Cookie'].split(';', 1)[0]; self.csrf = data['csrf']


class StaticApp(Base):
    management = False

    def test_home_is_the_static_app(self):
        status, body, headers = self.call('/')
        self.assertEqual(status, 200)
        self.assertEqual(body, (HERE / 'web' / 'index.html').read_bytes())
        self.assertIn("script-src 'self'", headers['Content-Security-Policy'])
        for path, kind in (('/web/js/main.js', 'javascript'), ('/web/css/app.css', 'css'), ('/web/js/core.js', 'javascript')):
            status, _, headers = self.call(path)
            self.assertEqual(status, 200, path); self.assertIn(kind, headers['Content-Type'])

    def test_only_files_inside_web_folder(self):
        for path in ('/web/', '/web/js', '/web/../web_host.py', '/web/%2e%2e/web_host.py', '/web/js/%2e%2e/%2e%2e/version.py',
                     '/web/%5c..%5cweb_host.py', '/web/.hidden.js', '/web/js/../../Host_Configuration.json', '/web/README.txt'):
            self.assertEqual(self.call(path)[0], 404, path)

    def test_info_says_read_only(self):
        import version
        status, info, _ = self.js('/api/info')
        self.assertEqual(status, 200)
        self.assertEqual(info['version'], version.VERSION); self.assertFalse(info['management'])
        self.assertEqual(self.call('/manage/api/queue')[0], 404)
        self.assertEqual(self.call('/manage/api/login', {'password': PASSWORD})[0], 405)

    def test_label_spec_builder_moved_into_web(self):
        self.assertTrue(ls.BUILDER.is_file()); self.assertEqual(ls.BUILDER.parent, HERE / 'web' / 'label-spec')
        self.assertEqual(self.call('/label-spec')[0], 200)
        self.assertEqual(self.call('/label_spec_bridge.js')[0], 200)


class ManagementApi(Base):
    def test_sign_in_rules(self):
        self.assertEqual(self.js('/manage/api/session')[0], 401)
        self.assertEqual(self.js('/manage/api/login', {'password': 'wrong password!!'})[0], 401)
        self.login()
        status, s, _ = self.js('/manage/api/session')
        self.assertEqual(status, 200); self.assertEqual(s['csrf'], self.csrf)
        # Wrong CSRF token, wrong origin, or a form post are all refused
        self.assertEqual(self.call('/manage/api/scan', {}, headers={'X-CSRF-Token': 'nope'})[0], 403)
        self.assertEqual(self.call('/manage/api/scan', {}, headers={'Origin': 'http://evil.example'})[0], 403)
        self.assertEqual(self.call('/manage/api/scan', raw=b'a=1', headers={'Content-Type': 'application/x-www-form-urlencoded'})[0], 400)
        self.assertEqual(self.js('/manage/api/scan', {})[0], 200)
        self.assertEqual(self.js('/manage/api/logout', {})[0], 200)
        self.assertEqual(self.js('/manage/api/queue')[0], 401)

    def test_new_pdf_review_and_publish(self):
        pdf, _ = ls.fill_template({'Customer': 'Demo Customer', 'UPC or Item Number': '012345678905', 'Label Size': '4 x 6 in', 'Item Type': 'UPC'})
        (self.root / 'Demo Customer').mkdir(); (self.root / 'Demo Customer' / 'new.pdf').write_bytes(pdf)
        self.m.refresh(); self.login()
        status, q, _ = self.js('/manage/api/queue')
        self.assertEqual(status, 200); self.assertEqual(q['waiting'], 1)
        token = q['pending'][0]['token']
        status, c, _ = self.js('/manage/api/candidate?t=' + token)
        self.assertEqual(status, 200); self.assertEqual(c['fields']['item'], '012345678905')
        self.assertEqual(self.call(c['pdf'])[0], 200)
        fields = dict(token=token, customer='Demo Customer', item='012345678905', size='4 x 6 in', classification='UPC', description='')
        self.assertEqual(self.js('/manage/api/preview', dict(fields, item='12'))[0], 400)  # UPC needs 8-14 digits
        status, plan, _ = self.js('/manage/api/preview', fields)
        self.assertEqual(status, 200); self.assertEqual(plan['matches'], [])
        today = date.today().isoformat()
        # No tick: refused, but a fresh plan token lets the user retry without starting over
        status, err, _ = self.js('/manage/api/publish', {'plan': plan['plan'], 'choice': 'keep', 'approval_date': today})
        self.assertEqual(status, 400); self.assertIn('plan', err)
        before = len(load_library(self.book).records)
        status, done, _ = self.js('/manage/api/publish', {'plan': err['plan'], 'choice': 'keep', 'approval_date': today, 'artwork_confirmed': True})
        self.assertEqual(status, 200, done); self.assertIn('Published', done['message'])
        self.assertEqual(len(load_library(self.book).records), before + 1)
        # The plan token is single use
        self.assertEqual(self.js('/manage/api/publish', {'plan': err['plan'], 'choice': 'keep', 'approval_date': today, 'artwork_confirmed': True})[0], 409)

    def test_proofs_on_hold(self):
        job, _ = ph.submit(self.book, self.root, FIELDS())
        self.login()
        status, h, _ = self.js('/manage/api/holds')
        self.assertEqual(status, 200); self.assertEqual([j['id'] for j in h['held']], [job['id']])
        self.assertEqual(self.call(h['held'][0]['pdf'])[0], 200)
        today = date.today().isoformat()
        self.assertEqual(self.js('/manage/api/holds/release', {'id': job['id'], 'approval_date': today})[0], 400)  # no tick
        status, r, _ = self.js('/manage/api/holds/release', {'id': job['id'], 'approval_date': today, 'confirmed': True})
        self.assertEqual(status, 200, r); self.assertIn('Published ' + job['id'], r['message'])
        self.assertIn(job['id'], [p.id for p in load_library(self.book).records])
        status, h, _ = self.js('/manage/api/holds')
        self.assertEqual(h['held'], []); self.assertEqual(h['done'][0]['id'], job['id'])

    def test_cancel_hold(self):
        job, _ = ph.submit(self.book, self.root, FIELDS('XYZ1'))
        self.login()
        status, r, _ = self.js('/manage/api/holds/cancel', {'id': job['id'], 'reason': 'customer changed layout'})
        self.assertEqual(status, 200); self.assertEqual(self.js('/manage/api/holds')[1]['held'], [])

    def test_followups(self):
        self.login()
        status, d, _ = self.js('/manage/api/followups?scope=renewal')
        self.assertEqual(status, 200); self.assertGreater(d['total'], 0); self.assertEqual(d['scope'], 'renewal')
        row = d['rows'][0]
        status, r, _ = self.js('/manage/api/followups/save', {'revision': d['revision'], 'key': row['key'], 'status': 'Proof requested',
                                                               'owner': 'Brett', 'next_date': '', 'note': 'emailed'})
        self.assertEqual(status, 200, r)
        d2 = self.js('/manage/api/followups?scope=all&selected=' + row['key'])[1]
        self.assertEqual(d2['selected']['status'], 'Proof requested'); self.assertEqual(d2['selected']['owner'], 'Brett')
        # A stale revision is refused (someone else saved first)
        self.assertEqual(self.js('/manage/api/followups/save', {'revision': d['revision'], 'key': row['key'], 'status': 'To do'})[0], 409)
        status, r, _ = self.js('/manage/api/followups/item', {'revision': d2['revision'], 'customer': 'New Co', 'item': 'N-1', 'size': '2 x 1 in'})
        self.assertEqual(status, 200, r)
        d3 = self.js('/manage/api/followups?scope=items')[1]
        self.assertEqual(d3['rows'][0]['customer'], 'New Co'); self.assertTrue(d3['rows'][0]['tracked'])
        self.assertEqual(self.js('/manage/api/followups/remove', {'revision': d3['revision'], 'key': d3['rows'][0]['key']})[0], 400)  # no tick
        self.assertEqual(self.js('/manage/api/followups/remove', {'revision': d3['revision'], 'key': d3['rows'][0]['key'], 'confirmed': True})[0], 200)


if __name__ == '__main__':
    unittest.main()
