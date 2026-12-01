# Drone Forensics Toolkit

**Acquire drone evidence, reconstruct flight activity, and generate forensic reports across multiple flight-controller platforms.**

The toolkit converts flight logs into a shared evidence model for navigation,
battery, telemetry, commands, vehicle state, and security analysis. Optional
media examination and trajectory forecasting extend the investigation with
images, video, removable-storage artifacts, and model-generated estimates.

[Architecture](#architecture) · [Quick start](#quick-start) · [Usage](#usage) · [Supported formats](#supported-formats) · [Reports](#reports-and-outputs) · [Testing](#testing) · [Documentation](#documentation)

## Capabilities

- **Evidence preservation:** SHA-256 hashing, verified copies, metadata, and custody hash chains checked against separately protected checkpoints.
- **Multi-platform analysis:** automatic format detection and a common evidence representation across supported adapters.
- **Flight reconstruction:** available GPS, navigation, trajectory, commands, acknowledgements, states, parameters, and events.
- **Operational analysis:** recorded battery, communications, health, and failsafe information, with explicit coverage limits.
- **Media forensics:** image/video metadata, SRT sidecars, supported embedded telemetry, frame previews, and filesystem timelines.
- **Readable reporting:** normalized JSON, HTML reports, optional PDF exports, available plots, media galleries, and output hashes.
- **Trajectory forecasting:** saved-checkpoint inference using a GRU or physics baseline, with estimates kept separate from recorded evidence.

<p align="center">
  <img src="docs/images/flight-trajectory.png" alt="Recorded GPS flight trajectory from a public PX4 log, with start and end markers" width="740">
</p>

*Example reconstruction from a public PX4 flight log. The path shows recorded
GPS observations. [Image sources and provenance](docs/images/README.md).*

## Architecture

Platform adapters translate different log formats into a shared evidence model.
Analysis and reporting use this common representation; media examination and
checkpoint-based forecasting provide optional outputs.

Acquisition creates a verified copy, metadata and a custody hash chain. A
separately protected checkpoint records the evidence/metadata hashes and custody
head/count. Recorded processing stages verify the existing history before
appending an event and advancing that checkpoint. Final evidence, metadata and
custody verification must pass before the completion manifest is written.

```mermaid
flowchart TD
    Logs["PX4 · ArduPilot · MAVLink<br/>Betaflight · INAV · EmuFlight"]
    Acquire["Evidence acquisition<br/>Compare source/copy SHA-256 · seal custody"]
    Case["Case records<br/>Acquired evidence · metadata · custody hash chain"]
    Trusted["Separately protected checkpoint store<br/>Per-evidence hashes · custody head/count"]
    Writer["Verified custody updates<br/>Check existing history before each recorded append"]
    Parsers["Platform detection and parser adapters"]
    Evidence["Normalized evidence<br/>Common records · coverage · raw provenance"]
    Analysis["Forensic analysis<br/>Navigation · operations · commands · findings"]
    JSON["Normalized JSON report"]
    HTML["HTML forensic report<br/>Available plots and media gallery"]
    PDF["Optional printable PDF<br/>Static report and available plots"]
    Media["Optional media examination<br/>Images · video · disk images"]
    Model["Compatible trajectory checkpoint"]
    Forecast["Optional trajectory inference"]
    Appendix["Forecast JSON + HTML appendix<br/>Model estimates"]
    Verify{"Evidence, metadata and custody<br/>match the protected checkpoint?"}
    Manifest["Completion manifest<br/>Custody verification snapshot · artifact hashes"]
    Stop["Stop with an error"]

    Logs --> Acquire --> Parsers --> Evidence --> Analysis --> JSON --> HTML
    Acquire --> Case
    Acquire -- "create reference" --> Trusted
    Media -. "media report" .-> HTML
    Media -. "individual file acquisition" .-> Case
    HTML -. "--pdf" .-> PDF
    Evidence -. "trajectory observations" .-> Forecast
    Model --> Forecast --> Appendix
    Analysis -. "analysis event" .-> Writer
    Media -. "media event" .-> Writer
    Forecast -. "forecast event" .-> Writer
    HTML -. "report event" .-> Writer
    Writer -- "append verified event" --> Case
    Writer -- "advance reference" --> Trusted
    Case --> Verify
    Trusted --> Verify
    HTML --> Verify
    PDF -. "when requested" .-> Verify
    Appendix -. "when requested" .-> Verify
    Verify -- "Yes" --> Manifest
    Verify -- "No" --> Stop

    classDef input fill:#eff6ff,stroke:#2563eb,color:#172554
    classDef processing fill:#ecfdf5,stroke:#059669,color:#064e3b
    classDef output fill:#f5f3ff,stroke:#7c3aed,color:#2e1065
    class Logs,Media,Model input
    class Acquire,Parsers,Evidence,Analysis,Forecast,Writer,Verify processing
    class JSON,HTML,PDF,Appendix,Case,Trusted,Manifest output
```

## Quick start

Use Python 3.12, Git, and Git LFS. Run commands from the repository root.

```bash
git clone https://github.com/aeolusBPHC/Competition_IIT_Bombay_Techfest_Forensics.git
cd Competition_IIT_Bombay_Techfest_Forensics

git lfs install --local
git lfs pull

python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

Then process a supported flight log:

```bash
python3 -m cli.main process --input /path/to/flight.ulg
```

The command acquires and verifies the log, detects its format, runs normalized
analysis, generates JSON and HTML reports with available plots, rechecks the
acquired log's hash, and records the output hashes in a completion manifest.
It also verifies acquisition metadata and the custody chain against the
separately protected checkpoint, including individually acquired media.
The terminal prints the report location.

```mermaid
flowchart TD
    Input["Supply a flight log"] --> Validate["Validate path and supported format"]
    Validate --> Acquire["Acquire forensic copy<br/>Write metadata and custody records"]
    Acquire -- "create reference" --> Trusted["Separately protected checkpoint"]
    Acquire --> Verify{"Source/copy hashes and<br/>initial custody seal valid?"}
    Verify -- "No" --> Stop["Stop with an error"]
    Verify -- "Yes" --> Analyze["Parse, normalize and analyze the copy<br/>Verify and record analysis event"]
    Analyze --> Extras["Run requested media and forecast stages<br/>Verify and record stage events"]
    Extras --> Report["Generate requested HTML/PDF reports and plots<br/>Verify and record report event"]
    Report -- "verified appends advance reference" --> Trusted
    Report --> Recheck{"Acquired log / individual media,<br/>metadata and custody match<br/>the protected checkpoint?"}
    Trusted --> Recheck
    Recheck -- "No" --> Stop
    Recheck -- "Yes" --> Manifest["Write completion manifest<br/>Custody snapshot · artifact paths · SHA-256 hashes"]
    Manifest --> Open["Open forensic_report.html"]
```

Other stage errors also stop processing. A completion manifest is written only
after every requested stage finishes.

Bundled logs, checkpoints, datasets, MP4s, and archives use Git LFS. Install Git
LFS before downloading them: a small LFS pointer file is not usable evidence or
a model. You can also supply your own supported log.

## Usage

### Choose a case and output folder

```bash
python3 -m cli.main process \
  --input /path/to/flight.ulg \
  --case CASE-005 \
  --output reports/CASE-005/run-01
```

The case identifier is optional and is generated when omitted. The output folder
must be new, protecting previous results from replacement. Without `--output`,
results are saved under `repository/cases/<case>/<evidence>/results/`.

### Verify evidence and custody

New acquisitions create a SHA-256 hash chain in `chain_of_custody.json` and a
trusted checkpoint outside `repository/cases`. The default checkpoint store is
`~/.local/share/drone-forensics/custody/`. Set `--trust-dir` on `acquire` or
`process`, or set `DRONE_FORENSICS_TRUST_DIR`, to use protected storage elsewhere.
The store must be separate from case/report data and must not be group/world
writable. Acquisition prints the checkpoint path and its SHA-256.

Verify using the original, independently trusted checkpoint:

```bash
python3 -m cli.main verify-custody \
  --evidence-dir /path/to/CASE-ID/EVD-ID \
  --checkpoint /path/to/protected-checkpoint.json
```

This read-only command verifies the acquired evidence bytes, acquisition
metadata, event hashes/order, event count and final custody-chain hash. A mismatch,
missing record or missing checkpoint exits nonzero. `--checkpoint-sha256` can
also pin an independently recorded reference digest. The JSON custody checkpoint
is separate from the `.pt` forecasting checkpoint used by `process`.

Record a subsequent authorized action through the verified writer:

```bash
python3 -m cli.main append-custody \
  --evidence-dir /path/to/CASE-ID/EVD-ID \
  --checkpoint /path/to/protected-checkpoint.json \
  --event EVIDENCE_REVIEWED --operator examiner-01 \
  --description "Reviewed the preserved evidence copy"
```

The writer first verifies the case, preserves the existing chain prefix, appends
the action and advances the trusted checkpoint. The process workflow records
analysis and requested media/forecast/report stages and verifies acquired log
and individual media copies before writing its completion manifest. Directory
media input remains examination in place, not acquisition of an entire directory.

Run the repeatable tamper demonstration in a new output directory:

```bash
python3 -m tools.demonstrate_custody_tampering --output reports/custody-demo
```

It uses a declared generated payload by default; add `--input /path/to/flight.ulg`
to test disposable copies of a supplied file. The demo checkpoint store is a
separate sibling directory; `--trust-dir` can select another protected location.
It verifies two positive controls
and expects rejection of six attacks: one-byte evidence changes, custody edits,
deletion, reordering, a fully rebuilt local hash chain, and forged evidence plus
metadata hashes. Results are saved as HTML/JSON with SHA-256 sidecars. Existing
output directories are not replaced.

<p align="center">
  <img src="docs/images/custody-tamper-results.svg" alt="Custody demonstration: two valid controls verified and all six tamper scenarios rejected against the original protected checkpoint" width="900">
</p>

*Results from disposable copies of the public example log. The demonstration
checks evidence changes and custody-history edits against the original checkpoint.*

**Trust boundary:** detection requires the original protected reference. A party
able to replace both case and trusted checkpoint can forge a consistent history.
Keep a separate controlled/offline reference or independently recorded checkpoint
digest. POSIX permissions are applied to newly created checkpoint files; they do
not authenticate operator labels, provide digital signatures or enforce source
write blocking. Verification describes the state checked at that time. Concurrent
or interrupted updates can fail verification; failed cases are not automatically
re-sealed. Historical acquisitions have no retrospective trusted checkpoint and
are not silently upgraded.

### Export PDF reports

Install the optional renderer in the active virtual environment. On Ubuntu,
the system libraries can be installed from any directory; run the pip command
from the repository root:

```bash
sudo apt install libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core
python3 -m pip install -r requirements-pdf.txt
```

Generate JSON, HTML, and PDF together:

```bash
python3 -m cli.main process --input /path/to/flight.ulg --pdf
```

This adds `forensic_report.pdf` and its `.sha256` sidecar to the results folder
and completion manifest. With `--checkpoint`, it also exports
`trajectory_forecast.pdf`. PDF support is optional; HTML and JSON commands work
without WeasyPrint. See the [renderer installation guide](https://doc.courtbouillon.org/weasyprint/v68.0/first_steps.html)
for other operating systems.

Convert an existing forensic or ML HTML report without reprocessing its log:

```bash
python3 -m reporting.pdf_export \
  --input reports/examples/pixhawk6c_mini/attitude_failsafe/forensic_report.html \
  --output reports/pdf/attitude_failsafe.pdf
```

The exporter refuses to replace an existing PDF or checksum. It loads local and
embedded resources, expands metadata disclosures, and adds page numbers. Keep
local images beside the source HTML, or use `--portable-media` during processing.
Missing image or stylesheet resources fail the export before a PDF is written.
Long tables and lists show the first 100 items each, with explicit omission
labels and a notice. Full data remain in the HTML and JSON artifacts. For a
complete standalone export, add `--max-items 0`; large reports require more
rendering time and memory.

PDFs contain static content; video playback and frame-seeking controls require
the HTML report. Standalone conversion writes a checksum beside the PDF but
does not change an existing run manifest. PDF checksums verify the generated
bytes; separate exports need not be byte-identical.

### Include images, video, or a disk image

```bash
python3 -m cli.main process \
  --input /path/to/flight.ulg \
  --case CASE-005 \
  --media /path/to/card-extraction \
  --portable-media
```

`--media` accepts a directory, a media file, or a raw disk image. The HTML gallery
can display images, browser-playable video, metadata, hashes, and sampled frame
previews. `--portable-media` copies hash-verified media beside the report; keep
that assets folder with the HTML when sharing it.

Single media files and disk images receive acquisition copies and custody
records. Directories are examined in place with per-media-file hashes; this does
not acquire the whole directory. Recovered disk-image derivatives are retained
under the results folder.

```mermaid
flowchart TD
    Media["Media file · directory · raw disk image"] --> Inspect["Identify content and collect media files"]
    Inspect --> Metadata["Image and video metadata<br/>EXIF · XMP · container fields"]
    Inspect --> Video["Video analysis<br/>Sampled frames · previews · timed telemetry"]
    Inspect --> Disk["Disk-image analysis<br/>Recovery · filesystem timestamps"]
    Metadata --> Review["Metadata and telemetry review flags"]
    Video --> Review
    Metadata --> JSON["Media JSON report and hashes"]
    Video --> JSON
    Disk --> JSON
    Review --> JSON
    JSON --> Gallery["HTML evidence gallery<br/>Optional filesystem timeline"]
    Gallery --> Portable["Optional portable package<br/>HTML + verified media assets"]
```

Branches depend on the input type, recorded data, and installed tools. Media
timestamps retain their source clock basis; this flow does not align them with
the flight log automatically.

For optional media capabilities on Ubuntu/Debian:

```bash
sudo apt install ffmpeg libimage-exiftool-perl sleuthkit
```

| Tool | Enables |
| --- | --- |
| FFmpeg / ffprobe | Video frame indexing, JPEG previews, and GoPro GPMF decoding |
| ExifTool | Additional metadata and supported DJI embedded telemetry; `djmd` requires version 13.05+ |
| Sleuth Kit | Disk-image file recovery and filesystem timestamp extraction |

Unavailable tools and undecodable streams are reported in the media results.
See [MEDIA_EXTRACTOR.md](MEDIA_EXTRACTOR.md) for supported metadata, clock bases,
review thresholds, and recovery limitations.

### Add a trajectory forecast

Install PyTorch for CPU inference, then provide a checkpoint trained with the
current trajectory pipeline. A GPU is optional.

```bash
python3 -m pip install torch --index-url https://download.pytorch.org/whl/cpu
```

Run forecasting with the checkpoint's validation-selected predictor:

```bash
python3 -m cli.main process \
  --input /path/to/flight.ulg \
  --checkpoint /path/to/compatible-model.pt
```

The forecast is saved as a separate JSON result and HTML appendix. Reporting
uses the checkpoint's validation-selected GRU, constant-velocity, or
constant-acceleration predictor; it does not train a new model on each input.
Insufficient continuous history or an incompatible checkpoint fails the
requested forecast stage.

<p align="center">
  <img src="docs/images/ml-forecast.png" alt="GRU forecast in local ENU coordinates: blue observed history and orange estimated future positions" width="900">
</p>

*Published example: blue is observed history; orange is the GRU forecast.
The forecast represents model estimates, separate from recorded evidence.
[Example predictions](reports/examples/pixhawk6c_mini/ekf_altitude/ml_predictions.json).*

Add `--pdf` to `process` to export both HTML reports to PDF. For
`trajectory-predict`, use `--report reports/ml/ml_report.html --pdf` to export
the forecast appendix as `reports/ml/ml_report.pdf` with a checksum.

To explicitly run the neural-network predictor, generate a GRU appendix:

```bash
python3 -m cli.main trajectory-predict \
  --input /path/to/flight.ulg \
  --checkpoint /path/to/compatible-model.pt \
  --predictor gru \
  --output reports/ml/predictions.json \
  --report reports/ml/ml_report.html
```

Replace every `/path/to/...` example with an existing file. The checkpoint must
be compatible with the current feature contract; the historical bundled `.pt`
files are not interchangeable with current checkpoints. Forecasting and the
complete test suite require PyTorch, while core forensic reporting does not.

The training pipeline supports causal resampling, continuity-aware windows,
train-only scaling, flight-level splits, mission/platform holdouts, repeated
seeds, and provenance tracking. See [ml/README.md](ml/README.md) for training,
evaluation, and checkpoint migration. Older checkpoints require retraining.

```mermaid
flowchart TD
    subgraph Training["Training and evaluation — run separately"]
        Flights["Real flights or synthetic trajectories"] --> Split["Chronological or flight-level splits<br/>Training · validation · test"]
        Split --> Prepare["Continuity-aware causal windows<br/>Fit scalers on training data only"]
        Prepare --> Compare["Train GRU and compare with CV / CA"]
        Compare --> Select["Select predictor using validation metrics"]
        Select --> Checkpoint["Save compatible checkpoint<br/>Preprocessing · predictor · provenance"]
        Select --> Test["Report held-out test metrics"]
    end
    subgraph Inference["Forecasting — optional during report generation"]
        Log["New supported flight log"] --> History["Latest continuous observed history"]
        History --> Predict["Apply saved preprocessing and predictor"]
        Predict --> Forecast["Forecast JSON + HTML appendix<br/>Estimated future positions"]
    end
    Checkpoint --> Predict
```

Held-out test results measure performance; validation results choose the saved
predictor. Forecasting uses observed history and the saved checkpoint.

### Run stages individually

```bash
# Acquire and verify evidence.
python3 -m acquisition.acquire --input /path/to/flight.ulg --case CASE-005

# Detect, parse, and analyze a log to JSON.
python3 -m cli.main normalized-analysis \
  --input /path/to/flight.ulg --output reports/normalized_report.json

# Render the normalized analysis as HTML.
python3 -m reporting.normalized_report_generator \
  --input reports/normalized_report.json --output reports/forensic_report.html

# Examine media independently of a flight log.
python3 -m media.extractor \
  --input /path/to/media --output reports/media_report.json

# Show all end-to-end processing options.
python3 -m cli.main process --help
```

Use `process` for the complete workflow. The legacy `analyze`, `report`, and
`case` CLI commands do not provide the same end-to-end processing.

## Supported formats

| Platform / format | Evidence coverage |
| --- | --- |
| **PX4 ULog** | GPS, navigation, native trajectory, battery, telemetry, health, commands/ACKs, states, parameters, and events |
| **ArduPilot DataFlash** | GPS/GPS2, position, EKF trajectory/validity, battery/cells, radio, errors/recovery, commands, modes, parameters, and events |
| **ArduPilot TLOG** | MAVLink evidence with explicit ArduPilot platform attribution |
| **Generic MAVLink TLOG** | GPS/navigation, supported local/odometry trajectories, battery, telemetry, health, commands/ACKs, states, and parameters |
| **Betaflight Blackbox** | Recorded main/GPS/home/slow/event frames, configuration, and sensor/control observations |
| **INAV Blackbox** | Shared Blackbox evidence plus native navigation trajectories where recorded |
| **EmuFlight Blackbox** | Recorded Blackbox evidence, configuration, and supported unit conversions |

Coverage depends on firmware, enabled logging, recorded fields, and decoder
support. Reports retain raw observations and identify missing, unsupported, or
incompletely decoded evidence. Normalized metric trajectories use **ENU**:
x east, y north, z up.

See [platform_parsers/README.md](platform_parsers/README.md) for exact mappings
and field-level limitations. Encrypted DJI app flight records and arbitrary DJI
flight CSVs are not registered flight-log formats.

## Reports and outputs

The [physical F405 example](reports/examples/betaflight_f405/README.md) includes
the original Betaflight log, a 45-section inventory, signal plots and PDF reports.
Detailed normalized analysis covers section 3; the inventory covers the full dump.

<p align="center">
  <img src="docs/images/report-preview.png" alt="First page of a generated forensic PDF showing case information, evidence SHA-256 and provenance" width="620">
</p>

*First page of an actual generated PDF, showing case identity, evidence integrity,
and provenance. [Browse the published example reports](reports/examples/pixhawk6c_mini/README.md).*

| Artifact | Purpose |
| --- | --- |
| `metadata.json` | Acquisition source, identifiers, timestamps, and evidence hashes |
| `chain_of_custody.json` | Hash-chained acquisition and subsequent recorded actions |
| Protected checkpoint JSON (outside the case) | Trusted evidence/metadata hashes and custody head/count |
| `normalized_report.json` | Normalized evidence, coverage, analysis, provenance, and findings |
| `forensic_report.html` | Main readable report with available visualizations and linked media |
| `forensic_report.pdf` | Optional printable export requested with `--pdf` |
| `forensic_report_plots/` | Generated plots |
| `run_manifest.json` | Completion state, identifiers, artifact paths, and output hashes |
| `custody_verification.json` | Custody/evidence verification snapshot, including individually acquired media |
| `media_report.json` | Optional media metadata, telemetry, anomalies, and filesystem observations |
| `forensic_report_assets/` | Optional portable media copies |
| `trajectory_forecast.json` / `.html` / `.pdf` | Optional forecast and appendix; PDF requires `--pdf` |

Acquisition metadata and custody records are stored beside the acquired evidence;
analysis and report artifacts go in the results folder. Normalized/media JSON,
the main HTML, requested PDFs, and the completion manifest have SHA-256 sidecars.

A failed run exits nonzero and retains partial outputs for inspection. The
completion manifest is written only after all requested stages finish. The HTML
renderer can still produce a report when individual plots are unavailable and
records that limitation in the report.

## Interpreting results

- Missing fields remain unavailable; the toolkit does not invent evidence or assume unknown units.
- A healthy status record is not an active failsafe; inspect the recorded values and active-failure counts.
- Linking a media report does not establish timestamp alignment or prove that files belong to the same flight.
- Media anomalies are review flags, not conclusions about alteration; filesystem timestamps retain their semantic limits.
- Trajectory forecasts are model estimates, separate from recorded observations, without calibrated path prediction intervals.

## Testing

Install the test dependencies in the Python 3.12 virtual environment and fetch
the binary fixtures through Git LFS before running the suite.

```bash
python3 -m pip install -r requirements-dev.txt torch
git lfs pull
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 MPLBACKEND=Agg python3 -m pytest -q
```

`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` isolates pytest from unrelated installed
plugins. `MPLBACKEND=Agg` renders plots without a display. Git LFS supplies the
binary log fixtures used by the regression tests.

Install `requirements-pdf.txt` to include the optional PDF rendering tests.

Optional disk-image tests use `dosfstools` and
`mtools` alongside Sleuth Kit. Fetch the supported real media samples with:

```bash
bash tools/fetch_media_samples.sh
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 MPLBACKEND=Agg \
MEDIA_SAMPLES_DIR=tests/fixtures/media_samples python3 -m pytest -q tests/media
```

Tests requiring unavailable tools or external samples may be skipped.
`ml/requirements.txt` records the dependency versions used for ML validation.

## Documentation

- [Parser coverage and normalized evidence](platform_parsers/README.md)
- [Media extraction, telemetry, and filesystem analysis](MEDIA_EXTRACTOR.md)
- [Trajectory training, evaluation, and inference](ml/README.md)
- [Example forensic and GRU reports](reports/examples/pixhawk6c_mini/README.md)
- [Physical Betaflight F405 log and reports](reports/examples/betaflight_f405/README.md)
- [Public Jetson Orin Nano image demonstration](reports/examples/jetson_orin_nano/README.md)
- [Validation results](reports/validation_summary.json)
