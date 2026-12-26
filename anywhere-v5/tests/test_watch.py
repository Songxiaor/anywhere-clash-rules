"""Check HTML extraction and guard against blind acceptance of upstream changes."""
import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import watch


class WatchTests(unittest.TestCase):
    def test_body_only(self):
        hosts = watch.read_baseline()['openai']['hosts']
        items = ''.join(f'<li><p>{h}</p></li>' for h in hosts if h != 'ws.chatgpt.com')
        html = ('<script><li>noise.example</li></script><nav><li>ad.example</li></nav>'
                '<ul>' + items + '</ul><table><tr><td>ChatGPT</td>'
                '<td>wss:/<wbr/>/ws.chatgpt.com/</td><td>ignore.example</td></tr></table>')
        self.assertEqual(watch.extract('openai', html), hosts)

    def test_multiple_hosts_per_cell(self):
        hosts = watch.read_baseline()['antigravity']['hosts']
        html = '<table><tr><td>ignore.example</td><td>' + '<br>'.join(hosts) + '</td></tr></table>'
        self.assertEqual(watch.extract('antigravity', html), hosts)

    def test_missing_sentinels_and_redirects(self):
        for service in watch.URLS:
            with self.assertRaises(ValueError):
                watch.extract(service, '<html>Please wait</html>')
        with self.assertRaises(ValueError):
            watch.SameHost().redirect_request(Request(watch.URLS['claude']), None, 301, '', {},
                                              'https://example.org/')

    def test_changes_and_fetch_failure_leave_snapshot_untouched(self):
        baseline = watch.read_baseline()
        before = watch.BASELINE.read_bytes()

        def changed(service):
            hosts = baseline[service]['hosts']
            return hosts if service != 'openai' else sorted(hosts + ['new.example'])

        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            with patch.object(watch, 'fetch', side_effect=changed):
                self.assertEqual(watch.run(), 1)
            with patch.object(watch, 'fetch', side_effect=TimeoutError('offline')):
                self.assertEqual(watch.run(snapshot=True), 1)
        self.assertIn('new.example', log.getvalue())
        self.assertIn('offline', log.getvalue())
        self.assertEqual(before, watch.BASELINE.read_bytes())
