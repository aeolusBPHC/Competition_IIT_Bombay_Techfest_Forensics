# Physical Betaflight F405 example

This example documents a file the operator reports extracting after flying a
drone with an F405 flight controller. All 45 recording-section headers identify
`DAKE DAKEFPVF405`, `STM32F405`, and `Betaflight 4.5.1 (norevision)`.
The flight date and extraction method have not been independently established;
the internal calendar timestamp is unset.

## Open the results

- [Physical-test summary PDF](physical_test_report.pdf) — all 45 sections inventoried.
- [Detailed section-3 PDF](session_03_report/forensic_report.pdf) — the longest recording with a normal end marker.
- [Summary HTML](physical_test_report.html) and [section-3 HTML](session_03_report/forensic_report.html).
- [Complete inventory JSON](session_inventory.json) and [CSV](session_inventory.csv).
- [Validation summary](physical_validation_summary.json), [regression results](regression_results.txt), and [JUnit XML](regression_results.xml).
- [Original log](../../../repository/physical_logs/betaflight_f405/BTFL_BLACKBOX_LOG_20261118_190637_DAKEFPVF405.BBL) and [section derivatives](session_derivatives).
- [Publication manifest](publication_manifest.json) — hashes of the published files and the omitted large result.

GitHub can preview the PDFs. Download or clone the files to open the HTML reports
with their local resources. The original log and `.bbl` derivatives use Git LFS;
run `git lfs pull` after cloning.

![Recorded section spans and decoder status](plots/recording_spans.png)

## Observations and scope

| Item | Result |
| --- | --- |
| Supplied size | 16,777,216 bytes |
| Original SHA-256 | `4921d4098a8dabbd7c8c862083f08650da9d14cdf86476d023c2a2d3c8238e13` |
| Recording sections | 45; this is not a verified count of flown missions |
| Accepted main records | 560,365 |
| Section status | 33 with normal end markers; 9 needing diagnostic review; 2 with headers only; 1 with a truncated tail |
| Detailed standard analysis | Section 3: 85,310 main records spanning 86.479 seconds |
| GPS / native position trajectory | Unavailable; no ML trajectory forecast generated |
| Regression checks | 345 passed, 1 optional GoPro-sample test skipped |

![Section-3 motor commands, gyro channels, voltage and current](plots/session_03_signals.png)

Diagnostic flags do not establish malicious alteration. Sections retain separate
clocks and byte offsets. Meter values are reported by the firmware; their unit
conversion does not independently verify sensor calibration. Motor and gyro
plots retain native units.

## Compatibility corrections

The Betaflight revision explicitly identifies the firmware even though its
legacy `Firmware type` field says `Cleanflight`. Detection accepts this combination
only with an explicit Betaflight version and keeps the original header values.

For explicit Betaflight 4.5.1 revisions, voltage and current use 0.01 V and 0.01 A
meter units. Battery extraction uses each section's own calibration headers.
The implementation references the firmware's
[Blackbox writer](https://github.com/betaflight/betaflight/blob/4.5.1/src/main/blackbox/blackbox.c),
[voltage definitions](https://github.com/betaflight/betaflight/blob/4.5.1/src/main/sensors/voltage.h),
and [current definitions](https://github.com/betaflight/betaflight/blob/4.5.1/src/main/sensors/current.h).

## Recreate the detailed report

After the main README setup and optional PDF dependencies, run from the
repository root. Choose a new output directory on subsequent runs.

```bash
git lfs pull
python3 -m cli.main process \
  --input reports/examples/betaflight_f405/session_derivatives/session_03.bbl \
  --case F405-REPLAY \
  --output reports/f405-replay --pdf
```

This regenerates the detailed normalized JSON locally as well as HTML/PDF reports.
The original normalized JSON is approximately 613 MiB and is omitted from this
compact publication. Its exact size and SHA-256 are recorded in the publication
manifest. Full raw observations remain reproducible from the preserved log.

Check the compact package from the repository root:

```bash
python3 reports/examples/betaflight_f405/verify_publication.py
```

## Custody and audit records

The [audit directory](audit) preserves generated acquisition metadata, custody
ledgers, verification snapshots and the original local-run manifests. Those
historical manifests retain their original local paths and include the large
normalized JSON; they describe the examination, not the files included in this
compact package. The publication manifest defines the distributed file set.

Trusted checkpoints remain in the separate protected store and are not included
in this package. Published hashes and custody snapshots do not replace an
independently protected checkpoint. Replacing both evidence and its trusted
reference is outside the custody verification guarantee. Generated report files
are copied without modifying their contents.
