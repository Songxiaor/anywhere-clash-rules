"""Build in isolation. Only export rules with a first-party source."""

import argparse, concurrent.futures, shutil, subprocess, tempfile, time, urllib.request
from core import *

REPO = ROOT.parents[1]
RAW = "https://raw.githubusercontent.com/"
UPSTREAM = RAW + "blackmatrix7/ios_rule_script/"
BASE = RAW + "Songxiaor/anywhere-clash-rules/main/loon/v1/dist/"
LOCAL = ["CnAppAd", "ChatGPT", "Gemini", "TRAE", "LargeDownload"]
DNS = {"dns.weixin.qq.com", "dns.weixin.qq.com.cn"}


def fetch(url):
    for delay in (0, 2, 6, 15):
        try:
            time.sleep(delay)
            with urllib.request.urlopen(url, timeout=30) as r:
                require(r.status == 200 and r.geturl() == url, "unexpected response")
                data = r.read(8000001)
                require(len(data) <= 8000000, "oversize")
                return data
        except OSError:
            if delay == 15:
                raise


def clean(data):
    return [
        l.strip()
        for l in data.decode().splitlines()
        if l.strip() and not l.strip().startswith("#")
    ]


def within(a, b):
    require(0 < b and 0.8 * a <= b <= 1.5 * a, "abnormal rule count")


def stage(tmp, refresh):
    for d in ["config", "tests", "tools"]:
        shutil.copytree(ROOT / d, tmp / d)
    dest = tmp / "inputs/fl"
    shutil.copytree(ROOT / "inline", dest)
    v = REPO / "anywhere-v5"
    shutil.copytree(v / "dist", tmp / "inputs/v5")
    shutil.copy(v / "reports/manifest.json", tmp / "inputs/v5")
    for k in LOCAL:
        ls = clean((REPO / "flclash/rules" / (k + ".list")).read_bytes())
        require(ls, "empty repository input")
        (dest / (k + ".list")).write_text("\n".join(ls) + "\n")
    lock = read("config/external.json")
    require(len(lock) == 14, "missing source")
    if refresh:
        rev = subprocess.check_output(
            [
                "gh",
                "api",
                "repos/blackmatrix7/ios_rule_script/commits/master",
                "--jq",
                ".sha",
            ],
            text=True,
        ).strip()
        require(re.fullmatch("[a-f0-9]{40}", rev), "revision")

    def source(row):
        u = row["url"]
        match = re.fullmatch(
            re.escape(UPSTREAM) + r"([0-9a-f]{40})/rule/Clash/([A-Za-z0-9]+)/\2\.list",
            u,
        )
        require(match, "invalid source")
        old, k = match.groups()
        if refresh:
            u = u.replace(old, rev)
        data = fetch(u)
        ls = clean(data)
        within(row["count"], len(ls))
        sha = hashlib.sha256(data).hexdigest()
        if refresh and sha != row["sha256"]:
            previous = fetch(row["url"])
            require(hashlib.sha256(previous).hexdigest() == row["sha256"], "old digest")
            changed = set(clean(previous)) ^ set(ls)
            require(
                not any(
                    l.startswith(
                        (
                            "PROCESS-NAME,",
                            "IP-ASN,",
                            "DOMAIN-KEYWORD,",
                            "IP-CIDR",
                            "IP-CIDR6",
                        )
                    )
                    for l in changed
                ),
                "sensitive upstream change",
            )
            if k in ("AdvertisingLite", "BlockHttpDNS"):
                require(not set(clean(previous)) - set(ls), "removed block")
        if not refresh:
            require(sha == row["sha256"] and len(ls) == row["count"], k)
        for line in ls:
            t, x, *args = line.split(",")
            require(
                t in (D, S, K, IP, V6, "IP-ASN", "PROCESS-NAME")
                and args == (["no-resolve"] if t in (IP, V6, "IP-ASN") else []),
                k + " syntax",
            )
            require(re.fullmatch("[a-zA-Z0-9_./:-]+", x), k + " value")
        (dest / (k + ".list")).write_text("\n".join(ls) + "\n")
        return dict(url=u, count=len(ls), sha256=sha) if sha != row["sha256"] else row

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        fresh = list(pool.map(source, lock))
    dump(tmp / "config/external.json", fresh)
    dump(
        tmp / "config/inputs.lock.json",
        {
            str(p.relative_to(tmp)): digest(p)
            for p in (tmp / "inputs").rglob("*")
            if p.is_file()
        },
    )


def rows(path):
    with path.open(encoding="utf-8-sig") as f:
        it = csv.reader(f, delimiter="\t")
        next(it)
        yield from it


def export(tmp):
    from build import build
    from check import verify, readback

    full = tmp / "full"
    full.mkdir()
    fl, a, counts = build(full)
    verify(full, fl, a, counts)
    rules, local = readback(full)
    ext = {Path(e["url"]).stem: e for e in read("config/external.json")}

    def source(z):
        return z.src.split("/")[-1].split(":")[0]

    own = {z.key for z in fl + a if source(z) not in ext} | {
        (S, x) for x in read("config/overrides.json")
    }
    out = tmp / "public"
    for d in ["templates", "dist", "reports", "config"]:
        (out / d).mkdir(parents=True)
    shutil.copy(tmp / "config/external.json", out / "config")
    # Keep third-party guards only in the user's generated private file.
    safe = ["[Rule]"]
    private = ["[Rule]"]
    dns = [f"DOMAIN,{x},DIRECT" for x in sorted(DNS)]
    for l in local:
        t, x, *tail = l.split(",")
        if t == "AND" and "PROTOCOL,UDP" in l and l.endswith(",DIRECT"):
            # A suffix wildcard can contain a blocked child or an ad keyword.
            safe.append(l.replace("(DOMAIN-SUFFIX,", "(DOMAIN,"))
        elif t in ("AND", "OR", "FINAL") or (t, x) in own:
            safe.append(l)
        private.append(l)
        if t == V6 and x == "::/0":
            safe.extend(dns)
            private.extend(dns)
    (out / "templates/local-rule.conf").write_text("\n".join(safe) + "\n")
    (tmp / "complete.conf").write_text("\n".join(private) + "\n")
    manifest = []
    links = ["[Remote Rule]"]
    combined = [
        R(t, x, p, "local")
        for t, x, p, *_ in (l.split(",") for l in safe[1:] if l.count(",") >= 2)
        if t in (D, S, K, IP, V6, "IP-ASN", "PROCESS-NAME")
    ]

    def external(reject):
        for k, e in ext.items():
            zs = [z for z in fl if source(z) == k]
            require(len(zs) == e["count"] and len({z.p for z in zs}) == 1, k)
            p = zs[0].p
            if (p == "REJECT") == reject:
                combined.extend(zs)
                links.append(f"{e['url']},policy={p},tag=BM-{k},enabled=true")

    external(True)
    inserted = False
    for m in json.loads((full / "reports/manifest.json").read_text()):
        file = m["file"]
        zs = [z for z in rules if z.src == file and z.key in own and z.x not in DNS]
        if not zs:
            continue
        if not inserted and any(z.x == "cn" or z.t == "GEOIP" for z in zs):
            external(False)
            inserted = True
        p = out / "dist" / file
        p.write_text(
            "".join(
                f"{z.t},{z.x}" + (",no-resolve" if z.t == IP else "") + "\n" for z in zs
            )
        )
        manifest.append(
            dict(file=file, policy=m["policy"], count=len(zs), sha256=digest(p))
        )
        links.append(f"{BASE}{file},policy={m['policy']},tag={file[:-5]},enabled=true")
        combined.extend(zs)
    require(
        len({line.split("tag=")[1].split(",")[0] for line in links[1:]})
        == len(links) - 1,
        "duplicate tag",
    )
    require(inserted and len(links) == len(manifest) + 15, "order")
    (out / "templates/remote-rule.conf").write_text("\n".join(links) + "\n")
    dump(out / "reports/manifest.json", manifest)
    idx = Domains(combined)
    nets = Nets(combined)
    for x, cat, op, osrc, vp, p, src, n in rows(full / "reports/domains.tsv"):
        w = idx.first(x).p
        if (
            x.endswith(".itunes.apple.com")
            and "-buy.itunes.apple.com" in x
            and w != "REJECT"
        ):
            w = "海外金融与支付"
        require(w == p, "domain precedence mismatch " + x)
    for x, op, p, src, c in rows(full / "reports/ip.tsv"):
        hits = nets.hits(x)
        require((hits[0].p if hits else "GEOIP/FINAL") == p, "IP mismatch " + x)
    udp = [l for l in safe if "PROTOCOL,UDP" in l and l.endswith(",DIRECT")]
    require(len(udp) == 545, "UDP exceptions")
    for l in udp:
        m = re.search(r"\(DOMAIN,([^,)]+)\)\),DIRECT$", l)
        require(m and idx.first(m[1]).p == "DIRECT", "unsafe UDP " + l)
    for name in ["cdn-tos", "copilot-cn", "icube-api", "ide-market"]:
        token = "(DOMAIN-SUFFIX," + name + ".bytedance.net)),REJECT"
        for ls in (safe, private):
            require(
                next(i for i, l in enumerate(ls) if token in l)
                < next(
                    i
                    for i, l in enumerate(ls)
                    if "PROTOCOL,UDP" in l and l.endswith(",DIRECT")
                ),
                "TRAE guard",
            )
    # Source line numbers can move without changing a decision.
    conflicts = sorted(
        tuple(v for i, v in enumerate(r) if i not in (4, 8))
        for r in rows(full / "reports/conflicts.tsv")
        if r[0] != "同键同策略"
    )
    dump(
        out / "reports/checks.json",
        dict(
            conflicts=hashlib.sha256(json.dumps(conflicts).encode()).hexdigest(),
            udp=len(udp),
            tests=len(read("tests/expected.json")),
            external=len(ext),
            files=len(manifest),
            rules=sum(e["count"] for e in manifest),
        ),
    )
    print((out / "reports/checks.json").read_text())


if __name__ == "__main__" and "--internal" in sys.argv:
    export(ROOT)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh", action="store_true", help="Check current upstream revisions"
    )
    parser.add_argument("--write", action="store_true", help="Update verified outputs")
    parser.add_argument(
        "--private", action="store_true", help="Save local full UDP protection"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        stage(tmp, args.refresh)
        subprocess.run(
            [sys.executable, "-B", tmp / "tools/release.py", "--internal"], check=True
        )
        out = tmp / "public"
        old = read("reports/manifest.json")
        fresh = json.loads((out / "reports/manifest.json").read_text())
        require(
            [(e["file"], e["policy"]) for e in old]
            == [(e["file"], e["policy"]) for e in fresh],
            "subscription interface changed",
        )
        for a, b in zip(old, fresh):
            within(a["count"], b["count"])
        require(
            read("reports/checks.json")["conflicts"]
            == json.loads((out / "reports/checks.json").read_text())["conflicts"],
            "conflict review needed",
        )
        if args.refresh:
            require(
                digest(ROOT / "templates/local-rule.conf")
                == digest(out / "templates/local-rule.conf"),
                "local protection changed",
            )
        require(
            set((ROOT / "dist").glob("*"))
            == {ROOT / "dist" / e["file"] for e in fresh},
            "unexpected files",
        )
        for p in sorted(out.rglob("*")):
            if p.is_file():
                dest = ROOT / p.relative_to(out)
                if args.write:
                    shutil.copyfile(p, dest)
                else:
                    require(digest(dest) == digest(p), "stale " + dest.name)
        if args.private:
            (ROOT / "private").mkdir(exist_ok=True)
            shutil.copyfile(tmp / "complete.conf", ROOT / "private/local-rule.conf")
        print("Verified build and routing gates passed")


if __name__ == "__main__" and "--internal" not in sys.argv:
    main()
