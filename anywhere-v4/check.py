"""Offline, read-only check for the Anywhere V4 binding table. No socket or VPN."""
import argparse
import ipaddress
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULE = ROOT / 'Anywhere-v4.amod'
HOME, SG, REGION, FAST, DIRECT, BLOCK = 'home', 'sg', 'regional', 'fast', 'direct', 'reject'
ACTIONS = [HOME]*4 + [SG, REGION] + [FAST]*4 + [DIRECT, BLOCK]
SERVICES = {'ChatGPT': HOME, 'Claude': HOME, 'X': HOME, 'Google': HOME, 'TikTok': HOME,
            'YouTube': FAST, 'Telegram': FAST, 'Netflix': FAST, 'Spotify': FAST}
# Independently chosen destinations, including child/parent and shared-host cases.
CASES = {
    HOME: """chatgpt.com ws.chatgpt.com api.openai.com files.oaiusercontent.com
        api.anthropic.com claude.ai accounts.google.com gemini.google.com
        x.com api.tiktok.com www.tiktokv.com discord.com paypal.com api.stripe.com
        buy.itunes.apple.com p99-buy.itunes.apple.com pay.apple.com ping0.cc
        api.ipify.org 24.199.123.28 199.59.148.8
        login.microsoftonline.com account.microsoft.com challenges.cloudflare.com copilot-proxy.githubusercontent.com
        www.medium.com www.qwen.ai www.qwenlm.ai finance-app.itunes.apple.com
        sandbox.itunes.apple.com p37-buy.itunes.apple.com www.apple.com.cn.invalid
        www.icloud.com.cn.invalid notapple.com.cn notpixabay.com notbilivideo.net
        unlisted.githubusercontent.com bucket.s3.amazonaws.com unknown.cdn.invalid
        www.google.com www.gstatic.com suggestqueries.google.com
        encrypted-tbn0.gstatic.com www.google.com.hk www.google.co.jp
        unlisted-merchant.invalid api.tcloudbasegateway.com.invalid
        shop.notyouzan.com.invalid gateway.example.invalid
        www.paypal.com checkout.stripe.com""",
    SG: """trae.ai api.trae.ai trae-api-sg.mchost.guru icube-api-sg.tiktok-row.net
        ide-us.tiktok-row.net p16-market-sg.ibyteimg.com tosv.tiktokd.org
        icube-api.bytedance.net solo-web.tiktok-row.net""",
    REGION: 'www.binance.com www.okx.com api.bybit.com',
    FAST: """r1---sn-example.googlevideo.com youtubei.googleapis.com yt3.ggpht.com
        edgedl.me.gvt1.com gvt2.com www.youtube.com i.ytimg.com dl.google.com
        fonts.googleapis.com fonts.gstatic.com github.com codeload.github.com
        release-assets.githubusercontent.com huggingface.co registry-1.docker.io
        aws.amazon.com go.dev golang.org gcr.io cloudcone.com.cn miro.medium.com
        fast.com speed.cloudflare.com mensura.cdn-apple.com www.speedtest.net
        www.disneyplus.com nflxvideo.net 155.133.224.2
        www.macrumors.com www.theguardian.com www.9to5mac.com apnews.com
        arxiv.org en.wikibooks.org www.wikidata.org www.pixabay.com www.freepik.com
        mixkit.co www.svgrepo.com www.openstreetmap.org www.edx.org
        www.swift.org www.blender.org www.ffmpeg.org static.crates.io dl.k8s.io
        download.docker.com registry.k8s.io repo.anaconda.com cdn.kernel.org
        dlcdn.apache.org download.swift.org mirror.ctan.org podbean.com
        www.dailymotion.com www.bandcamp.com www.plex.tv tv.apple.com
        www.alibabacloud.com""",
    DIRECT: """account.apple.com appleid.cdn-apple.com idmsa.apple.com gsa.apple.com
        appleid.apple.com swcdn.apple.com www.icloud.com push.apple.com
        bytedapm.com snssdk.com www.bilibili.com weixin.qq.com aliyuncs.com
        api.ys7.com ezvizcloud.com douyin.com 192.168.5.1 10.3.2.1
        www.apple.com.cn www.icloud.com.cn www.apple.com support.apple.com
        p01-storage.icloud.com.cn p01.apzones.com configuration.apple.com
        oscdn.apple.com swdownload.apple.com gc.apple.com music.apple.com
        apps.apple.com podcasts.apple.com www.wechatpay.cn wxlivecdn.com
        mmbizurl.cn sns-img.xhscdn.net xhsrcdn.com api.biliapi.com
        i0.hdslb.com cn-test.bilivideo.net www.sina.com mail.126.com
        p3.vlabimg.com static.doubaocdn.com vzuu.com www.qianwen.com
        www.aliyun.com open.ys7.com home.mi.com mitvos.com www.miwifi.com
        www.gitee.com www.36kr.com www.ithome.com www.baidustatic.com
        mp.weixin.qq.com servicewechat.com wx.qlogo.cn mmbiz.qpic.cn
        wx.tenpay.com pay.weixin.qq.com weixinbridge.com wxcloudrun.com
        wxgateway.com wxmpurl.cn tcloudbaseapp.com
        mobilegw.alipay.com render.alipay.com auth.alipay.com mclient.alipay.com
        applet.alipay.com mdn.alipayobjects.com gw.alipayobjects.com alipay.com.cn alipaydns.com
        shop.hybrid.alipay-eco.com demo.api.tcloudbasegateway.com demo.storage.tcloudbase.com
        demo.webapps.tcloudbase.com demo.service.tcloudbase.com demo.sh.run.tcloudbase.com
        demo.ap-shanghai.tcb-api.tencentcloudapi.com demo.tcb.qcloud.la
        demo.cos.ap-shanghai.myqcloud.com api.next.bspapp.com api.bspapp.com
        demo.api-hz.cloudbasefunction.cn u.object.cloudrun.cloudbaseapp.cn demo.normal.cloudstatic.cn
        open.youzan.com uic.youzan.com up.yzcdn.cn cdn2.weimob.com
        qr.qmai.cn open.keruyun.com upload.qbox.me
        wxpbase.chinaums.com gateway.95516.com www.allinpay.com pay.fuiou.com
        vsi-api.shouqianba.com www.huifu.com open.lianlianpay.com www.jdpay.com
        kyfw.12306.cn m.dianping.com www.meituan.com www.sf-express.com
        www.haidilao.com api.jdl.com www.ele.me www.sankuai.com
        www.diditaxi.com.cn web.qunarcdn.com static.c-ctrip.com www.sf.cn
        apis.map.qq.com restapi.amap.com webapi.amap.com api.map.baidu.com
        is1-ssl.mzstatic.com gspe12-cn-ssl.ls.apple.com apple-maps.cn
        upload.example.oss-cn-hangzhou.aliyuncs.com up-z0.qiniup.com
        iovip-z1.qiniuio.com static.obs.cn-east-3.myhuaweicloud.com
        photos.obs.cn-north-4.myhuaweicloud.com""",
    BLOCK: """adservice.google.com doubleclick.net googleadservices.com
        googlesyndication.com app-measurement.com ads.bilibili.com gdt.qq.com
        adash.man.aliyuncs.com mask.icloud.com mask-h2.icloud.com
        2001:b28:f23f::1 2604:f20::1 2001:db8::1
        cpro.baidustatic.com adashx.m.taobao.com ads3-normal-lq.zijieapi.com
        ad.amap.com optimus-ads.amap.com
        e.qq.com pgdt.gtimg.cn""",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_module():
    lines = [s.strip() for s in MODULE.read_text(encoding='utf-8').splitlines()
             if s.strip() and not s.strip().startswith(('#', '//'))]
    require(lines[:2] == ['[Module]', 'name = Anywhere V4'] and
            lines[2].startswith('description = '), 'module header')
    sections = '\n'.join(lines[3:]).split('[Routing]\n')
    require(len(sections) == 13 and sections[0] == '', 'expected 12 routing sets only')
    standalone = sorted(ROOT.glob('*.arrs'))
    require(len(standalone) == 12, 'expected 12 standalone .arrs files')
    seen, custom, groups = set(), [], []
    for i, block in enumerate(sections[1:]):
        path = standalone[i]
        require(path.name.startswith(f'{i+1:02}-'), path.name)
        require(path.read_text(encoding='utf-8').strip() == block.strip(),
                f'{path.name} differs from module section {i+1}')
        name, seed, *rules = block.splitlines()
        require(name.startswith(f'name = {i+1:02} ') and 0 < len(rules) <= 100000, name)
        require(seed == f'routing = {max(0, i-9)}', name + ' routing')
        for line in rules:
            require(re.fullmatch(r'[0-3], [a-z0-9./:-]+', line) and line not in seen, line)
            seen.add(line)
            kind, value = int(line[0]), line[3:]
            if kind < 2:
                require(ipaddress.ip_network(value).version == (4, 6)[kind], line)
            elif kind == 2:
                require(len(value) <= 253 and all(re.fullmatch(
                    r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', l) for l in value.split('.')), line)
            custom.append((kind, value, ACTIONS[i]))
            groups.append((kind, value, i+1))
    # Check group selection separately: different groups can share one exit.
    group_for = matcher(groups, None, fallback=None)
    for number, hosts in {
        1: 'chatgpt.com copilot-proxy.githubusercontent.com www.google.com suggestqueries.google.com',
        2: 'x.com www.tiktok.com',
        3: 'pay.apple.com p99-buy.itunes.apple.com',
        4: 'ping0.cc', 5: 'trae.ai', 6: 'api.bybit.com',
        7: 'www.docker.com k8s.io swift.org gradle.org www.macrumors.com',
        8: 'download.docker.com dl.k8s.io download.swift.org downloads.gradle.org',
        9: 'tv.apple.com www.bandcamp.com',
        10: 'speed.cloudflare.com',
        11: ('www.apple.com.cn www.icloud.com.cn baidustatic.com servicewechat.com '
             'mobilegw.alipay.com shop.api-hz.cloudbasefunction.cn demo.api.tcloudbasegateway.com '
             'up.yzcdn.cn wxpbase.chinaums.com qr.qmai.cn restapi.amap.com api.map.baidu.com '
             'apis.map.qq.com demo.obs.cn-east-3.myhuaweicloud.com'),
        12: 'cpro.baidustatic.com mask.icloud.com',
    }.items():
        for host in hosts.split():
            require(group_for(host) == number, f'wrong custom group for {host}')
    # These must remain outside custom suffixes. Built-in country rules are separate.
    for host in ('unlisted-merchant.invalid', 'api.tcloudbasegateway.com.invalid',
                 'up-na0.qiniup.com', 'demo.obs.ap-southeast-1.myhuaweicloud.com'):
        require(group_for(host) is None, f'unexpected custom route for {host}')
    return custom


def service_rules(path):
    """Only the read-only bundled Rules.db, never the user profile or assignments."""
    db = sqlite3.connect(path.resolve().as_uri() + '?mode=ro&immutable=1', uri=True)
    try:
        rows = list(db.execute('SELECT source,type,value FROM rules'))
    finally:
        db.close()
    require(set(SERVICES).union({'CN'}) <= {s for s, _, _ in rows}, 'missing services or CN')
    for source, kind, value in rows:
        if source == 'CN':
            yield 3, kind, value, DIRECT
        elif source in SERVICES:
            yield (2 if source in ('Google', 'TikTok') else 0), kind, value, SERVICES[source]


def matcher(custom, db_path, fallback=HOME):
    # Explicit built-ins, explicit module, neutral services, then CN.
    tiers = [({}, {}, []) for _ in range(4)]
    rows = [(1, k, v, dest) for k, v, dest in custom]
    if db_path:
        rows.extend(service_rules(db_path))
    for tier, kind, value, dest in rows:
        suffix, keyword, networks = tiers[tier]
        if kind < 2:
            networks.append((ipaddress.ip_network(value, strict=False), dest))
        elif kind in (2, 3):
            table = suffix if kind == 2 else keyword
            table.setdefault(value.lower(), set()).add(dest)
    for _, _, networks in tiers:
        networks.sort(key=lambda item: -item[0].prefixlen)

    def match(host):
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        labels = host.lower().split('.')
        for suffix, keyword, networks in tiers:
            if address:
                for net, dest in networks:
                    if address in net:
                        return dest
            else:
                for i in range(len(labels)):
                    targets = suffix.get('.'.join(labels[i:]))
                    if targets:
                        require(len(targets) == 1, 'ambiguous suffix ' + host)
                        return next(iter(targets))
                hits = [k for k in keyword if k in host.lower()]
                if hits:
                    longest = max(map(len, hits))
                    targets = set().union(*(keyword[k] for k in hits if len(k) == longest))
                    require(len(targets) == 1, 'ambiguous keyword ' + host)
                    return next(iter(targets))
        return fallback
    return match


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--db', type=Path, help='Anywhere bundled Rules.db')
    args = cli.parse_args()
    custom = read_module()
    match = matcher(custom, args.db)
    suffixes = [(v, d) for k, v, d in custom if k == 2]
    cases = [(h, d) for d, hosts in CASES.items() for h in hosts.split()]
    if args.db:
        cases.extend((h, FAST) for h in ('telegram.org', '149.154.160.1', 'netflix.com', 'spotify.com'))
        cases.append(('unlisted-service.invalid', HOME))
    checks = suffixes + [('probe.' + h, d) for h, d in suffixes] + cases
    errors = []
    for host, expected in checks:
        actual = match(host)
        if actual != expected:
            errors.append(f'{host} expected {expected}, got {actual}')
    print(f'12 groups, {len(custom)} rules, {len(suffixes)} suffixes + subdomains, '
          f'{len(cases)} cases, builtins={bool(args.db)}, mismatches={len(errors)}')
    if errors:
        raise SystemExit('\n'.join(errors))


if __name__ == '__main__':
    main()
