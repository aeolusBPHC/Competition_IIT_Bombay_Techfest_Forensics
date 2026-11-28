"""Verify the compact publication after Git LFS has hydrated binary files."""
from pathlib import Path
import hashlib
import json

def main():
    folder = Path(__file__).resolve().parent
    repo = folder.parents[2]
    manifest = json.loads((folder / 'publication_manifest.json').read_text())
    for name, expected in manifest['files'].items():
        path = repo / name
        if not path.resolve().is_relative_to(repo):
            raise SystemExit(f'Unsafe manifest path: {name}')
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
        if digest.hexdigest() != expected['sha256'] or path.stat().st_size != expected['size_bytes']:
            raise SystemExit(f'Integrity mismatch: {name}; fetch LFS objects if this is a pointer file.')
    print(f"Verified {len(manifest['files'])} published files, including the original log and 45 derivatives.")
    print('Detailed normalized JSON is omitted; its hash and size are recorded in the manifest.')
    print('This checks publication bytes, not the independent trust of a custody checkpoint.')

if __name__ == '__main__':
    main()
