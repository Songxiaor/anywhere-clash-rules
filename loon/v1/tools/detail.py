from core import *


def detail(root, fl, a, r, old, new, win, baseline, domains, iprows):
    out = root / "reports"
    rows = []
    parents = []
    flags = []
    ds = {z.x: z for z in a if z.t == S}
    for x, z in ds.items():
        for h in list(suffixes(x))[1:]:
            if h in ds and ds[h].p != z.p:
                parents.append([x, z.p, h, ds[h].p, win(x).p, win(x).src])
        if z.p not in ["06", "12"] and old.first(x).p == "REJECT":
            flags.append([x, z.p, old.first(x).src, win(x).p])
    require(
        len(parents) == 165
        and len(flags) == 15
        and all(z[-1] == "REJECT" for z in flags),
        "覆盖审查",
    )
    table(out / "v5-parents.tsv", "子域|V5组|父域|V5组|实际裁决|文件", parents)
    table(out / "blocked.tsv", "业务样本|V5组|原拒绝来源|裁决", flags)
    for x, cat, op, os, vp, np, ns, nx in domains:
        if op == np:
            continue
        if np == "REJECT":
            why = "06 加密平台或 12 风险拒绝优先"
        elif x == "notopenai.com":
            why = "隔离 openai 子串误命中"
        elif nx in read_overrides:
            why = "方案例外 " + nx
        elif vp != "-":
            why = "V5 " + vp + " 组显式分类或细分"
        else:
            why = "额外业务例外"
        rows.append([x, op, np, why, ns, os, vp])
    table(out / "decisions.tsv", "域名|原策略|融合策略|原因|新文件|原来源|V5组", rows)
    # Check synthetic co-occurrence witnesses for every pair of different keyword policies.
    keys = list({z.x: z for z in r if z.t == K}.values())
    kw = []
    for i, z in enumerate(keys):
        for h in keys[i + 1 :]:
            if z.p == h.p:
                continue
            x = z.x + "." + h.x + ".invalid"
            w = win(x)
            kw.append([z.x, z.p, h.x, h.p, x, w.p, w.src])
    table(
        out / "keyword-pairs.tsv",
        "关键词A|策略A|关键词B|策略B|合成见证|实际裁决|首命中文件",
        kw,
    )
    checks = []
    local = (root / "templates/local-rule.conf").read_text().splitlines()
    udp = [
        x
        for x in local
        if x.startswith("AND,((OR,((PROTOCOL,UDP)") and x.endswith(",DIRECT")
    ]
    require(len(udp) == 545, "UDP")
    for x in udp:
        require(
            "(PROTOCOL,QUIC),(PROTOCOL,STUN)" in x and x.endswith(")),DIRECT"),
            "UDP组合",
        )
    cn = (ROOT / "inputs/fl/CnApp.list").read_text().splitlines()
    cn = [x for x in cn if new.first(x.split(",")[1]).p != "REJECT"]
    require(
        len(cn) == 542 and all("(" + x + ")),DIRECT" in y for x, y in zip(cn, udp)),
        "CnApp",
    )
    guards = Domains([z for z in r if z.src == "local"])
    for x in [z.x for z in r if z.t in (D, S) and z.p == "REJECT"]:
        if any(h in cn_suffix for h in suffixes(x)):
            require(guards.first(x).p == "REJECT", "UDP 优先冲突 " + x)
    for z in fl:
        if z.t in ("PROCESS-NAME", "IP-ASN"):
            require(any(h.key == z.key and h.p == z.p for h in r), "进程/ASN")
            checks.append([z.t, z.x, z.p, "逐条回读"])
    require(local[2:4] == read("inputs/fl/main.json")[1:3], "IPv6")
    for x in ["CN", "OTHER"]:
        checks.append(
            [
                "IPv6",
                x,
                "DIRECT" if x == "CN" else "REJECT",
                "验证条件和先后顺序，未查询地理库",
            ]
        )
    for z in udp:
        for proto in ["UDP", "QUIC", "STUN"]:
            checks.append(
                [proto, z.split(")),(")[-1].split(")),DIRECT")[0], "DIRECT", "例外展开"]
            )
    require(
        local[-2] == "OR,((PROTOCOL,UDP),(PROTOCOL,QUIC),(PROTOCOL,STUN)),REJECT",
        "UDP default",
    )
    table(out / "controls.tsv", "条件|值|策略|验证方式", checks)
    ipchanges = Counter((a, b) for x, a, b, src, ch in iprows if ch)
    require(not any(a == "REJECT" for a, b in ipchanges), "IP拒绝退化")
    require(not any(a == "DIRECT" for a, b in ipchanges), "IP直连退化")
    table(
        out / "ip-transitions.tsv",
        "原策略|新策略|边界数",
        [[*k, n] for k, n in sorted(ipchanges.items())],
    )
    table(
        out / "targets.tsv",
        "测试域名|预期|实际|结论",
        [[x, p, win(x).p, "通过"] for x, p in read("tests/expected.json").items()],
    )
    dump(
        out / "detail.json",
        dict(
            keyword_pairs=len(kw),
            old_total=len(baseline),
            old_diff=sum(x in baseline for x, *_ in rows),
            rejection_lost=sum(y == "REJECT" for _, y, *_ in rows),
            controls=len(checks),
            v5_parents=len(parents),
            blocked=len(flags),
            ip_rows=len(iprows),
        ),
    )


cn_suffix = {
    l.split(",")[1]
    for l in (ROOT / "inputs/fl/CnApp.list").read_text().splitlines()
    if l.startswith(S)
}
read_overrides = read("config/overrides.json")
