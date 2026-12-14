"""Prepare the public map data without exposing the importer's work directory."""

import gzip
import json
from datetime import date
from pathlib import Path
import shutil
import sys
import tempfile


def prepare(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        pending = Path(temporary)
        for name in ('facilities', 'production', 'trade'):
            archive = source / f'{name}.json.gz'
            if not archive.is_file():
                raise SystemExit(f'Missing {archive}. Run make import to populate app/data.')
            # Keep the plain and precompressed representations in sync.
            gz = pending / archive.name
            shutil.copyfile(archive, gz)
            plain = pending / f'{name}.json'
            with gzip.open(gz, 'rb') as stream, plain.open('wb') as out:
                shutil.copyfileobj(stream, out)
            with plain.open(encoding='utf-8') as stream:
                values = json.load(stream)
            if not isinstance(values, list) or not values:
                raise ValueError(f'Expected nonempty data in {archive}')
        stamp = 'last-update.txt'
        updated = date.fromisoformat((source / stamp).read_text().strip())
        # Validate all inputs first. Replace complete files, then update the date.
        destination.mkdir(exist_ok=True)
        for path in pending.iterdir():
            path.chmod(0o644)
            path.replace(destination / path.name)
        marker = pending / stamp
        marker.write_text(updated.isoformat())
        marker.chmod(0o644)
        marker.replace(destination / stamp)


if __name__ == '__main__':
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
