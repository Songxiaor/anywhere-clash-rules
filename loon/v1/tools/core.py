"""Offline, pinned input readers and independent first-match lookup."""

import csv, hashlib, ipaddress, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return json.loads((ROOT / p).read_text())


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dump(p, o):
    p.write_text(json.dumps(o, ensure_ascii=False, sort_keys=True, indent=2) + "\n")


def table(p, heads, rows):
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(heads.split("|"))
        for r in rows:
            w.writerow(
                [
                    (
                        "'" + x
                        if isinstance(x, str) and x.startswith(("=", "+", "-", "@"))
                        else x
                    )
                    for x in r
                ]
            )


def require(x, msg):
    if not x:
        raise ValueError(msg)


class R(NamedTuple):
    t: str
    x: str
    p: str
    src: str

    @property
    def key(self):
        return self.t, self.x


D = "DOMAIN"
S = "DOMAIN-SUFFIX"
K = "DOMAIN-KEYWORD"
IP = "IP-CIDR"
V6 = "IP-CIDR6"


def suffixes(x):
    yield x
    while "." in x:
        x = x.split(".", 1)[1]
        yield x


def load():
    lock = read("config/inputs.lock.json")
    for f, h in lock.items():
        require(digest(ROOT / f) == h, "变更待审 " + f)
    m = read("inputs/v5/manifest.json")
    a = []
    fl = []
    for g in m["groups"]:
        p = ROOT / "inputs/v5" / g["file"]
        ls = p.read_text().splitlines()[2:]
        require(digest(p) == g["sha256"] and len(ls) == g["rules"], g["file"])
        for j, l in enumerate(ls, 3):
            t, x = l.split(", ", 1)
            require(t in ["0", "1", "2", "3"], "V5 type")
            a.append(
                R([IP, V6, S, K][int(t)], x.lower(), p.name[:2], f"V{p.name[:2]}:{j}")
            )
    require(len(a) == m["total"] and len(m["groups"]) == 12, "manifest")
    main = read("inputs/fl/main.json")
    for i, l in enumerate(main, 1):
        t, x, *tail = l.split(",")
        if t == "RULE-SET":
            for j, z in enumerate(
                (ROOT / "inputs/fl" / f"{x}.list").read_text().splitlines(), 1
            ):
                u, y, *etc = z.split(",")
                require(etc in ([], ["no-resolve"]), z)
                fl.append(R(u, y, tail[0], f"F{i}/{x}:{j}"))
        elif t == "OR":
            fl.extend(
                R(S, h, "DIRECT", "F27") for h in re.findall("DOMAIN-SUFFIX,([^)]+)", l)
            )
        elif t not in ("AND", "MATCH"):
            fl.append(R(t, x, tail[0], f"F{i}"))
    for r in fl + a:
        require(r.t in (D, S, K, IP, V6, "IP-ASN", "PROCESS-NAME", "GEOIP"), str(r))
        if r.t in (D, S, K):
            require(re.fullmatch("[a-zA-Z0-9_.-]+", r.x), str(r))
        if r.t in (IP, V6):
            ipaddress.ip_network(r.x, strict=False)
    return [r._replace(x=r.x.lower()) if r.t in (D, S, K) else r for r in fl], a


class Domains:
    def __init__(self, rows):
        self.s = defaultdict(list)
        self.e = defaultdict(list)
        self.k = []
        for i, r in enumerate(rows):
            if r.t == S:
                self.s[r.x].append((i, r))
            if r.t == D:
                self.e[r.x].append((i, r))
            if r.t == K:
                self.k.append((i, r))

    def hits(self, x):
        a = list(self.e.get(x, ()))
        for h in suffixes(x):
            a.extend(self.s.get(h, ()))
        a.extend((i, r) for i, r in self.k if r.x in x)
        return [r for _, r in sorted(a)]

    def first(self, x):
        a = self.hits(x)
        return a[0] if a else R("", "", "家宽出口", "FINAL")


class Nets:
    def __init__(self, ls):
        self.db = defaultdict(dict)
        for i, r in enumerate(ls):
            if r.t in (IP, V6):
                n = ipaddress.ip_network(r.x, strict=False)
                self.db[n.version, n.prefixlen].setdefault(
                    int(n.network_address), (i, r)
                )

    def hits(self, x):
        ip = ipaddress.ip_address(x)
        num = int(ip)
        a = []
        for (v, k), d in self.db.items():
            if v == ip.version:
                b = ip.max_prefixlen - k
                z = d.get((num >> b) << b)
                if z:
                    a.append(z)
        return [r for _, r in sorted(a)]
