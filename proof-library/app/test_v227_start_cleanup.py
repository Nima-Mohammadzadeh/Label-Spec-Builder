"""V2.27: one-click start and install-folder cleanup."""
import csv, json, os, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

import install_cleanup as ic
import launcher


def write(p: Path, text='x'):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding='utf-8'); return p


class InstallCleanupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); base = Path(self.tmp.name)
        self.inst = base / 'Proof Library'; self.logs = base / 'logs'
        i = self.inst
        # Files that must survive.
        self.keep = [write(i / 'Launch_Proof_Library.bat'), write(i / 'START_HERE.txt'), write(i / 'WHAT_IS_NEW_V3_4_2.txt'),
                     write(i / 'Host_Configuration.json', '{}'), write(i / 'Active_Items_Import_Template.csv'),
                     write(i / 'app' / 'launcher.py'), write(i / 'app' / 'Proof_Registry_Optimized.xlsx'),
                     write(i / 'app' / '_vendor' / 'pypdf' / '__init__.py'), write(i / 'docs' / 'README.md'),
                     write(i / 'templates' / 'Proof_Template.pdf'),
                     write(i / 'app' / 'Proof_Registry (1).xlsx'),          # data copy: never touched
                     write(i / 'app' / 'notes (2).py'),                    # no original next to it
                     write(i / 'Update_Backups' / 'last_update.json', json.dumps({'backup': str(i / 'Update_Backups' / '20261216_new')})),
                     write(i / 'Update_Backups' / '20261216_new' / 'rollback.json')]
        # Files that are not needed.
        self.junk = [write(i / 'WHAT_IS_NEW_V2_20.txt'), write(i / 'ROOM_HOST_SETUP.txt'), write(i / 'app' / 'V2_19_TEST_LOG.txt'),
                     write(i / 'app' / '__pycache__' / 'launcher.cpython-312.pyc'),
                     write(i / 'app' / '_vendor' / 'pypdf' / '__pycache__' / 'x.pyc'), write(i / 'app' / 'stray.pyc'),
                     write(i / 'app' / '.proof_update_abc.tmp'), write(i / 'app' / 'launcher (1).py'),
                     write(i / 'Update_Backups' / '20261201_old' / 'rollback.json'),
                     write(i / 'Proof_Library_V2_26_Updater' / 'updater.py'), write(i / 'Proof_Library_V2_26_Updater.zip')]
        write(i / 'Proof_Library_V2_26_Updater' / 'update_manifest.json', '{}')
        old = write(self.logs / 'qa_old.log'); new = write(self.logs / 'qa_new.log')
        t = time.time() - 40 * 86400; os.utime(old, (t, t)); self.junk.append(old); self.keep.append(new)

    def tearDown(self):
        self.tmp.cleanup()

    def test_find_lists_only_unneeded_files(self):
        found = ic.find(self.inst, self.logs)
        paths = {i.path for i in found}
        for p in self.keep:
            self.assertFalse(any(p == q or q in p.parents for q in paths), p)
        for p in self.junk:
            self.assertTrue(any(p == q or q in p.parents for q in paths), p)
        self.assertTrue(all(p.exists() for p in self.junk), 'find() must not change anything')
        self.assertIn('Older update backups: 1', ic.summary(found))

    def test_clean_moves_to_archive_and_undo_restores(self):
        archive, moved, _ = ic.clean(self.inst, log_folder=self.logs)
        self.assertTrue(archive.is_relative_to(self.inst / '_Archive'))
        self.assertGreater(moved, 0)
        self.assertTrue(all(not p.exists() for p in self.junk))
        self.assertTrue(all(p.exists() for p in self.keep))
        self.assertTrue((archive / 'WHAT_IS_NEW_V2_20.txt').is_file())
        self.assertTrue((archive / '_launcher_logs' / 'qa_old.log').is_file())
        with (archive / ic.LOG_NAME).open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), moved)
        self.assertEqual(ic.find(self.inst, self.logs), [], 'a second pass finds nothing')
        self.assertEqual(ic.archives(self.inst), [archive])
        n, skipped = ic.restore(archive)
        self.assertEqual((n, skipped), (moved, []))
        self.assertTrue(all(p.exists() for p in self.junk + self.keep))
        self.assertFalse(archive.exists())

    def test_restore_never_overwrites(self):
        archive, _, _ = ic.clean(self.inst, log_folder=self.logs)
        write(self.inst / 'ROOM_HOST_SETUP.txt', 'new copy')
        n, skipped = ic.restore(archive)
        self.assertEqual((self.inst / 'ROOM_HOST_SETUP.txt').read_text(encoding='utf-8'), 'new copy')
        self.assertEqual(len(skipped), 1)
        self.assertTrue(archive.exists(), 'archive kept while something is still in it')

    def test_retired_files_are_not_shipped(self):
        repo = Path(launcher.APP).parent
        for rel in ic.RETIRED:
            self.assertFalse((repo / rel).exists(), rel)
        self.assertTrue((repo / 'docs' / 'RELEASE_HISTORY.md').is_file())
        leftovers = [i.path for i in ic.find(repo, Path(self.tmp.name) / 'no-logs') if i.reason != 'cache']
        self.assertEqual(leftovers, [], 'the release itself has nothing to clean up')


class StartEverythingTests(unittest.TestCase):
    def test_host_running_probe(self):
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                body = json.dumps({'status': 'ok'}).encode() if self.path == '/health' else b'{}'
                self.send_response(200); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
            def log_message(self, *a): pass
        server = HTTPServer(('127.0.0.1', 0), H); threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            self.assertTrue(launcher.host_running(f'http://127.0.0.1:{server.server_port}/'))
        finally:
            server.shutdown(); server.server_close()
        self.assertFalse(launcher.host_running(f'http://127.0.0.1:{server.server_port}/', timeout=0.5))

    def test_start_everything_flow(self):
        import tkinter as tk
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'LOCALAPPDATA': folder}):
            root = tk.Tk(); ui = launcher.Launcher(root); root.update()
            try:
                self.assertEqual(ui.start_button.cget('text'), 'Start everything')
                with patch('install_cleanup.find', return_value=[]), patch.object(launcher, 'host_running', return_value=True), \
                     patch('webbrowser.open') as opened, patch.object(ui, 'start') as start:
                    ui.start_everything()
                    opened.assert_called_once(); start.assert_not_called()
                with patch('install_cleanup.find', return_value=[]), patch.object(launcher, 'host_running', return_value=False), \
                     patch.object(ui, 'start') as start:
                    ui.start_everything()
                    start.assert_called_once_with('host', confirm=False)
                junk = [ic.Item(Path(folder) / 'x.txt', 'retired', 1)]
                with patch('install_cleanup.find', return_value=junk), patch.object(launcher.messagebox, 'askyesnocancel', return_value=None), \
                     patch('install_cleanup.clean') as clean, patch.object(ui, 'start') as start:
                    ui.start_everything()
                    clean.assert_not_called(); start.assert_not_called(); self.assertIn('cancelled', ui.status.get())
                with patch('install_cleanup.find', return_value=junk), patch.object(launcher.messagebox, 'askyesnocancel', return_value=True), \
                     patch('install_cleanup.clean', return_value=(Path(folder) / '_Archive' / 'C', 1, 1)) as clean, \
                     patch.object(launcher, 'host_running', return_value=False), patch.object(ui, 'start') as start:
                    ui.start_everything()
                    clean.assert_called_once(); start.assert_called_once_with('host', confirm=False)
            finally:
                root.destroy()

    def test_right_click_menu_runs_each_part(self):
        import tkinter as tk
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'LOCALAPPDATA': folder}):
            root = tk.Tk(); ui = launcher.Launcher(root); root.update()
            try:
                items = dict(i for i in ui.menu_items() if i)
                with patch.object(ui, 'start') as start:
                    items['Find a proof (QA search)'](); items['Proofs on hold and new PDFs (Proof Management)'](); items['Follow-ups (Customer control center)']()
                    dict(items['Checks & support'])[launcher.LABELS['verify']]()
                    dict(items['Build a proof'])['Proof builder (two-page proof)']()
                    self.assertEqual([c.args[0] for c in start.call_args_list], ['qa', 'admin', 'control', 'verify', 'proof'])
                ui.task = 'qa'; menu = ui.build_menu()
                states = [menu.entrycget(i, 'state') for i in range(menu.index('end') + 1) if menu.type(i) == 'command']
                self.assertEqual(states.count('normal'), 1, 'only Exit stays active while something runs')
                ui.task = None
            finally:
                root.destroy()

    def test_release_checks_include_every_suite(self):
        listed = set(launcher.TASKS['tests'][0])
        for name in ('test_v224_handoff', 'test_v225_workspace', 'test_v227_start_cleanup'):
            self.assertIn(name, listed)

    def test_shortcut_starts_everything(self):
        self.assertIn('--start', (launcher.APP / 'create_shortcut.vbs').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
