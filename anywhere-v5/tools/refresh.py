"""Refresh OpenAI's public voice IPv4 endpoints without changing any live clients."""
import argparse
import hashlib
import ipaddress
import json
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://openai.com/chatgpt-voice.json'
RULES = ROOT / 'sources/ai/01-voice.txt'
REPORT = ROOT / 'reports/voice.json'
MAX_BYTES = 512 * 1024
MIN_COUNT, MAX_COUNT = 100, 4096


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError('unexpected redirect from OpenAI')


def fetch():
    request = Request(URL, headers={'Accept': 'application/json, application/octet-stream'})
    with build_opener(NoRedirect()).open(request, timeout=25) as response:
        if response.status != 200 or response.url != URL:
            raise ValueError('unexpected voice response')
        return response.read(MAX_BYTES + 1)


def parse_time(value):
    if not isinstance(value, str):
        raise ValueError('missing creationTime')
    stamp = datetime.fromisoformat(value)
    if not stamp.tzinfo or stamp > datetime.now(timezone.utc) + timedelta(hours=1):
        raise ValueError('invalid or future creationTime')
    return stamp


def parse_prefixes(raw):
    if not isinstance(raw, list) or not MIN_COUNT <= len(raw) <= MAX_COUNT:
        raise ValueError('unexpected voice prefix count')
    addresses = set()
    for item in raw:
        if not isinstance(item, dict) or set(item) != {'ipv4Prefix'}:
            raise ValueError('unknown prefix format')
        prefix = item['ipv4Prefix']
        if not isinstance(prefix, str) or not prefix.endswith('/32'):
            raise ValueError('expected IPv4 /32')
        ip = ipaddress.IPv4Address(prefix[:-3])
        if not ip.is_global or ip.is_multicast or ip.is_reserved:
            raise ValueError('expected globally routable unicast addresses')
        addresses.add(ip)
    if len(addresses) < MIN_COUNT:
        raise ValueError('too few distinct voice endpoints')
    return addresses


def render(stamp, addresses):
    rules = ''.join(f'0, {ip}/32\n' for ip in sorted(addresses)).encode('ascii')
    report = dict(source=URL, creationTime=stamp, count=len(addresses),
                  sha256=hashlib.sha256(rules).hexdigest())
    return rules, (json.dumps(report, indent=2) + '\n').encode('ascii')


def check():
    raw, metadata = RULES.read_bytes(), REPORT.read_bytes()
    stamp = json.loads(metadata)['creationTime']
    parse_time(stamp)
    addresses = parse_prefixes([{'ipv4Prefix': line.removeprefix('0, ')}
                                for line in raw.decode('ascii').splitlines()])
    if (raw, metadata) != render(stamp, addresses):
        raise ValueError('voice rules and metadata disagree')
    return stamp, addresses


def replace_file(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        staged = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            staged.chmod(0o644)
            staged.replace(path)
        finally:
            staged.unlink(missing_ok=True)


def update(payload):
    if len(payload) > MAX_BYTES:
        raise ValueError('voice download too large')
    data = json.loads(payload)
    stamp = data['creationTime']
    timestamp = parse_time(stamp)
    addresses = parse_prefixes(data['prefixes'])
    if REPORT.exists() or RULES.exists():
        previous_stamp, old = check()
        previous = parse_time(previous_stamp)
        if timestamp < previous or (timestamp == previous and old != addresses):
            raise ValueError('obsolete or inconsistent voice snapshot')
        if len(old ^ addresses) * 5 > len(old):
            raise ValueError('voice changes exceed 20%, manual review required')
        if old == addresses and timestamp == previous:
            return
    rules, metadata = render(stamp, addresses)
    replace_file(RULES, rules)
    replace_file(REPORT, metadata)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='verify local files offline')
    args = parser.parse_args()
    if not args.check:
        update(fetch())
    created, ips = check()
    print(f'OpenAI voice verified: {len(ips)} IPv4 hosts, snapshot {created}')
