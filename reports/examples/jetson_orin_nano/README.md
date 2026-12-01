# Public Jetson Orin Nano image demonstration

Ten original PNGs from the public **ARC-DVS Coastal Benchmark — Test split**
have been examined with the toolkit's existing `media.extractor` and
`reporting.evidence_gallery`. This example adds a media-only demonstration;
the main README's setup, flight processing, custody, and ML commands are unchanged.

## Open the results

- [Media forensic report PDF](run/media_forensic_report.pdf)
- [Portable HTML report](run/media_forensic_report.html) — keep its assets folder beside it.
- [Full extractor JSON](run/media_report.json) and [analysis summary](run/analysis_summary.json)
- [Dataset provenance and pinned source hashes](dataset_manifest.json)
- [Output integrity manifest](run/demo_manifest.json)
- [Validation record](validation.json)
- [Published file inventory](publication_manifest.json)
- [Original sample PNGs](samples)

| Observation | Result |
| --- | --- |
| Selection | Every `im0` PNG from all five recording folders and both image modalities |
| Images | 5 conventional FLIR frames + 5 accumulated Prophesee event images |
| Archive sites | Teresitas, Socorro, Jardin, Roques; original folder names retained |
| Dimensions | 1224 × 1024 conventional; 1280 × 720 event |
| Integrity | Ten source SHA-256 values verified before and after analysis; portable copies match |
| Parser errors / extension mismatches | 0 / 0 |
| Embedded GPS / drone telemetry | Absent |
| Embedded capture time / camera make or model | Absent |
| Metadata review findings | 0; limited by absent metadata |

This is a sample of the public test split's 1,230 PNGs, not a full-dataset
benchmark. No object detector or trajectory model is run. Event images are
published accumulated-event representations, not conventional photographs or
raw asynchronous event streams. The sample bytes are unchanged.

## Dataset and capture provenance

**Dataset:** Fernando Palacios, Ana Redondo Rodríguez, Hélder Rodríguez,
Salvador Domínguez-Durante, Daniel Sanz-Merodio, and Miguel López,
[ARC-DVS Coastal Benchmark — Test split](https://doi.org/10.5281/zenodo.17830310).
The record licenses the dataset under
[Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
Redistributed PNGs retain their original bytes, paths, and attribution here.

The authors' [paper, section 3.1.3](https://www.mdpi.com/1424-8220/26/21/7034),
describes a Jetson Orin Nano controlling FLIR Blackfly S and Prophesee EVK4
cameras and storing synchronized frames and raw event data aboard a DJI
Matrice 350 RTK. Hardware provenance comes from that publication, not from
an authenticated device identifier in these PNGs.

Folder names and frame numbers remain labels. They are not promoted to verified
capture dates, GPS positions, or proof of temporal alignment. The paper names
El Abrigo among its sites; the archive's `Roques` label is preserved rather
than silently renamed. No flight log is associated with this demonstration.

## Repeat offline from the included images

After the main README's Python environment and `requirements.txt` installation,
run from the repository root. Choose a new output directory on each run.

```bash
python3 -m tools.fetch_jetson_media_samples \
  --output reports/examples/jetson_orin_nano/samples --verify-only

python3 -m tools.demonstrate_jetson_media \
  --input reports/examples/jetson_orin_nano/samples \
  --output reports/jetson-orin-demo
```

Open `reports/jetson-orin-demo/media_forensic_report.html`. The output includes
the existing extractor's JSON, a readable gallery with verified portable PNG
copies, a measured summary, provenance, and an output SHA-256 inventory. A
changed, missing, or extra source file fails verification. Existing output
directories are refused.

For PDF, install the main README's optional PDF system libraries and renderer:

```bash
python3 -m pip install -r requirements-pdf.txt
python3 -m tools.demonstrate_jetson_media \
  --input reports/examples/jetson_orin_nano/samples \
  --output reports/jetson-orin-demo-pdf --pdf
```

## Download the same images again

This command uses Python's standard library and HTTPS byte ranges to fetch about
4.3 MB of selected original ZIP members from the publisher's 1.18 GB archive:

```bash
python3 -m tools.fetch_jetson_media_samples \
  --output reports/jetson-public-samples

python3 -m tools.demonstrate_jetson_media \
  --input reports/jetson-public-samples \
  --output reports/jetson-public-demo
```

Each download must match its pinned ZIP member name, length, CRC32, and SHA-256.
If byte ranges are unavailable, the command fails without downloading the full
archive. Completed matching samples can be reused on retry; changed files are
never overwritten. No tensor (`.pt`) files or annotation archives are downloaded
or loaded. `dataset_manifest.json` records the publisher's archive checksum for
reference; the full archive was not downloaded or checksum-verified.

## Run the extractor directly

The established independent-media command also works unchanged:

```bash
python3 -m media.extractor \
  --input reports/examples/jetson_orin_nano/samples \
  --output reports/jetson-media-only/media_report.json
```

The source directory is examined in place. Rehashing and published output
checksums are integrity checks, not evidence acquisition or a protected custody
checkpoint. No synthetic flight data are added to fill missing metadata. Zero
review findings does not prove authenticity or absence of alteration.

## Validate the sample and reports

From the repository root, verify every published example file:

```bash
sha256sum -c reports/examples/jetson_orin_nano/SHA256SUMS
```

After installing `requirements-dev.txt`, run the offline integration and integrity
checks without downloading anything:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 MPLBACKEND=Agg \
  python3 -m pytest -q tests/media/test_jetson_public_demo.py
```

The tests exercise real PNG extraction, portable-copy hashes, refusal to replace
an existing report, changed/extra source rejection, ZIP identity/hash rejection,
and refusal of a full-archive HTTP response when a byte range was requested.
`validation.json` records actual test results, the fresh-environment run, and
checks that the original README command blocks and existing source files match
the base GitHub commit.
