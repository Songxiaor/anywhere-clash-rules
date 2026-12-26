"""Review changes to vendor endpoint tables. Never edits any routing rules."""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASELINE = Path(__file__).resolve().parents[1] / 'reports/endpoints.json'
URLS = {
    'openai': 'https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps',
    'copilot': 'https://docs.github.com/en/copilot/reference/copilot-allowlist-reference',
    'claude': 'https://code.claude.com/docs/en/network-config',
    'antigravity': 'https://antigravity.google/docs/business/networking/',
}
SENTINELS = {
    'openai': {'*.chatgpt.com', '*.oaiusercontent.com', 'ws.chatgpt.com'},
    'copilot': {'github.com', 'api.github.com', '*.githubcopilot.com', 'ai.azure.com'},
    'claude': {'api.anthropic.com', 'platform.claude.com', 'mcp-proxy.anthropic.com'},
    'antigravity': {'accounts.google.com', 'aiplatform.googleapis.com', 'cloudcode-pa.googleapis.com'},
}
LIMIT = 5 * 1024 * 1024
HOST = re.compile(r'(?:[a-z0-9*-]+\.)+[a-z]{2,24}')


class Body(HTMLParser):
    """Collect visible list and table cells. Ignore embedded JS, links and navigation."""
    def __init__(self):
        super().__init__()
        self.items, self.rows = [], []
        self.target = None
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'nav', 'footer', 'template'):
            self.skip += 1
        if self.skip:
            return
        if tag == 'tr':
            self.rows.append([])
        elif tag in ('td', 'li'):
            self.target = tag
            self.text = []
        elif tag == 'br':
            self.handle_data(' ')

    def handle_data(self, text):
        if not self.skip and self.target:
            self.text.append(text)

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'nav', 'footer', 'template'):
            self.skip = max(0, self.skip - 1)
        if not self.skip and tag == self.target:
            text = ''.join(self.text).strip().lower()
            if tag == 'li':
                self.items.append(text)
            elif self.rows:
                self.rows[-1].append(text)
            self.target = None


def validate(service, hosts):
    missing = SENTINELS[service] - set(hosts)
    if missing or not 12 <= len(hosts) <= 250:
        raise ValueError(f'{service}: unexpected endpoint list, count={len(hosts)}, missing={sorted(missing)}')
    if hosts != sorted(set(hosts)) or not all(HOST.fullmatch(h) and len(h) <= 253 for h in hosts):
        raise ValueError(f'{service}: invalid endpoint snapshot')


def extract(service, html):
    body = Body()
    body.feed(html)
    body.close()
    index = int(service in ('openai', 'antigravity'))
    cells = [r[index] for r in body.rows if len(r) > index]
    if service == 'openai':
        cells.extend(x for x in body.items if HOST.fullmatch(x))
    hosts = set()
    for cell in cells:
        for token in re.split(r'[,\s]+', cell):
            host = re.sub(r'^(?:https?|wss)://', '', token).split('/')[0].split(':')[0]
            if HOST.fullmatch(host):
                hosts.add(host)
    result = sorted(hosts)
    validate(service, result)
    return result


class SameHost(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        dest = urlsplit(newurl)
        if dest.scheme != 'https' or dest.netloc != urlsplit(req.full_url).netloc:
            raise ValueError('unexpected redirect host')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(service):
    req = Request(URLS[service], headers={'Accept': 'text/html', 'Accept-Language': 'en-US',
                                          'User-Agent': 'Anywhere-Endpoint-Monitor/1.0'})
    with build_opener(SameHost()).open(req, timeout=30) as response:
        data = response.read(LIMIT + 1)
        if response.status != 200 or len(data) > LIMIT:
            raise ValueError('document unavailable or oversized')
    return extract(service, data.decode())


def read_baseline():
    data = json.loads(BASELINE.read_text(encoding='utf-8'))
    if set(data) != set(URLS):
        raise ValueError('missing or extra source')
    for service, url in URLS.items():
        if data[service]['source'] != url:
            raise ValueError(f'{service}: source mismatch')
        validate(service, data[service]['hosts'])
    return data


def run(check=False, snapshot=False):
    previous = {} if snapshot else read_baseline()
    if check:
        for name in previous:
            print(name, len(previous[name]['hosts']))
        return 0
    current = {}
    failed = False
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {k: pool.submit(fetch, k) for k in URLS}
        for service, job in jobs.items():
            try:
                hosts = job.result()
            except Exception as exc:
                print(f'{service}: {URLS[service]} failed: {exc}', file=sys.stderr)
                failed = True
                continue
            current[service] = {'source': URLS[service], 'hosts': hosts}
            print(service, len(hosts))
            if not snapshot and previous[service]['hosts'] != hosts:
                old = set(previous[service]['hosts'])
                print(f'{service}: review {URLS[service]}')
                print('Added', sorted(set(hosts) - old))
                print('Removed', sorted(old - set(hosts)))
                failed = True
    if snapshot and not failed:
        BASELINE.write_text(json.dumps(current, indent=2) + '\n', encoding='utf-8')
    return int(failed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='verify saved evidence offline')
    mode.add_argument('--snapshot', action='store_true', help='manual baseline update, review diff before committing')
    args = parser.parse_args()
    sys.exit(run(args.check, args.snapshot))
