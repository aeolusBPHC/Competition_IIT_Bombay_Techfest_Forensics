"""Fetch or verify the hash-pinned ARC-DVS PNG subset; never load tensor files."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import time
import urllib.request
import zlib
from http.client import HTTPException
from pathlib import Path

DEFAULT_MANIFEST = Path(__file__).resolve().parents[1] / "reports/examples/jetson_orin_nano/dataset_manifest.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def member_path(root: Path, member: dict) -> Path:
    path = (root / member["path"]).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Sample path escapes destination")
    return path


def verify_samples(root: Path, manifest: dict) -> dict[str, str]:
    expected = {member["path"] for member in manifest["members"]}
    actual = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    if actual != expected:
        raise ValueError(f"Sample inventory mismatch: missing={expected - actual}, extra={actual - expected}")
    hashes = {}
    for member in manifest["members"]:
        path = member_path(root, member)
        if path.stat().st_size != member["size_bytes"] or digest(path) != member["sha256"]:
            raise ValueError(f"Sample hash/size mismatch: {member['path']}")
        hashes[member["path"]] = member["sha256"]
    return hashes


def fetch_range(url: str, start: int, length: int, total: int) -> bytes:
    end = start + length - 1
    # Distinct query keys also keep intermediary caches from confusing ranges.
    request = urllib.request.Request(
        f"{url}?range_start={start}&range_end={end}",
        headers={"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                if response.status != 206 or response.headers.get("Content-Range") != f"bytes {start}-{end}/{total}":
                    raise ValueError("Server did not return the requested archive byte range")
                data = response.read(length + 1)
            if len(data) != length:
                raise ValueError("Incomplete archive byte range")
            return data
        except (OSError, HTTPException, ValueError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("No archive response")


def decode_member(data: bytes, member: dict) -> bytes:
    if len(data) != member["header_size"] + member["compressed_size"]:
        raise ValueError("ZIP member range has the wrong length")
    fields = struct.unpack("<4s5H3L2H", data[:30])
    signature, _, flags, method = fields[:4]
    name_size, extra_size = fields[-2:]
    header_size = 30 + name_size + extra_size
    name = data[30:30 + name_size].decode("utf-8" if flags & 0x800 else "cp437")
    if (signature != b"PK\x03\x04" or flags & 1 or method != member["compression"]
            or name != member["archive_member"] or header_size != member["header_size"]):
        raise ValueError("ZIP local header does not match the pinned member")
    payload = data[header_size:]
    if method == 8:
        decoder = zlib.decompressobj(-15)
        raw = decoder.decompress(payload, member["size_bytes"] + 1)
        if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            raise ValueError("Invalid or oversized ZIP compressed payload")
    elif method == 0:
        raw = payload
    else:
        raise ValueError("Unsupported ZIP compression")
    if (len(raw) != member["size_bytes"] or f"{zlib.crc32(raw):08x}" != member["crc32"]
            or hashlib.sha256(raw).hexdigest() != member["sha256"]):
        raise ValueError("Downloaded member failed size, CRC or SHA-256 verification")
    return raw


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify-only", action="store_true", help="Verify all pinned files offline")
    args = parser.parse_args(argv)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    archive = manifest["archive"]
    if not args.verify_only:
        for member in manifest["members"]:
            target = member_path(args.output, member)
            if target.exists():
                if target.stat().st_size != member["size_bytes"] or digest(target) != member["sha256"]:
                    raise ValueError(f"Refusing to replace changed sample: {target}")
                print(f"[cached] {member['path']}", flush=True)
                continue
            data = fetch_range(archive["url"], member["header_offset"],
                               member["header_size"] + member["compressed_size"], archive["size_bytes"])
            raw = decode_member(data, member)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(raw)
            print(f"[fetched] {member['path']}", flush=True)
    hashes = verify_samples(args.output, manifest)
    print(f"Verified {len(hashes)} original PNGs against the pinned SHA-256 manifest.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
