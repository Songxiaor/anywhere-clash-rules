"""Fetch all twelve canonical main-branch URLs and replay tests on their bytes."""
import argparse
import hashlib
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, build_opener

import build
import check
import refresh


def fetch(item):
    name, expected = item
    url = build.BASE + name
    request = Request(url, headers={'User-Agent': 'Anywhere-V5-Subscription-Check/1.0'})
    with build_opener(refresh.NoRedirect()).open(request, timeout=25) as response:
        content = response.read(len(expected)+1)
        build.require(response.status == 200 and response.url == url, name)
        build.require(content == expected, f'{name} has not propagated or differs from this commit')
    return content


def verify(directory, retries):
    files = {p.name: data for p, data in build.build(check=True).items() if p.suffix == '.arrs'}
    todo = files.copy()
    for attempt in range(retries+1):
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {k: pool.submit(fetch, (k, v)) for k, v in todo.items()}
            for name, future in futures.items():
                try:
                    content = future.result()
                except Exception as err:
                    print(name, 'pending:', err)
                    continue
                (directory/name).write_bytes(content)
                print('HTTP 200', name, hashlib.sha256(content).hexdigest())
                del todo[name]
        if not todo:
            return
        if attempt < retries:
            time.sleep(min(10 * (attempt+1), 60))
    raise RuntimeError(f'Unverified URLs: {sorted(todo)}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--db', type=Path)
    cli.add_argument('--retries', type=int, default=5)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        verify(Path(tmp), args.retries)
        for mainland in (False, True):
            check.run(Path(tmp), args.db, mainland)
