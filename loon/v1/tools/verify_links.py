"""Fetch every rendered rule subscription, checking exact published bytes."""

import argparse, concurrent.futures, hashlib, json, re, time, urllib.request
from pathlib import Path

base = "https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/loon/v1/dist/"


def verify(job):
    url, sha, count = job
    for delay in [0, 3, 10, 20, 30]:
        time.sleep(delay)
        try:
            with urllib.request.urlopen(url, timeout=25) as res:
                if res.status != 200 or res.geturl() != url:
                    raise ValueError("redirect or status")
                data = res.read(8_000_001)
            if len(data) > 8_000_000 or hashlib.sha256(data).hexdigest() != sha:
                raise ValueError("hash")
            rules = [
                x
                for x in data.decode().splitlines()
                if x.strip() and not x.startswith("#")
            ]
            if len(rules) != count or not count:
                raise ValueError("count")
            return url, count
        except (ValueError, OSError) as exc:
            if delay == 30:
                raise RuntimeError(url) from exc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("--external-only", action="store_true")
    args = p.parse_args()
    jobs = []
    if not args.external_only:
        entries = json.loads((args.root / "reports/manifest.json").read_text())
        rendered = (
            (args.root / "templates/remote-rule.conf").read_text().splitlines()[1:]
        )
        for row in entries:
            name = row["file"]
            if not re.fullmatch(r"[A-Za-z0-9-]+\.list", name):
                raise ValueError(name)
            url = base + name
            if (
                sum(
                    line.startswith(url + ",policy=" + row["policy"] + ",")
                    for line in rendered
                )
                != 1
            ):
                raise ValueError(name)
            jobs.append((url, row["sha256"], row["count"]))
        if {x.split(",")[0] for x in rendered if x.startswith(base)} != {
            x[0] for x in jobs
        }:
            raise ValueError("manifest")
    lock = args.root / "config/external.json"
    if lock.exists():
        for row in json.loads(lock.read_text()):
            url = row["url"]
            if not re.fullmatch(
                r"https://raw\.githubusercontent\.com/blackmatrix7/ios_rule_script/[0-9a-f]{40}/rule/Clash/([A-Za-z0-9]+)/\1\.list",
                url,
            ):
                raise ValueError("source")
            jobs.append((url, row["sha256"], row["count"]))
    if not jobs or len(set(x[0] for x in jobs)) != len(jobs):
        raise ValueError("empty or duplicate")
    if not args.external_only and sorted(x.split(",")[0] for x in rendered) != sorted(
        x[0] for x in jobs
    ):
        raise ValueError("untracked links")
    with concurrent.futures.ThreadPoolExecutor(4) as workers:
        ok = list(workers.map(verify, jobs))
    print("HTTP 200, SHA256 and counts verified:", len(ok), sum(x[1] for x in ok))


if __name__ == "__main__":
    main()
