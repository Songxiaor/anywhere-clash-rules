import sys, unittest, json
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
import release
import verify_links


class Checks(unittest.TestCase):
    def test_bounds(self):
        for n in [79, 151, 0]:
            with self.assertRaises(ValueError):
                release.within(100, n)
        for n in [80, 150, 100]:
            release.within(100, n)

    def test_wrong_hash_and_count(self):
        from unittest.mock import MagicMock

        r = MagicMock()
        r.status = 200
        r.geturl.return_value = "test"
        r.read.return_value = b"DOMAIN,example.org\n"
        r.__enter__.return_value = r
        with patch("urllib.request.urlopen", return_value=r), patch("time.sleep"):
            for sha, count in [
                ("bad", 1),
                (release.hashlib.sha256(r.read()).hexdigest(), 2),
            ]:
                with self.assertRaises(RuntimeError):
                    verify_links.verify(("test", sha, count))

    def test_precedence(self):
        local = (root / "templates/local-rule.conf").read_text().splitlines()
        self.assertEqual(local[-1], "FINAL,家宽出口")
        self.assertTrue(local[-2].endswith("(PROTOCOL,STUN)),REJECT"))
        for l in local:
            if "PROTOCOL,UDP" in l and l.endswith(",DIRECT"):
                self.assertIn("(DOMAIN,", l)
                self.assertNotIn("DOMAIN-SUFFIX", l)
        remote = (root / "templates/remote-rule.conf").read_text().splitlines()[1:]
        self.assertIn("BM-BlockHttpDNS", remote[0])
        self.assertIn("BM-AdvertisingLite", remote[1])
        self.assertIn("99-90-China", remote[-1])
        self.assertEqual(
            len(remote),
            len(json.loads((root / "reports/manifest.json").read_text())) + 14,
        )
