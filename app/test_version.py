"""Version is defined once and shown in the windows, web pages and /health."""
import json, os, tempfile, unittest
from unittest.mock import patch
from bundled_runtime import bootstrap
bootstrap()
import version
from proof_lookup import DEMO_BOOK, load_library
from web_host import page, Server, RegistryCache
import shutil, threading
from pathlib import Path
from urllib.request import urlopen


class VersionTests(unittest.TestCase):
    def test_single_source(self):
        self.assertRegex(version.VERSION, r'^\d+\.\d+\.\d+$')
        self.assertEqual(version.title('Proof Monitor'), f'Proof Library V{version.VERSION} | Proof Monitor')
        here = os.path.dirname(os.path.abspath(__file__))
        for name in ('launcher.py', 'proof_lookup.py', 'new_proof_scanner.py'):
            with open(os.path.join(here, name), encoding='utf-8') as f:
                self.assertNotRegex(f.read(), r"title\('Proof Library[ |]+[vV]?2\.\d")  # no hard-coded versions

    def test_web_pages_show_version(self):
        self.assertIn(f'>V{version.VERSION}<', page(load_library(DEMO_BOOK), 1, {}))

    def test_health_reports_version(self):
        with tempfile.TemporaryDirectory() as td:
            book = Path(td) / 'master.xlsx'; shutil.copy2(DEMO_BOOK, book)
            s = Server(('127.0.0.1', 0), RegistryCache(book, Path(td)), [])
            threading.Thread(target=s.serve_forever, daemon=True).start()
            try:
                with urlopen(f'http://127.0.0.1:{s.server_port}/health', timeout=12) as r:
                    data = json.loads(r.read())
                self.assertEqual((data['version'], data['started']), (version.VERSION, version.STARTED))
            finally:
                s.shutdown(); s.server_close()

    def test_start_history(self):
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ, {'LOCALAPPDATA': t}):
            path = version.record_start('test'); version.record_start('test')
            rows = path.read_text(encoding='utf-8').splitlines()
            self.assertEqual(rows[0], ','.join(version.HISTORY_HEADERS))
            self.assertEqual(len(rows), 3); self.assertIn(version.VERSION, rows[1])


if __name__ == '__main__':
    unittest.main(verbosity=2)
