"""
Batch-convert every input GeoPackage to EPSG:4326.

Egbeda handling implemented here:
1. Normalize text values equal to "Egbeda" (ignoring surrounding spaces/case)
   to the canonical spelling "Egbeda" in likely name/admin fields.
2. Repair invalid geometries with Shapely make_valid before writing.

NOTE: The exact course Step 4 instructions were not supplied. This is a
transparent, conservative implementation, not a claim that it reproduces
the instructor's exact Egbeda correction.
"""
from pathlib import Path
import logging
import pandas as pd
import geopandas as gpd
try:
    from shapely import make_valid
except ImportError:
    # Compatibility fallback for older Shapely releases.
    def make_valid(geometry):
        return geometry.buffer(0) if geometry is not None else geometry

WEEK = Path(__file__).resolve().parent
INPUT = WEEK / "data" / "input"
OUTPUT = WEEK / "data" / "processed" / "lga_points"
SUMMARY = WEEK / "batch_summary.csv"
LOG = WEEK / "batch_run.log"
TARGET_CRS = "EPSG:4326"

OUTPUT.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("batch_convert")
logger.setLevel(logging.INFO)
logger.handlers.clear()
handler = logging.FileHandler(LOG, mode="w", encoding="utf-8")
handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
logger.addHandler(handler)
logger.addHandler(logging.StreamHandler())

def apply_egbeda_fix(gdf):
    """Canonicalize Egbeda text in likely administrative/name columns."""
    corrected = 0
    candidate_fields = [
        c for c in gdf.columns
        if c != gdf.geometry.name
        and any(token in str(c).lower() for token in ("name", "lga", "admin", "locality", "district"))
    ]
    for field in candidate_fields:
        values = gdf[field]
        mask = values.astype("string").str.strip().str.casefold().eq("egbeda").fillna(False)
        count = int(mask.sum())
        if count:
            gdf.loc[mask, field] = "Egbeda"
            corrected += count
            logger.info("Egbeda spelling normalized in field '%s': %d value(s)", field, count)
    if corrected == 0:
        logger.info("Egbeda fix check: no exact Egbeda value found in candidate name/admin fields")
    return corrected

def process_file(source):
    result = {
        "file": source.name, "status": "FAILED", "input_features": 0,
        "output_features": 0, "source_crs": "", "output_crs": TARGET_CRS,
        "invalid_geometries_repaired": 0, "egbeda_values_normalized": 0,
        "output_file": "", "error": ""
    }
    try:
        gdf = gpd.read_file(source)
        result["input_features"] = len(gdf)
        result["source_crs"] = str(gdf.crs)
        if gdf.empty:
            raise ValueError("Input layer contains no features")
        if gdf.crs is None:
            raise ValueError("Input layer has no CRS; refusing to guess its coordinate system")

        result["egbeda_values_normalized"] = apply_egbeda_fix(gdf)

        invalid = gdf.geometry.notna() & ~gdf.geometry.is_valid
        invalid_count = int(invalid.sum())
        if invalid_count:
            gdf.loc[invalid, gdf.geometry.name] = gdf.loc[invalid, gdf.geometry.name].apply(make_valid)
        result["invalid_geometries_repaired"] = invalid_count

        gdf = gdf.to_crs(TARGET_CRS)
        destination = OUTPUT / f"{source.stem}_epsg4326.gpkg"
        if destination.exists():
            destination.unlink()
        gdf.to_file(destination, driver="GPKG")
        result.update({
            "status": "SUCCESS",
            "output_features": len(gdf),
            "output_file": str(destination.relative_to(WEEK))
        })
        logger.info(
            "SUCCESS %s | features=%d | invalid_repaired=%d | Egbeda_normalized=%d | output=%s",
            source.name, len(gdf), invalid_count,
            result["egbeda_values_normalized"], destination.name
        )
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        logger.exception("FAILED %s | %s", source.name, result["error"])
    return result

def main():
    sources = sorted(INPUT.glob("*.gpkg"))
    logger.info("Batch conversion started. Input folder: %s", INPUT)
    if not sources:
        logger.error("No .gpkg files found in %s", INPUT)
    rows = [process_file(source) for source in sources]
    pd.DataFrame(rows).to_csv(SUMMARY, index=False)
    successes = sum(row["status"] == "SUCCESS" for row in rows)
    failures = len(rows) - successes
    logger.info("Batch conversion finished | total=%d | success=%d | failed=%d",
                len(rows), successes, failures)
    print(f"\nFinished: {successes} succeeded, {failures} failed.")
    print("Summary:", SUMMARY)
    print("Log:", LOG)

if __name__ == "__main__":
    main()
