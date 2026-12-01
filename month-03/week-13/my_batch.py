"""
Independent batch challenge using the student's own GeoPackage datasets.
Scans every .gpkg in data/input, records useful metadata, and deliberately
attempts one missing file so the error-handling path is demonstrated.
"""
from pathlib import Path
import logging
import pandas as pd
import geopandas as gpd

WEEK = Path(__file__).resolve().parent
INPUT = WEEK / "data" / "input"
SUMMARY = WEEK / "my_batch_summary.csv"
LOG = WEEK / "my_batch.log"

logger = logging.getLogger("my_batch")
logger.setLevel(logging.INFO)
logger.handlers.clear()
file_handler = logging.FileHandler(LOG, mode="w", encoding="utf-8")
file_handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
logger.addHandler(file_handler)
logger.addHandler(logging.StreamHandler())

def inspect_geopackage(path):
    try:
        gdf = gpd.read_file(path)
        geom_types = ", ".join(sorted(map(str, gdf.geometry.geom_type.dropna().unique())))
        invalid_count = int((gdf.geometry.notna() & ~gdf.geometry.is_valid).sum())
        row = {
            "file": path.name,
            "status": "SUCCESS",
            "feature_count": len(gdf),
            "geometry_types": geom_types,
            "crs": str(gdf.crs),
            "invalid_geometries": invalid_count,
            "error": ""
        }
        logger.info("SUCCESS %s | features=%d | geometry=%s | CRS=%s | invalid=%d",
                    path.name, len(gdf), geom_types, gdf.crs, invalid_count)
        return row
    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"
        logger.exception("FAILED %s | %s", path.name, message)
        return {
            "file": path.name, "status": "FAILED", "feature_count": 0,
            "geometry_types": "", "crs": "", "invalid_geometries": "",
            "error": message
        }

def main():
    files = sorted(INPUT.glob("*.gpkg"))
    logger.info("Independent batch started | folder=%s | files=%d", INPUT, len(files))
    rows = [inspect_geopackage(path) for path in files]

    # Deliberate failure: this file is intentionally not created.
    missing_file = INPUT / "deliberate_missing_file.gpkg"
    rows.append(inspect_geopackage(missing_file))

    pd.DataFrame(rows).to_csv(SUMMARY, index=False)
    successes = sum(row["status"] == "SUCCESS" for row in rows)
    failures = len(rows) - successes
    logger.info("Independent batch finished | total=%d | success=%d | failed=%d",
                len(rows), successes, failures)
    print(f"\nFinished: {successes} succeeded, {failures} failed.")
    print("The deliberate missing-file failure should appear in the log and CSV.")
    print("Summary:", SUMMARY)
    print("Log:", LOG)

if __name__ == "__main__":
    main()
