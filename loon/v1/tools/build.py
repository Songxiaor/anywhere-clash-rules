"""Merge the two snapshots without contacting GitHub or a proxy client."""

from core import *

pol = read("config/policies.json")
overrides = read("config/overrides.json")
targets = {
    "01": "AI 综合",
    "02": "身份认证",
    "03": "海外社交",
    "04": "海外金融与支付",
    "05": "TRAE",
    "06": "REJECT",
    "07": "海外普通",
    "08": "大流量下载",
    "09": "海外影音",
    "10": "Apple 服务",
    "11": "DIRECT",
    "12": "REJECT",
}
ai = {"ChatGPT", "Claude", "Gemini", "Grok", "Copilot"}


def convert(r, prior):
    g, x = r.p, r.x
    p = targets[g]
    if r.t == IP:
        p = {
            "01": ("ChatGPT" if x.endswith("/32") else "AI 综合"),
            "03": "X",
            "08": "大流量下载",
            "10": "DIRECT",
            "11": "DIRECT",
        }[g]
    elif g == "01":
        if prior in ai:
            p = prior
        else:
            for match, y in [
                ("chatgpt|openai[.]com$|oaistatic|oaiusercontent", "ChatGPT"),
                ("claude|anthropic", "Claude"),
                (
                    "gemini|googleapis[.]com$|[.]google$|[.]google[.]com$|ai.google.dev",
                    "Gemini",
                ),
                ("copilot", "Copilot"),
                ("grok|^x[.]ai$", "Grok"),
            ]:
                if re.search(match, x):
                    p = y
                    break
    elif g == "03" and prior in ["X", "TikTok", "Telegram"]:
        p = prior
    elif g == "07" and prior in [
        "Telegram",
        "海外开发",
        "IP 检测与测速",
        "前置 · 联通优选",
        "家宽出口",
        "Apple 服务",
    ]:
        p = prior
    elif g == "09" and prior in ["Netflix", "YouTube"]:
        p = prior
    elif g == "10" and (prior == "DIRECT" or x in ["local", "lan", "home.arpa"]):
        p = "DIRECT"
    return r._replace(p=p)


def bucket(r):
    x, p, s = r.x, r.p, r.src
    if p == "REJECT":
        if s.startswith("V06"):
            return "02-Crypto"
        if "/BlockHttpDNS:" in s:
            return "03-HTTPDNS"
        if "/AdvertisingLite:" in s:
            return "60-Advertising"
        if "/CnAppAd:" in s:
            return "61-China-Advertising"
        return "01-Security"
    if p == "DIRECT":
        if r.t == "GEOIP" or x == "cn":
            return "90-China"
        if re.search("cloud|aliyun|myqcloud|alicdn|qcloud|tencentcos", x):
            return "81-China-Cloud"
        return "80-China-Apps"
    if p == "ChatGPT" and r.t == IP:
        return "16-AI-Voice"
    if p == "身份认证" and x.endswith(".apple.com"):
        return "07-Apple-Account"
    if p == "海外影音" and ("spotify" in x or "Spotify" in s):
        return "35-Spotify"
    if p == "大流量下载" and re.search("github|cdn|steam|[.]msft|download", x):
        return "22-Software-CDN"
    return next(k for k, v in pol.items() if v == p)


def choose(rs):
    f = next((r for r in rs if r.src.startswith("F")), None)
    v = next((r for r in rs if r.src.startswith("V")), None)
    reject = next((r for r in rs if r.p == "REJECT"), None)
    if f and f.src in ("F20", "F21"):
        return f, "原微信 DNS 明确直连早于 HTTPDNS 拦截"
    if reject:
        return reject, "明确拒绝保留"
    if rs[0].x in overrides and rs[0].t in [S, D]:
        return (v or f or rs[0])._replace(p=overrides[rs[0].x]), "已指定例外"
    if v and v.t == IP and f and f.p in ["DIRECT", "Claude", "家宽出口"]:
        return f, "保留原明确 IP 出口"
    if v and f and f.p in ai and v.src.startswith("V08"):
        return f, "保留原 AI 服务专属出口"
    if v and f and v.src.startswith("V07"):
        return f, "原专属服务优先于通用海外"
    if v:
        return v, "V5 业务归类"
    return rs[0], "FlClash 原序首项"


def v5key(rows):
    return any(z.src.startswith("V") for z in rows)


def guard_rows(rules, allow):
    suffix = {x for t, x in allow if t == S}
    exact = {x for t, x in allow if t == D}
    return sorted(
        z
        for z in rules
        if z.p == "REJECT"
        and (
            z.t == K
            or z.t in (D, S)
            and (
                z.x in exact
                or any(h in suffix for h in suffixes(z.x))
                or (z.t == S and any(x.endswith("." + z.x) for x in exact))
            )
        )
    )


def build(root):
    for sub in ["dist", "reports", "templates"]:
        (root / sub).mkdir()
    out = root / "reports"
    fl, a = load()
    idx = Domains(fl)

    def prior(x):
        hit = idx.first(x)
        return hit.p if hit.src != "FINAL" else None

    converted = [convert(r, prior(r.x)) for r in a]
    allrows = fl + converted
    for x, p in overrides.items():
        if not any(r.t in (S, D) and r.x == x for r in allrows):
            allrows.append(R(S, x, p, "override"))
    by = defaultdict(list)
    audit = []
    pairs = []
    selected = {}
    notes = {}
    for r in allrows:
        by[r.key].append(r)
    for key, rs in by.items():
        r, why = choose(rs)
        if key == (K, "openai"):
            why = "隔离宽泛 openai 关键词，仅保留明确域名"
        else:
            selected[key] = r
        if (
            not v5key(rs)
            and key[0] in (D, S)
            and r.p != "REJECT"
            and r.x not in overrides
        ):
            h = next((u for u in idx.hits(r.x) if key[0] == D or u.t != D), None)
            if h and h.p != r.p and h.p != "REJECT" and h.t != K:
                pairs.append(
                    ["原顺序保护", *r, *h, h.p, "保留原先首命中，避免拆分改变出口"]
                )
                r = r._replace(p=h.p)
                selected[key] = r
                why = "保留原先首命中"
        notes[key] = why
        for z in rs:
            audit.append([z.src, *key, z.p, r.p if key in selected else "隔离", why])
        for z in rs[1:]:
            pairs.append(
                ["同键" if z.p != rs[0].p else "同键同策略", *rs[0], *z, r.p, why]
            )
    # Explicit blocking takes precedence even over a more specific commercial route.
    domains = [r for r in selected.values() if r.t in (S, D, K)]
    ads = Domains([r for r in domains if r.p == "REJECT"])
    for r in domains:
        if r.t == K or r.p == "REJECT":
            continue
        hit = next((h for h in ads.hits(r.x) if h.t != D or r.t == D), None)
        if hit:
            pairs.append(["拒绝覆盖", *r, *hit, "REJECT", "保留已有拦截，抑制被覆盖项"])
            del selected[r.key]
            notes[r.key] = "被拒绝覆盖"
    # Keep matching local rules minimal. Do not emit v6 routes masked by the local guard.
    local = [
        "[Rule]",
        "PROCESS-NAME,WeChat,DIRECT",
        read("inputs/fl/main.json")[1],
        read("inputs/fl/main.json")[2],
    ]
    localkeys = set()
    levels = {}
    buckets = defaultdict(list)
    ipparents = {}
    ordered = sorted(selected.values(), key=lambda r: (r.t != S, r.x.count("."), r.x))
    for r in ordered:
        t, x, p, src = r
        if (
            t == V6
            or t == "PROCESS-NAME"
            or t == "IP-ASN"
            or (
                t == IP
                and (
                    src.startswith("V10:")
                    or src in ["F4", "F5", "F6", "F7", "F8", "F15", "F16", "F17", "F18"]
                )
            )
        ):
            localkeys.add(r.key)
            if t == V6:
                if x != "::/0":
                    pairs.append(
                        [
                            "IPv6 守卫",
                            *r,
                            *selected[V6, "::/0"],
                            "CN 直连 / 其他拒绝",
                            "保留本地前置守卫，原细项不可达",
                        ]
                    )
            elif x != "WeChat":
                local.append(
                    f"{t},{x},{p}" + (",no-resolve" if t in [IP, "IP-ASN"] else "")
                )
    # Rank from broad to specific. Every cross-policy child must have an earlier file.
    for r in ordered:
        if r.t not in (S, D):
            continue
        level = 0
        for h in suffixes(r.x):
            parent = selected.get((S, h))
            if not parent or parent == r:
                continue
            if parent.p != r.p:
                pairs.append(["域名包含", *r, *parent, r.p, "具体域名在父域之前"])
            level = max(level, levels[parent.key] + int(bucket(r) > bucket(parent)))
        levels[r.key] = level
    ips = sorted(
        [r for r in selected.values() if r.t == IP],
        key=lambda r: ipaddress.ip_network(r.x, strict=False).prefixlen,
    )
    for r in ips:
        n = ipaddress.ip_network(r.x, strict=False)
        level = 0
        for k in range(n.prefixlen):
            parent = ipparents.get(n.supernet(new_prefix=k))
            if parent:
                if parent.p != r.p:
                    pairs.append(
                        [
                            "网段包含",
                            *r,
                            *parent,
                            parent.p if parent.key in localkeys else r.p,
                            "本地优先，否则较窄前缀优先",
                        ]
                    )
                level = max(level, levels[parent.key] + int(bucket(r) > bucket(parent)))
        ipparents[n] = r
        levels[r.key] = level
    keys = [r for r in selected.values() if r.t == K]
    for r in selected.values():
        if r.t in [D, S]:
            for h in keys:
                if h.x in r.x and h.p != r.p:
                    pairs.append(
                        [
                            "关键词交叉",
                            *r,
                            *h,
                            h.p if h.p == "REJECT" else r.p,
                            "拒绝关键词先行，其余以明确域名优先",
                        ]
                    )
    for r in selected.values():
        if r.key in localkeys:
            continue
        rank = 50 - levels.get(r.key, 0)
        if r.t == K:
            rank = 20 if r.p == "REJECT" else 80
        if r.t == K and r.x == "-buy.itunes.apple.com":
            dest_key = r.key
            localkeys.add(dest_key)
            continue
        if r.t == IP:
            rank = 50 - levels[r.key]
        if r.t == "GEOIP":
            rank = 99
        if r.t in [D, S] and r.p == "REJECT":
            rank = 20 - levels[r.key]
        if r.t == IP and r.p == "REJECT":
            rank = 20 - levels[r.key]
        group = bucket(r)
        require(pol[group] == r.p, group)
        buckets[f"{rank:02d}-{group}.list"].append(r)
    # Preserve CnApp UDP exemptions and explicit camera exceptions.
    udp = "OR,((PROTOCOL,UDP),(PROTOCOL,QUIC),(PROTOCOL,STUN))"
    cn = (ROOT / "inputs/fl/CnApp.list").read_text().splitlines()
    allow = [tuple(l.split(",")) for l in cn] + [
        (S, x) for x in ["ys7.com", "ezviz.com", "ezvizlife.com"]
    ]
    guard = guard_rows(list(selected.values()), allow)
    for z in guard:
        local.append(f"{z.t},{z.x},REJECT")
    local.append(
        "AND,((DOMAIN-SUFFIX,itunes.apple.com),(DOMAIN-KEYWORD,-buy.itunes.apple.com)),海外金融与支付"
    )
    table(
        out / "udp-guard.tsv",
        "类型|条件|来源|处理",
        [[z.t, z.x, z.src, "本地拒绝先于 UDP 例外，远程保留同策略"] for z in guard],
    )
    for z in sorted(selected.values()):
        if (
            z.t in (D, S)
            and z.p not in ("DIRECT", "REJECT")
            and any((S, h) in allow for h in suffixes(z.x))
        ):
            local.append(f"AND,(({udp}),({z.t},{z.x})),REJECT")
    for l in cn:
        if ads.first(l.split(",")[1]).p == "REJECT":
            continue
        local.append(f"AND,(({udp}),({l})),DIRECT")
    for x in ["ys7.com", "ezviz.com", "ezvizlife.com"]:
        local.append(f"AND,(({udp}),(DOMAIN-SUFFIX,{x})),DIRECT")
    local += [udp + ",REJECT", "FINAL,家宽出口"]
    (root / "templates/local-rule.conf").write_text("\n".join(local) + "\n")
    rem = ["[Remote Rule]"]
    manifest = []
    dest = {}
    for file, rr in sorted(buckets.items()):
        path = root / "dist" / file
        path.write_text(
            "".join(
                f"{r.t},{r.x}" + (",no-resolve" if r.t == IP else "") + "\n" for r in rr
            )
        )
        for r in rr:
            dest[r.key] = file
        manifest.append(
            dict(file=file, policy=rr[0].p, count=len(rr), sha256=digest(path))
        )
        rem.append(
            f"https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/loon/v1/dist/{file},policy={rr[0].p},tag={file[:-5]},enabled=true"
        )
    (root / "templates/remote-rule.conf").write_text("\n".join(rem) + "\n")
    dump(out / "manifest.json", manifest)
    table(
        out / "provenance.tsv",
        "来源|类型|内容|初始策略|同键裁决|依据|最终位置",
        [
            row
            + [
                dest.get(
                    (row[1], row[2]),
                    "本地守卫或本地规则"
                    if (row[1], row[2]) in localkeys
                    else notes[row[1], row[2]],
                )
            ]
            for row in audit
        ],
    )
    table(
        out / "conflicts.tsv",
        "类型|条件A|值A|策略A|来源A|条件B|值B|策略B|来源B|两者之间优先策略|裁决理由",
        pairs,
    )
    return fl, a, Counter(row[0] for row in pairs)
