"""The generator must fail before a bad candidate replaces a subscription."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import build
import check


class BuildTests(unittest.TestCase):
    def test_bad_rules(self):
        for bad in ['2, *.example.com', '2, com', '2, .co', '2, example.com/',
                    '3, google', '0, 0.0.0.0/0', '0, 1.2.3.4/24', '1, 1.2.3.4/32',
                    '2, example.com, DIRECT', 'routing = 1', '2, http://foo.com']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build.parse(bad)

    def test_missing_rows_and_override(self):
        for key, change in [(3, []), (7, [(2, 'malformed.google.com')])]:
            groups = build.collect()
            groups[key] = change if not change else groups[key] + change
            with patch.object(build, 'collect', return_value=groups), self.assertRaises(ValueError):
                build.render()

    def test_duplicate_across_groups(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, 'ROOT', Path(tmp)):
            folder = Path(tmp)/'sources/ai'
            folder.mkdir(parents=True)
            for group in ('01', '02'):
                (folder/f'{group}-sample.txt').write_text('2, example.com\n')
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                build.collect()

    def test_matching_order(self):
        custom = [(2, 'google.com', 2), (2, 'dl.google.com', 8),
                  (2, 'tenant.example', 11), (2, 'special.tenant.example', 1)]
        rules = [('CN', 2, 'example'), ('Google', 3, 'google'),
                 ('YouTube', 2, 'media.google.com')]
        router = check.Router(custom, rules, True)
        self.assertEqual(router.route('DL.Google.com.'), ('fast', 8, 'custom'))
        self.assertEqual(router.route('media.google.com'), ('fast', 2, 'builtin'))
        self.assertEqual(router.route('special.tenant.example'), ('home', 1, 'custom'))
        self.assertEqual(router.route('notgoogle.example'), ('home', None, 'neutral'))
        self.assertEqual(router.route('other.example'), ('direct', None, 'CN'))
        self.assertEqual(router.route('unknown.test'), ('home', None, 'fallback'))

    def test_subscription_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for path, data in build.render().items():
                if path.suffix == '.arrs':
                    (Path(tmp)/path.name).write_bytes(data)
            (Path(tmp)/'01-AI.arrs').write_bytes(b'name = Bad\nrouting = 1\n')
            with self.assertRaisesRegex(ValueError, 'content mismatch'):
                check.read_dist(Path(tmp))
