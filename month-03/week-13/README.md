# Week 13 – Batch Processing and Automation

## Objective
Use Python path handling, GeoPandas, pandas and logging to process multiple
geospatial files in a folder, create machine-readable summaries, and record
successes and failures.

## Folder layout
- `paths_demo.py`: demonstrates reliable paths relative to this script.
- `data/input/`: source GeoPackages used by both batch scripts.
- `batch_convert.py`: reads every input `.gpkg`, checks and repairs invalid
  geometries, applies the documented Egbeda text-normalization check, converts
  the layer to EPSG:4326, and writes converted files under
  `data/processed/lga_points/`.
- `batch_summary.csv`: one row per conversion attempt.
- `batch_run.log`: timestamped conversion log.
- `my_batch.py`: independent batch challenge; inspects every input GeoPackage
  and records feature count, geometry type, CRS and invalid geometry count.
- `my_batch_summary.csv`: independent challenge results, including the
  deliberate missing-file failure.
- `my_batch.log`: timestamped independent challenge log.

## Egbeda fix note
The assignment refers to an Egbeda fix from Step 4, but the exact Step 4
instructions were not available when this implementation was prepared.
Therefore, `batch_convert.py` uses a clearly documented conservative check:
values exactly matching "Egbeda" after trimming whitespace and ignoring case
are normalized to the canonical spelling "Egbeda" in likely name/admin
columns. It also repairs invalid geometries with Shapely `make_valid`.
If the course Step 4 specifies a different field or correction, update
`apply_egbeda_fix()` to match that instruction before submission. The log
records whether any Egbeda value was found and changed.

## Setup
Activate the project's virtual environment and ensure dependencies are present:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install geopandas pandas shapely
```

## Run
Run from the project root or any working directory; paths are resolved from
the script location:

```powershell
python .\month-03\week-13\paths_demo.py
python .\month-03\week-13\batch_convert.py
python .\month-03\week-13\my_batch.py
```

## What broke and what the log said
`my_batch.py` deliberately attempts to read
`data/input/deliberate_missing_file.gpkg`, which does not exist. This tests
the exception-handling path. The run should log a `FAILED` entry with a
`DataSourceError` (or equivalent file-open error) for that file, continue
processing the real datasets, and still write the summary CSV. This is
intentional; it demonstrates that one failed file does not stop the batch.

## Output and repository hygiene
The CSV summaries and `.log` files are required evidence and should be
committed. Converted GeoPackages are generated under
`data/processed/lga_points/`; do not commit them unless they are small and
the course instructions permit it. Never commit raster outputs.
