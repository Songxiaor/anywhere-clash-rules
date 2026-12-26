"""Offline fixtures only. Never write to the published voice snapshot."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import refresh

V1 = '2024-01-01T00:00:00Z'
V2 = '2024-01-02T00:00:00Z'
BASE = [f'8.8.8.{n}/32' for n in range(1, 121)]


def payload(rows=BASE, stamp=V2):
    return json.dumps({'creationTime': stamp,
                       'prefixes': [{'ipv4Prefix': ip} for ip in rows]}).encode()


class RefreshTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name)
        pointers = patch.multiple(refresh, RULES=path / 'list', REPORT=path / 'meta')
        pointers.start()
        self.addCleanup(pointers.stop)
        refresh.update(payload(stamp=V1))

    def test_order_and_duplicates(self):
        with patch.object(refresh, 'replace_file') as write:
            refresh.update(payload(BASE[::-1] + BASE[:2], V1))
            write.assert_not_called()
        refresh.update(payload(BASE[1:] + ['1.1.1.1/32']))
        stamp, ips = refresh.check()
        self.assertEqual((stamp, len(ips)), (V2, len(BASE)))
        self.assertTrue(refresh.RULES.read_text().startswith('0, 1.1.1.1/32\n'))

    def test_reject_before_write(self):
        cases = [
            b'invalid', b' ' * (refresh.MAX_BYTES + 1), payload([]),
            payload(BASE * 40), payload([BASE[0]] * 120), payload(BASE[:-1], V1),
            payload(stamp='2023-01-03T12:34:56Z'), payload(stamp='2030-05-01'),
            payload(stamp='9999-01-01T00:00:00Z'),
            payload([f'9.9.9.{i}/32' for i in range(120)]),
        ]
        cases += [payload(BASE + [bad]) for bad in (
            '0.0.0.0/0', '1.1.1.0/24', '192.168.0.1/32', '127.0.0.1/32',
            '224.0.0.1/32', '100.64.0.1/32', '169.254.1.1/32', '::1/32', None)]
        for index, raw in enumerate(cases):
            with self.subTest(index=index):
                with self.assertRaises(ValueError):
                    refresh.update(raw)
                self.assertEqual(refresh.check()[0], V1)

    def test_inconsistent_local_state(self):
        refresh.RULES.write_text(refresh.RULES.read_text().replace('8.8.8.1/', '1.1.1.1/'))
        with self.assertRaises(ValueError):
            refresh.update(payload())
        refresh.REPORT.unlink()
        with self.assertRaises(FileNotFoundError):
            refresh.update(payload())

    def test_redirect_rejected(self):
        with self.assertRaises(ValueError):
            refresh.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://example.org/')


if __name__ == '__main__':
    unittest.main()
