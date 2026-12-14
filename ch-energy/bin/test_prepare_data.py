"""Exercise publication without Docker, network access or a browser key."""

import gzip
import json
from pathlib import Path
import tempfile
import unittest

from prepare_data import prepare


class PrepareDataTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name)
        self.public = self.source / 'shared' / 'data'
        for name in ('facilities', 'production', 'trade'):
            data = json.dumps([{'name': name}]).encode()
            (self.source / f'{name}.json.gz').write_bytes(gzip.compress(data))
        (self.source / 'last-update.txt').write_text('2026-12-12')
        (self.source / 'geocode-cache.txt').write_text('private')

    def snapshot(self):
        return {f.name: f.read_bytes() for f in self.public.iterdir()}

    def test_only_public_files_and_both_encodings(self):
        prepare(self.source, self.public)
        files = self.snapshot()
        self.assertEqual(files.pop('last-update.txt'), b'2026-12-12')
        for name in ('facilities', 'production', 'trade'):
            plain = files.pop(f'{name}.json')
            self.assertEqual(plain, gzip.decompress(files.pop(f'{name}.json.gz')))
            self.assertEqual(json.loads(plain), [{'name': name}])
        self.assertFalse(files)

    def test_bad_last_dataset_keeps_previous_publication(self):
        prepare(self.source, self.public)
        before = self.snapshot()
        (self.source / 'last-update.txt').write_text('2026-12-13')
        (self.source / 'facilities.json.gz').write_bytes(gzip.compress(b'[1]'))
        for bad_data in (b'not gzip', gzip.compress(b'[]'), gzip.compress(b'{')):
            (self.source / 'trade.json.gz').write_bytes(bad_data)
            with self.assertRaises((ValueError, OSError)):
                prepare(self.source, self.public)
            self.assertEqual(self.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
