# README preview sources

These images show toolkit outputs from the public PX4 `ekf_altitude.ulg` example.
The log SHA-256 is `e1feb8e2da68ed9676d60a597528b4359c141c3f6b5cb5ca4f3ffd65b61019da`.
The [example source list](../../reports/examples/pixhawk6c_mini/sources.json) records
the public download and forum post. These previews document software output;
the public log is separate from the team's physical hardware tests.

| Image | Content |
| --- | --- |
| `flight-trajectory.png` | Unmodified GPS plot from a verified clean run. The axis offset notation is Matplotlib's coordinate display. |
| `report-preview.png` | First page of that run's generated PDF, rendered with `pdftoppm`; the page is not an HTML screenshot. |
| `ml-forecast.png` | Copy of the published [GRU plot](../../reports/examples/pixhawk6c_mini/ekf_altitude/ml_forecast.png). Blue shows observed history; orange shows model estimates. |
| `custody-tamper-results.svg` | Summary of the real-log tamper demonstration: two valid controls verified, six attacks rejected. The results require the original protected checkpoint. |

[sources.json](sources.json) records image hashes, source details and the eight
custody outcomes. It contains no trusted checkpoint or acquired evidence copies.

To reproduce the custody experiment on a local supported log, run the command
from the repository root, using a new output directory:

```bash
python3 -m tools.demonstrate_custody_tampering \
  --input /path/to/ekf_altitude.ulg --output reports/custody-preview-run
```

To render the first page of an existing generated report:

```bash
pdftoppm -f 1 -singlefile -scale-to 1400 -png \
  /path/to/forensic_report.pdf /path/to/report-preview
```
