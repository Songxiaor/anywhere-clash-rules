"""Fetch the pinned Anywhere 3.0 (444) rules snapshot for tests outside Git.

The two official macOS packages listed by resource.anywhere-proxy.com/appcast.xml
contain a byte-identical copy of the iOS bundle's database. Never run or extract
the application, and never use a newer database implicitly.
"""
import argparse
import hashlib
import io
import os
import sys
import tempfile
from http.client import HTTPException
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import BadZipFile, ZipFile

PACKAGES = (
    ('3.1-27', 30066617, '207d13a91cb3ea70aae8e729b6c51dbc6182dbeebd359e46b4340883e2845208'),
    ('3.1-25', 29894292, '9ab7271d493cb280b07f9ec03ba2a10422ef1f2910719de7e0b47ffa1d7cbc79'),
)
ENTRY = 'Anywhere.app/Contents/Resources/AnywhereRules_AnywhereRules.bundle/Contents/Resources/Rules.db'
DB_SIZE = 3567616
DB_SHA256 = '4689b746952405404b87d284ab8d71d9bd5dda9fe5c3b79b7e1f41691f7ff272'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError('unexpected redirect from the package server')


def verify(data, size, digest, label):
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'{label} size or SHA-256 mismatch')


def download():
    for version, size, digest in PACKAGES:
        url = f'https://resource.anywhere-proxy.com/Anywhere-{version}.zip'
        try:
            req = Request(url, headers={'User-Agent': 'Anywhere-Rules-Test/1.0', 'Accept': '*/*'})
            with build_opener(NoRedirect()).open(req, timeout=90) as response:
                if response.status != 200 or response.url != url:
                    raise ValueError('unexpected package response')
                package = response.read(size + 1)
            verify(package, size, digest, version)
            with ZipFile(io.BytesIO(package)) as archive:
                if archive.getinfo(ENTRY).file_size != DB_SIZE:
                    raise ValueError('unexpected Rules.db size')
                with archive.open(ENTRY) as source:
                    db = source.read(DB_SIZE + 1)
            verify(db, DB_SIZE, DB_SHA256, 'embedded Rules.db')
        except (OSError, HTTPException, ValueError, BadZipFile, KeyError) as exc:
            print(f'Anywhere {version}: {exc}', file=sys.stderr)
            continue
        print(f'Verified official package {version}')
        return db
    raise RuntimeError('No verified package available')


def destination(path):
    if not path.is_absolute() or path.name != 'Rules.db' or path.is_symlink():
        raise ValueError('use an absolute path to a temporary Rules.db, without a symlink')
    target = path.resolve()
    roots = [Path('/tmp'), Path(tempfile.gettempdir())]
    if os.environ.get('RUNNER_TEMP'):
        roots.append(Path(os.environ['RUNNER_TEMP']))
    if not any(target.is_relative_to(root.resolve()) for root in roots):
        raise ValueError('Rules.db must be in a temporary directory')
    if (target.is_relative_to(Path(__file__).resolve().parents[2])
            or any((d / '.git').exists() for d in target.parents)):
        raise ValueError('Rules.db must be outside any checkout')
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    dest = destination(parser.parse_args().output)
    if dest.exists():
        if not dest.is_file() or dest.stat().st_size != DB_SIZE:
            raise ValueError('refusing to replace an existing file')
        verify(dest.read_bytes(), DB_SIZE, DB_SHA256, 'existing Rules.db')
    else:
        db = download()
        dest.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as out:
            out.write(db)
        verify(dest.read_bytes(), DB_SIZE, DB_SHA256, 'saved Rules.db')
    print(f'Rules.db SHA-256 {DB_SHA256}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(str(error))
