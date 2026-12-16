"""V3.2.0: the browser app is easier for operators.

Static checks on app/web (the behaviour itself was checked in a browser; see WHAT_IS_NEW_V3_2.txt).
"""
import re, unittest
from pathlib import Path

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


if __name__ == '__main__':
    unittest.main()
