"""Deterministic Anywhere v5 builder. Only Python's standard library is needed."""
import argparse
import hashlib
import ipaddress
import json
import re
from pathlib import Path

import refresh

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/'
# Stable ID, filename, display name, initial action, intended binding, minimum count.
GROUPS = {
    1: ('01-AI.arrs', 'AI 全平台', 0, 'home', 430),
    2: ('02-Auth-Google.arrs', '身份验证与 Google', 0, 'home', 70),
    3: ('03-Social.arrs', '海外社交与内容运营', 0, 'home', 100),
    4: ('04-Finance.arrs', '海外金融与支付', 0, 'home', 90),
    5: ('05-TRAE.arrs', 'TRAE', 0, 'sg', 23),
    6: ('06-Crypto.arrs', '加密资产平台', 0, 'regional', 62),
    7: ('07-Global.arrs', '海外普通与开发服务', 0, 'fast', 300),
    8: ('08-Download.arrs', '大流量与软件下载', 0, 'fast', 145),
    9: ('09-Media.arrs', '海外流媒体', 0, 'fast', 100),
    10: ('10-Apple-LAN.arrs', 'Apple 与局域网', 1, 'direct', 94),
    11: ('11-China.arrs', '国内应用与国内云', 1, 'direct', 830),
    12: ('12-Reject.arrs', '广告与风险拦截', 2, 'reject', 87),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse(line):
    require(re.fullmatch(r'[0-3], [a-z0-9./:-]+', line), f'Invalid rule {line!r}')
    kind, value = int(line[0]), line[3:]
    if kind < 2:
        network = ipaddress.ip_network(value, strict=True)
        require(network.version == (4 if kind == 0 else 6) and
                str(network) == value and (network.prefixlen or value == '::/0'), line)
    elif kind == 2:
        require(len(value) <= 253 and ('.' in value or value in ('lan', 'local')) and
                all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label)
                    for label in value.split('.')), line)
    else:
        require(value == '-buy.itunes.apple.com', 'unreviewed substring ' + value)
    return kind, value


def collect():
    by_group = {i: [] for i in GROUPS}
    seen = {}
    for path in sorted((ROOT / 'sources').rglob('*.txt')):
        require(re.fullmatch(r'\d\d-[a-z0-9-]+\.txt', path.name), path)
        group = int(path.name[:2])
        require(group in GROUPS and not path.is_symlink(), path)
        rows = path.read_text(encoding='utf8').splitlines()
        require(rows, f'empty source {path}')
        for line in rows:
            key = parse(line)
            require(key not in seen, f'duplicate {key} in {path} and {seen.get(key)}')
            seen[key] = path
            by_group[group].append(key)
    return by_group


def overrides(groups):
    # Cross-group parent/child pairs must be reviewed, even if both currently
    # point to the same node. Avoid quadratic scans over the voice /32 entries.
    index = {k: i for i, rules in groups.items() for k in rules}
    exceptions = []
    for (kind, value), child in index.items():
        if kind == 2:
            labels = value.split('.')
            parents = ['.'.join(labels[i:]) for i in range(1, len(labels))]
        elif kind < 2:
            net = ipaddress.ip_network(value)
            parents = [str(net.supernet(new_prefix=n)) for n in range(net.prefixlen)]
        else:
            continue
        for parent in parents:
            group = index.get((kind, parent))
            if group and group != child:
                exceptions.append(f'{group:02} {parent} -> {child:02} {value}')
    return sorted(exceptions)


def render():
    _, voice = refresh.check()
    groups = collect()
    review = (ROOT / 'tests/approved-overrides.txt').read_text().splitlines()
    actual = overrides(groups)
    require(actual == review, 'Review cross-group overrides: ' +
            repr(sorted(set(review).symmetric_difference(actual))[:12]))
    require(len(groups[1]) - len(voice) >= 330, 'AI static list unexpectedly short')
    outputs = {}
    inventory = []
    for i, (name, label, seed, target, minimum) in GROUPS.items():
        rows = groups[i]
        require(minimum <= len(rows) <= 100000, f'{name} unexpected length {len(rows)}')
        lines = [f'name = {i:02} {label}', f'routing = {seed}']
        lines += [f'{kind}, {value}' for kind, value in
                  sorted(rows, key=lambda kv: ((kv[0] - 2) % 4, kv[1]))]
        data = ('\n'.join(lines) + '\n').encode('utf8')
        outputs[ROOT / 'dist' / name] = data
        inventory.append(dict(file=name, url=BASE+name, target=target, rules=len(rows),
                              initial=seed, sha256=hashlib.sha256(data).hexdigest()))
    manifest = dict(total=sum(g['rules'] for g in inventory), groups=inventory)
    outputs[ROOT / 'reports/manifest.json'] = (json.dumps(manifest, indent=2)+'\n').encode()
    return outputs


def build(check=False):
    outputs = render()
    dist = ROOT / 'dist'
    extra = set(dist.glob('*.arrs')) - set(outputs)
    require(not extra, f'unexpected subscriptions {extra}')
    for path, data in outputs.items():
        if check:
            require(path.is_file() and path.read_bytes() == data, f'stale file {path.name}')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or path.read_bytes() != data:
                path.write_bytes(data)
    return outputs


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='read-only reproducibility check')
    args = parser.parse_args()
    files = build(args.check)
    print('12 verified outputs, rules:', json.loads(files[ROOT/'reports/manifest.json'])['total'])
