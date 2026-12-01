"""Exercise pinned downloads and real-image media reporting without a network."""
import hashlib
import io
import json
import struct
import zipfile
import pytest

from tools import demonstrate_jetson_media as demo
from tools import fetch_jetson_media_samples as fetch


def test_zip_member_rejects_changed_bytes_and_identity():
    raw = b"original public image bytes" * 20
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as writer:
        writer.writestr("site/classic/im0.png", raw)
    with zipfile.ZipFile(archive) as reader:
        info = reader.infolist()[0]
    header = struct.unpack("<4s5H3L2H", archive.getvalue()[:30])
    header_size = 30 + header[-2] + header[-1]
    member = {"archive_member": info.filename, "header_size": header_size,
              "compressed_size": info.compress_size, "compression": info.compress_type,
              "size_bytes": len(raw), "crc32": f"{info.CRC:08x}",
              "sha256": hashlib.sha256(raw).hexdigest()}
    payload = archive.getvalue()[:header_size + info.compress_size]
    assert fetch.decode_member(payload, member) == raw
    with pytest.raises(ValueError, match="SHA-256"):
        fetch.decode_member(payload, {**member, "sha256": "0" * 64})
    with pytest.raises(ValueError, match="local header"):
        fetch.decode_member(payload, {**member, "archive_member": "other.png"})


def test_range_download_requires_partial_response(monkeypatch):
    class FullResponse:
        status = 200
        headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, *args):
            pytest.fail("Must reject full-archive response before reading its body")

    monkeypatch.setattr(fetch.urllib.request, "urlopen", lambda *args, **kwargs: FullResponse())
    monkeypatch.setattr(fetch.time, "sleep", lambda _: None)
    with pytest.raises(ValueError, match="byte range"):
        fetch.fetch_range("https://example.invalid/content", 10, 30, 1000)


def test_real_public_images_render_and_remain_unchanged(tmp_path):
    source = fetch.DEFAULT_MANIFEST.parent / "samples"
    manifest = json.loads(fetch.DEFAULT_MANIFEST.read_text())
    original = fetch.verify_samples(source, manifest)
    output = tmp_path / "results"
    assert demo.main(["--input", str(source), "--output", str(output)]) == 0
    summary = json.loads((output / "analysis_summary.json").read_text())
    assert summary["status"] == "complete"
    assert summary["analysis"]["by_kind"] == {"image": 10}
    assert summary["analysis"]["with_position"] == 0
    assert summary["images_with_capture_time"] == 0
    assert summary["parser_error_count"] == 0
    assert fetch.verify_samples(source, manifest) == original
    assets = list((output / "media_forensic_report_assets").iterdir())
    assert len(assets) == 10
    assert {fetch.digest(path) for path in assets} == set(original.values())
    text = (output / "media_forensic_report.html").read_text()
    assert text.count('<img class="evidence-image"') == 10
    assert "No flight log is paired" in text
    with pytest.raises(FileExistsError):
        demo.main(["--input", str(source), "--output", str(output)])


def test_offline_verification_rejects_extra_and_changed_files(tmp_path):
    path = tmp_path / "sample.png"
    path.write_bytes(b"original")
    manifest = {"members": [{"path": path.name, "size_bytes": 8, "sha256": fetch.digest(path)}]}
    assert fetch.verify_samples(tmp_path, manifest)
    extra = tmp_path / "unlisted.png"
    extra.write_bytes(b"extra")
    with pytest.raises(ValueError, match="inventory mismatch"):
        fetch.verify_samples(tmp_path, manifest)
    extra.unlink()
    path.write_bytes(b"modified")
    with pytest.raises(ValueError, match="hash/size mismatch"):
        fetch.verify_samples(tmp_path, manifest)
