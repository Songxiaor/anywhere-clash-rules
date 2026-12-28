from core import *


def readback(root):
    m = json.loads((root / "reports/manifest.json").read_text())
    links = (root / "templates/remote-rule.conf").read_text().splitlines()[1:]
    require(len(m) == len(links), "链接数")
    local = (root / "templates/local-rule.conf").read_text().splitlines()[1:]
    require(
        local[0] == "PROCESS-NAME,WeChat,DIRECT" and local[-1] == "FINAL,家宽出口",
        "首尾",
    )
    localdata = []
    rr = []
    seen = set()
    for l in local:
        t, x, *p = l.split(",")
        if t in (D, S, K, IP, V6, "IP-ASN", "PROCESS-NAME"):
            localdata.append(R(t, x, p[0], "local"))
        elif t in ("AND", "OR"):
            require(l.count("(") == l.count(")"), "括号")
    for g, line in zip(m, links):
        file = g["file"]
        p = root / "dist" / file
        require(
            digest(p) == g["sha256"] and f"/{file},policy={g['policy']}," in line,
            "订阅校验 " + file,
        )
        ls = p.read_text().splitlines()
        require(len(ls) == g["count"] > 0, "空订阅")
        for l in ls:
            t, x, *ext = l.split(",")
            require(
                t in [S, K, D, IP, "GEOIP"]
                and ext == (["no-resolve"] if t == IP else []),
                l,
            )
            require((t, x) not in seen, "重复 " + l)
            seen.add((t, x))
            rr.append(R(t, x, g["policy"], file))
    require(rr[-1].t == "GEOIP" and len(rr) == len(seen), "GEOIP")
    return localdata + rr, local


def verify(root, fl, a, counts):
    out = root / "reports"
    r, local = readback(root)
    old = Domains(fl)
    new = Domains(r)
    v = Domains(sorted(a, key=lambda z: -len(z.x)))

    def sample(ls):
        return {z.x for z in ls if z.t in (S, D)} | {
            "probe." + z.x for z in ls if z.t == S
        }

    has_finance_guard = (
        "AND,((DOMAIN-SUFFIX,itunes.apple.com),(DOMAIN-KEYWORD,-buy.itunes.apple.com)),海外金融与支付"
        in local
    )

    def win(x):
        if (
            has_finance_guard
            and x.endswith(".itunes.apple.com")
            and new.first(x).p != "REJECT"
            and "-buy.itunes.apple.com" in x
        ):
            return R(K, "-buy.itunes.apple.com", "海外金融与支付", "local")
        return new.first(x)

    baseline = sample([z for z in fl if z.src != "F27"])
    extra = sample(a)
    tests = read("tests/expected.json")
    missed = {x: win(x).p for x, y in tests.items() if win(x).p != y}
    require(not missed, str(missed))
    require(len(baseline) > 45000, "源样本数")
    subs = {z.x for z in r if z.t == S}
    for z in r:
        if z.t not in (S, D):
            continue
        hits = new.hits(z.x)
        if z.t == S:
            hits = [h for h in hits if h.t != D]
        require(hits and hits[0].p == z.p, "遮蔽 " + str(z) + " " + str(hits[:2]))
    domains = []
    diff = []
    trans = Counter()
    cases = Counter()
    for x in sorted(baseline | extra | sample(r) | set(tests)):
        o = old.first(x)
        n = win(x)
        vv = v.first(x)
        category = (
            "双侧"
            if x in baseline and x in extra
            else "原样本"
            if x in baseline
            else "V5"
            if x in extra
            else "补充"
        )
        row = [
            x,
            category,
            o.p,
            o.src,
            vv.p if vv.src != "FINAL" else "-",
            n.p,
            n.src,
            n.x,
        ]
        domains.append(row)
        if o.p != n.p:
            why = (
                "V5 细分"
                if vv.src != "FINAL"
                else "具体域优先"
                if n.t in (D, S)
                else "关键词范围调整"
            )
            if n.p == "REJECT":
                why = "明确拒绝优先"
            if o.p == "REJECT":
                why = "原拒绝被放行"
            diff.append(row + [why])
            trans[o.p, n.p] += 1
            cases[category] += 1
    head = "样本|来源|FlClash|原命中|V5组|融合|新文件|新条件"
    table(out / "domains.tsv", head, domains)
    table(out / "changes.tsv", head + "|原因", diff)
    table(
        out / "transitions.tsv",
        "原策略|新策略|样本",
        [(x, y, n) for (x, y), n in trans.most_common()],
    )
    table(
        out / "v5.tsv",
        "V5行|类型|值|V5组|原策略|新策略|命中规则",
        [
            [z.src, z.t, z.x, z.p, old.first(z.x).p, win(z.x).p, win(z.x).src]
            for z in a
            if z.t == S
        ],
    )
    ipold = Nets(fl)
    ipnew = Nets(r)
    iprows = []
    nums = set()
    for z in fl + a:
        if z.t not in (IP, V6):
            continue
        net = ipaddress.ip_network(z.x, strict=False)
        for x in [int(net.network_address), int(net.broadcast_address)]:
            for num in [x - 1, x, x + 1]:
                if 0 <= num < 2**net.max_prefixlen:
                    nums.add((net.version, num))
    for ver, num in sorted(nums):
        x = str((ipaddress.IPv4Address if ver == 4 else ipaddress.IPv6Address)(num))
        u, w = ipold.hits(x), ipnew.hits(x)

        def pp(z):
            return z[0].p if z else "GEOIP/FINAL"

        iprows.append([x, pp(u), pp(w), w[0].src if w else "-", pp(u) != pp(w)])
    table(out / "ip.tsv", "边界样本|原策略|新策略|新来源|变化", iprows)
    require(
        all(
            ipnew.hits(x)[0].p == p
            for x, p in [
                ("10.72.25.1", "DIRECT"),
                ("1.1.1.1", "家宽出口"),
                ("::1", "REJECT"),
            ]
        ),
        "IP",
    )
    require(not any(row[2] == "REJECT" for row in diff), "拒绝退化")
    require(all(win(z.x).p == "REJECT" for z in a if z.p == "06"), "06")
    require(
        sum("(PROTOCOL,UDP)" in l and l.endswith(",DIRECT") for l in local) == 545,
        "UDP",
    )
    from detail import detail

    detail(root, fl, a, r, old, new, win, baseline, domains, iprows)
    summary = dict(
        files=len(list((root / "dist").glob("*"))),
        rules=len(r),
        remote=sum(z.src != "local" for z in r),
        local=len(local),
        baseline=len(baseline),
        v5=len(extra),
        samples=len(domains),
        changes=len(diff),
        cases=cases,
        conflicts=counts,
        ip=len(iprows),
        ipchanges=sum(x[-1] for x in iprows),
        tests=len(tests),
    )
    dump(out / "summary.json", summary)
    print(summary)
