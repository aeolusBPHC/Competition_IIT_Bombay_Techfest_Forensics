"""Run existing media examination and gallery rendering on public Orin Nano captures."""
from __future__ import annotations

import argparse
import html
import importlib.metadata
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

from media.extractor import main as extract_media
from reporting.evidence_gallery import build_evidence_gallery
from tools.fetch_jetson_media_samples import DEFAULT_MANIFEST, digest, verify_samples


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Pinned samples directory")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, required=True, help="New results directory")
    parser.add_argument("--pdf", action="store_true", help="Also export using the existing optional PDF renderer")
    args = parser.parse_args(argv)
    source, output = args.input.resolve(), args.output.resolve()
    if output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("Keep output and source directories separate")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    before = verify_samples(source, manifest)
    output.mkdir(parents=True, exist_ok=False)
    report_path = output / "media_report.json"
    extract_media(["--input", str(source), "--output", str(report_path)])
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if {item["path"]: item["sha256"] for item in report["items"]} != before:
        raise ValueError("Extractor inventory/hashes do not match the pinned sources")
    if any(item["errors"] for item in report["items"]):
        raise ValueError("Media parser reported errors; inspect the partial report")
    fields = [item["metadata"].get("fields", {}) for item in report["items"]]
    limits = [
        "Capture hardware is attributed to the dataset paper, section 3.1.3; PNGs do not independently authenticate an Orin Nano.",
        "These are ten published PNG members (five classic frames and five accumulated event images), not a raw camera stream or full storage acquisition.",
        "Archive folder/file names are retained as labels, not interpreted as verified capture times or GPS coordinates.",
        "The source directory is examined in place and rehashed; this demo does not create acquisition custody records or a protected checkpoint.",
        "No flight log is paired with these images. No flight path, cross-modal alignment, neural detection, or trajectory forecast is inferred.",
        "No review findings means no applicable check was triggered with the available metadata; it does not establish authenticity or absence of alteration.",
        "Only selected ZIP members were downloaded. Their CRC and pinned SHA-256 values are verified; the publisher's full-archive MD5 was not verified.",
    ]
    summary = {
        "status": "complete", "generated_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_doi": manifest["dataset"]["doi"], "selection": manifest["selection"],
        "analysis": report["summary"], "source_integrity_verified_before_and_after": True,
        "verified_source_sha256": before,
        "images_with_capture_time": sum("capture_time_camera_clock" in f or "gps_utc_time" in f for f in fields),
        "images_with_make_or_model": sum("make" in f or "model" in f for f in fields),
        "pixel_sizes": sorted({tuple(item["metadata"]["raw"]["pixel_size"]) for item in report["items"]}),
        "parser_error_count": sum(len(item["errors"]) for item in report["items"]),
        "limits": limits,
        "environment": {"python": platform.python_version(), "Pillow": importlib.metadata.version("Pillow")},
    }
    html_path = output / "media_forensic_report.html"
    gallery = build_evidence_gallery(report, html_path, portable_media=True)
    dataset = manifest["dataset"]
    attribution = f"{dataset['title']} — {', '.join(dataset['creators'])}. CC BY 4.0. PNG bytes unchanged."
    observations = {
        "Images examined": report["summary"]["media_count"],
        "Source hashes verified before and after": len(before),
        "Classic / accumulated event images": "5 / 5",
        "Pixel dimensions": "1224 × 1024 (classic); 1280 × 720 (events)",
        "Images with GPS / drone telemetry": f"{report['summary']['with_position']} / {report['summary']['with_drone_telemetry']}",
        "Images with capture time / camera identity": f"{summary['images_with_capture_time']} / {summary['images_with_make_or_model']}",
        "Parser errors / extension mismatches": f"{summary['parser_error_count']} / {report['summary']['extension_mismatches']}",
        "Review findings": report["summary"]["anomaly_count"],
    }
    body = (
        '<!doctype html><html lang="en"><meta charset="utf-8"><title>Jetson Orin Nano public media examination</title>'
        '<style>body{font:16px/1.55 sans-serif;max-width:1100px;margin:36px auto;padding:0 20px;color:#172133}'
        'h1,h2{line-height:1.2}a{color:#1458a5}img{max-width:100%;height:auto}'
        '.evidence-gallery{display:grid;gap:24px}.evidence-card{border:1px solid #cbd5e1;padding:20px;break-inside:avoid}'
        '.hash,pre{overflow-wrap:anywhere;white-space:pre-wrap}span{margin-right:12px}table{border-collapse:collapse}'
        'td,th{border:1px solid #cbd5e1;padding:6px;text-align:left}</style><body>'
        '<h1>Jetson Orin Nano public media examination</h1>'
        '<p>Public coastal UAV images examined with the toolkit’s existing media extractor and evidence gallery.</p>'
        f'<p>{html.escape(attribution)} <a href="{html.escape(dataset["url"], quote=True)}">Dataset</a> · '
        f'<a href="{html.escape(dataset["capture_provenance_url"], quote=True)}">Capture provenance paper, §3.1.3</a></p>'
        '<h2>Observed results</h2><table>'
        + ''.join(f'<tr><th>{html.escape(key)}</th><td>{html.escape(str(value))}</td></tr>'
                  for key, value in observations.items())
        + '</table><h2>Scope and limits</h2><ul>'
        + ''.join('<li>' + html.escape(limit) + '</li>' for limit in limits)
        + '</ul><h2>Evidence gallery</h2>' + gallery + '</body></html>'
    )
    html_path.write_text(body, encoding="utf-8")
    if args.pdf:
        from reporting.pdf_export import export_pdf
        export_pdf(html_path)
    if verify_samples(source, manifest) != before:
        raise ValueError("Source images changed during examination")
    write_json(output / "dataset_manifest.json", manifest)
    write_json(output / "analysis_summary.json", summary)
    # This inventory describes the package, not a trusted custody checkpoint.
    artifacts = {}
    for path in sorted(output.rglob("*")):
        if path.is_file() and not path.name.endswith(".sha256"):
            artifacts[path.relative_to(output).as_posix()] = digest(path)
            if path.parent == output:
                Path(str(path) + ".sha256").write_text(f"{digest(path)}  {path.name}\n", encoding="utf-8")
    package_manifest = output / "demo_manifest.json"
    write_json(package_manifest, {"status": "complete", "source_integrity_reverified": True, "sha256": artifacts})
    Path(str(package_manifest) + ".sha256").write_text(f"{digest(package_manifest)}  {package_manifest.name}\n", encoding="utf-8")
    print(f"Complete. Open: {html_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
