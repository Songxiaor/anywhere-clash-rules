"""Offline route tests for an explicit V5 binding plan, never the active VPN."""
import argparse
import hashlib
import ipaddress
import json
import sqlite3
from collections import Counter
from pathlib import Path

import build
import refresh
import watch
from build import GROUPS, ROOT, require

# The app stores these choices outside the subscription. A neutral match uses
# the chosen default (home). Unrecognised hosts must be distinguished from it.
SERVICES = dict(ChatGPT='home', Claude='home', X='home', Telegram='fast',
                Spotify='fast', YouTube='fast', Google=None, TikTok=None, Netflix=None)
# Minimal test doubles for CI. --db replaces all doubles with the app bundle.
FIXTURES = [
    ('CN', 3, 'aliyun'), ('CN', 2, 'windows.net'), ('CN', 2, 'qiniup.com'),
    ('CN', 2, 'aliyuncs.com'), ('CN', 2, 'myqcloud.com'),
    ('Netflix', 2, 'us-west-2.amazonaws.com'), ('Google', 3, 'google'),
    ('ChatGPT', 3, 'openai'), ('ChatGPT', 2, 'chatgpt.com'),
    ('Claude', 2, 'claude.ai'), ('TikTok', 3, 'tiktok'),
    ('X', 2, 'x.com'), ('Telegram', 0, '149.154.160.0/20'),
    ('Spotify', 2, 'spotify.com'), ('YouTube', 2, 'youtube.com'),
]


def services(path):
    if not path:
        return FIXTURES
    db = sqlite3.connect(path.resolve(strict=True).as_uri()+'?mode=ro&immutable=1', uri=True)
    try:
        rows = db.execute('SELECT source,type,value FROM rules').fetchall()
    finally:
        db.close()
    require(set(SERVICES) | {'CN'} <= {s for s, _, _ in rows}, 'unexpected service database')
    return rows


class Index:
    def __init__(self):
        self.suffix, self.keyword, self.network = {}, {}, {4: {}, 6: {}}

    def add(self, kind, value, action):
        if kind < 2:
            net = ipaddress.ip_network(value, strict=False)
            table = self.network[net.version].setdefault(net.prefixlen, {})
            key = int(net.network_address)
        elif kind in (2, 3):
            table = self.suffix if kind == 2 else self.keyword
            key = value.lower()
        else:
            return
        table.setdefault(key, set()).add(action)

    @staticmethod
    def one(host, actions):
        require(len(actions) == 1, f'ambiguous route {host} -> {actions}')
        return next(iter(actions))

    def find(self, host, addr):
        if addr is not None:
            table = self.network[addr.version]
            for n in sorted(table, reverse=True):
                shift = (32 if addr.version == 4 else 128) - n
                hit = table[n].get((int(addr) >> shift) << shift)
                if hit:
                    return self.one(host, hit)
        else:
            labels = host.split('.')
            for n in range(len(labels)):
                hit = self.suffix.get('.'.join(labels[n:]))
                if hit:
                    return self.one(host, hit)
            keys = [k for k in self.keyword if k in host]
            if keys:
                length = max(map(len, keys))
                hits = set().union(*(self.keyword[k] for k in keys if len(k) == length))
                return self.one(host, hits)
        return None


class Router:
    def __init__(self, custom, rows, mainland=False):
        self.built, self.custom, self.neutral, self.country = [Index() for _ in range(4)]
        for service, kind, value in rows:
            if mainland and service == 'CN':
                self.country.add(kind, value, 'direct')
            elif service in SERVICES:
                target = SERVICES[service]
                tier = self.built if target else self.neutral
                tier.add(kind, value, target or 'home')
        for kind, value, group in custom:
            self.custom.add(kind, value, group)

    def route(self, host):
        host = host.rstrip('.').lower()
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            ip = None
        group = self.custom.find(host, ip)
        if (action := self.built.find(host, ip)):
            return action, group, 'builtin'
        if group:
            return GROUPS[group][3], group, 'custom'
        for name, tier in [('neutral', self.neutral), ('CN', self.country)]:
            if (action := tier.find(host, ip)):
                return action, None, name
        return 'home', None, 'fallback'


def read_dist(path):
    require({f.name for f in path.glob('*.arrs')} == {g[0] for g in GROUPS.values()},
            'expected exactly 12 subscription files')
    result = []
    for group, (name, title, initial, _, _) in GROUPS.items():
        raw = (path / name).read_bytes()
        require(raw == (ROOT / 'dist' / name).read_bytes(), f'{name} content mismatch')
        label, seed, *rules = raw.decode('utf8').splitlines()
        require(label == f'name = {group:02} {title}' and seed == f'routing = {initial}', name)
        result.extend((*build.parse(row), group) for row in rules)
    return result


def run(path, db, mainland=False):
    build.build(check=True)
    docs = watch.read_baseline()
    custom = read_dist(path)
    router = Router(custom, services(db), mainland)
    errors, counts = [], Counter()
    fallbacks = []
    def expect(category, host, target, group=None, explicit=False):
        actual, picked, tier = router.route(host)
        counts[category] += 1
        if (target != actual or (group is not None and picked != group)
                or (explicit and picked is None)):
            errors.append(f'{category} {host}: want {target}/{group}, got {actual}/{picked} ({tier})')
        if tier == 'fallback' and category.startswith('official'):
            fallbacks.append(host)

    for kind, value, group in custom:
        target = GROUPS[group][3]
        if kind == 2:
            for h in (value, 'probe.' + value):
                expect('domain', h, target, group)
        elif kind < 2:
            net = ipaddress.ip_network(value)
            for ip in dict.fromkeys((net.network_address, net.broadcast_address)):
                expect('CIDR', str(ip), target, group)
        else:
            expect('keyword', 'p37-buy.itunes.apple.com', 'home', group)

    regression = json.loads((ROOT/'tests/regression.json').read_text())
    for target, hosts in regression.items():
        for h in hosts:
            expect('regression', h, target)
    require(counts['regression'] == 274, 'truncated regression file')

    fast = {'formulae.brew.sh', 'raw.githubusercontent.com', 'registry.npmjs.org',
            'antigravity-hub-auto-updater-974169037036.us-central1.run.app',
            'antigravity-cli-auto-updater-974169037036.us-central1.run.app'}
    for vendor, doc in docs.items():
        for pattern in doc['hosts']:
            h = pattern.replace('*', 'probe')
            expect('official-'+vendor, h, 'fast' if pattern in fast else 'home',
                   explicit=True)
    require(not fallbacks, f'unexpected official fallback {fallbacks}')
    for ip in refresh.check()[1]:
        expect('voice', str(ip), 'home', 1)
    regions = json.loads((ROOT/'tests/cloud-regions.json').read_text())
    for target, hosts in regions.items():
        require(len(hosts) == (23 if target == 'direct' else 31), 'region fixture missing')
        for h in hosts:
            expect('cloud-'+target, 'demo-1234567890.'+h, target, 11 if target == 'direct' else 2)
    sentinels = {
        1: 'ws.chatgpt.com files.oaiusercontent.com api.anthropic.com gemini.google.com '
           'api.githubcopilot.com api2.cursor.sh agent-stores.s3.us-east-1.amazonaws.com '
           'agent-stores.s3.amazonaws.com api.x.ai www.perplexity.ai api.siliconflow.com '
           'qwen.ai generativelanguage.googleapis.com aistudio.google.com notebooklm.google.com',
        2: 'www.google.com www.google.com.hk suggestqueries.google.com accounts.google.com '
           'auth.cloud.google github.com api.github.com accounts.spacexsi.com humb.apple.com '
           'us-central1-aiplatform.googleapis.com',
        3: 'x.com www.tiktok.com', 4: 'js.stripe.com pay.apple.com p99-buy.itunes.apple.com',
        5: 'trae.ai solo-web.tiktok-row.net',
        6: 'www.okx.com bybit.com api.bybit.com api.bytick.com bycsi.com '
           'bitget.com api.bitget.com bitgetapps.com infini.money www.infini.money '
           'auth.infini.money help.infini.money developer.infini.money',
        7: 'www.docker.com speed.cloudflare.com fast.com', 8: 'codeload.github.com '
           'dl.google.com registry.npmjs.org release-assets.githubusercontent.com',
        9: 'www.youtube.com youtubei.googleapis.com r2.googlevideo.com netflix.com',
        10: 'push.apple.com account.apple.com apple-maps.cn 192.168.5.1 home.local',
        11: 'api.siliconflow.cn open.bigmodel.cn kimi.com chat.deepseek.com www.doubao.com '
            'servicewechat.com mobilegw.alipay.com wxpbase.chinaums.com restapi.amap.com '
            'demo.api.tcloudbasegateway.com shop.api-hz.cloudbasefunction.cn',
        12: 'mask.icloud.com adservice.google.com gdt.qq.com 2001:db8::1',
    }
    for group, names in sentinels.items():
        for h in names.split():
            expect('group', h, GROUPS[group][3], group)
    for h in ('notopenai.example', 'claudette.example', 'antigravity.example',
              'api.openai.com.evil.example', 'api.openai.com.test.cn', 'notdouyin.example',
              'servicewechat.com.example', 'api.tcloudbasegateway.com.invalid',
              'notapple.com.cn', 'notinfini.money', 'infini.money.example',
              'notbybit.com', 'bitget.com.invalid',
              'www.google.com.invalid', 'custom.us-west-2.amazonaws.com'):
        target, group, _ = router.route(h)
        require(group is None and target == 'home', f'unexpected custom or direct match {h}')
        counts['negative'] += 1
    # The CN built-in contains a raw 'aliyun' substring. No suffix should
    # match this unrelated name. Keep the system-level limitation visible.
    fake = 'ali.oss-cn-hangzhou.aliyuncs.com.invalid'
    require(router.route(fake) == (('direct', None, 'CN') if mainland else ('home', None, 'fallback')),
            'Unexpected change in country matcher, review country bypass advice')
    counts['country-control'] += 1
    for h in ('up-na0.qiniup.com', 'demo.obs.ap-southeast-1.myhuaweicloud.com',
              'demo.myqcloud.com', 'probe.blob.core.windows.net'):
        expect('shared-cloud', h, 'home', 2)
    require(router.route('unknown-merchant.invalid') == ('home', None, 'fallback'),
            'unmatched target must use the home default')
    counts['fallback'] += 1
    print('CN bypass:', mainland, 'Database:', hashlib.sha256(db.read_bytes()).hexdigest() if db else 'minimal CI fixtures')
    print('12 groups,', len(custom), 'rules, checks:', dict(counts))
    print('Official hostname patterns relying on default:', len(fallbacks), sorted(fallbacks))
    if errors:
        raise ValueError(f'{len(errors)} route mismatches\n'+'\n'.join(errors[:30]))
    print('PASS', sum(counts.values()), 'route assertions, 0 mismatches')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--db', type=Path, help='Read-only Anywhere bundle Rules.db')
    cli.add_argument('--dist', type=Path, default=ROOT/'dist', help='Optionally test downloaded files')
    args = cli.parse_args()
    for mainland in (False, True):
        run(args.dist, args.db, mainland)
