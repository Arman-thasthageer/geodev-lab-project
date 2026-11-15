from pathlib import Path
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
WEEK = Path(__file__).resolve().parent
OUT = WEEK / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

FAC = WEEK.parent / "week-10" / "data" / "health_facilities_from_csv.geojson"
ROADS = ROOT / "data/processed/roads_utm44_clipped.gpkg"
SETT = ROOT / "data/processed/settlements_utm44_clipped.gpkg"
BOUND = ROOT / "data/processed/villupuram_boundary_utm44.gpkg"
CRS = "EPSG:32644"
LIMIT = 5000

def load():
    facilities = gpd.read_file(FAC).to_crs(CRS)
    settlements = gpd.read_file(SETT).to_crs(CRS)
    boundary = gpd.read_file(BOUND).to_crs(CRS)
    roads = gpd.read_file(ROADS).to_crs(CRS)
    return facilities, settlements, boundary, roads

def settlement_points(settlements):
    result = settlements.copy()
    result["original_geometry_type"] = result.geometry.geom_type
    result.geometry = result.geometry.representative_point()
    return result

def save(gdf, name):
    path = OUT / name
    if path.exists():
        path.unlink()
    gdf.to_file(path, driver="GPKG")
    print("Saved:", path, "| Features:", len(gdf))

def nearest_analysis():
    facilities, settlements, boundary, roads = load()
    points = settlement_points(settlements)
    nearest = gpd.sjoin_nearest(
        points, facilities[["name", "geometry"]],
        how="left", distance_col="nearest_distance_m"
    )
    nearest["within_5km"] = nearest["nearest_distance_m"] <= LIMIT
    nearest["access_status"] = nearest["within_5km"].map(
        {True: "Within 5 km", False: "Outside 5 km"}
    )
    return nearest, facilities, settlements, boundary, roads

def area():
    facilities, settlements, boundary, roads = load()
    wrong = boundary.to_crs("EPSG:4326").geometry.area.iloc[0]
    right = boundary.geometry.area.iloc[0]
    print("Area calculated in geographic CRS (wrong units, degrees squared):", wrong)
    print("Area calculated in projected CRS (square metres):", right)
    print("Correct projected area in square kilometres:", right / 1_000_000)

def set_to():
    facilities, settlements, boundary, roads = load()
    original = facilities.geometry.iloc[0]

    print("Original CRS:", facilities.crs)
    print("Original coordinate (UTM metres):", original.x, original.y)

    # Demonstration only: this changes CRS metadata, not coordinates.
    # It intentionally mislabels a copy of the original data.
    metadata_only = facilities.set_crs("EPSG:4326", allow_override=True)

    print("After set_crs, coordinates remain:",
          metadata_only.geometry.iloc[0].x,
          metadata_only.geometry.iloc[0].y)
    print("CRS metadata after set_crs:", metadata_only.crs)

    # Correct transformation: coordinates are converted to longitude/latitude.
    transformed = facilities.to_crs("EPSG:4326")

    print("After to_crs, transformed coordinates:",
          transformed.geometry.iloc[0].x,
          transformed.geometry.iloc[0].y)
    print("Transformed CRS:", transformed.crs)

    transformed.to_file(OUT / "facilities_wgs84.gpkg", driver="GPKG")

def one_point():
    facilities, settlements, boundary, roads = load()
    print("First settlement record:")
    print(settlements.iloc[[0]].drop(columns="geometry").to_string(index=False))
    print("Geometry:", settlements.geometry.iloc[0])
    print("Representative point:", settlements.geometry.iloc[0].representative_point())

def spatial_ops():
    facilities, settlements, boundary, roads = load()
    buffers = facilities[["name", "geometry"]].copy()
    buffers.geometry = buffers.geometry.buffer(LIMIT)
    save(buffers, "facility_5km_buffers.gpkg")
    clipped = gpd.clip(roads, boundary)
    save(clipped, "roads_clipped_week11.gpkg")
    print("Spatial operations: 5 km buffer and road clip completed.")

def coverage_gap():
    nearest, facilities, settlements, boundary, roads = nearest_analysis()
    save(nearest, "settlement_coverage_week11.gpkg")
    outside = nearest[~nearest["within_5km"]].copy()
    save(outside, "settlements_outside_5km_week11.gpkg")

    fig, ax = plt.subplots(figsize=(11, 10))
    boundary.boundary.plot(ax=ax, color="black", linewidth=1)
    roads.plot(ax=ax, color="lightgrey", linewidth=0.25)
    facilities.plot(ax=ax, color="blue", markersize=7, label="Health facilities")
    nearest[nearest["within_5km"]].plot(
        ax=ax, color="green", markersize=12, label="Within 5 km"
    )
    outside.plot(ax=ax, color="red", markersize=18, label="Outside 5 km")
    ax.set_title("Villupuram: Straight-line Health Facility Coverage")
    ax.set_axis_off()
    ax.legend()
    plt.tight_layout()
    plt.savefig(WEEK / "week11_coverage_map.png", dpi=250)
    plt.close()
    print("Coverage map saved.")
    print("Settlements within 5 km:", int(nearest["within_5km"].sum()))
    print("Settlements outside 5 km:", len(outside))
    print("Maximum nearest distance (km):",
          round(nearest["nearest_distance_m"].max() / 1000, 2))

def nearest():
    result, facilities, settlements, boundary, roads = nearest_analysis()
    save(result, "nearest_health_facility.gpkg")
    print(result[["name_left", "name_right", "nearest_distance_m", "access_status"]].head(10).to_string(index=False))

def clip_dissolve():
    facilities, settlements, boundary, roads = load()
    clipped_roads = gpd.clip(roads, boundary)
    save(clipped_roads, "roads_clipped_week11.gpkg")

    buffers = facilities[["geometry"]].copy()
    buffers.geometry = buffers.geometry.buffer(LIMIT)
    dissolved_geometry = buffers.dissolve()
    save(dissolved_geometry, "dissolved_facility_coverage.gpkg")
    print("Roads clipped to district boundary; facility buffers dissolved.")

def fix_geometry():
    facilities, settlements, boundary, roads = load()
    for name, layer in [
        ("facilities", facilities), ("settlements", settlements),
        ("boundary", boundary), ("roads", roads)
    ]:
        invalid_before = int((~layer.geometry.is_valid).sum())
        fixed = layer.copy()
        fixed.geometry = fixed.geometry.make_valid()
        invalid_after = int((~fixed.geometry.is_valid).sum())
        print(name, "| invalid before:", invalid_before,
              "| invalid after:", invalid_after)
        if invalid_before:
            save(fixed, name + "_geometry_fixed.gpkg")

def my_crs():
    facilities, settlements, boundary, roads = load()
    for name, layer in [
        ("Facilities", facilities), ("Settlements", settlements),
        ("Boundary", boundary), ("Roads", roads)
    ]:
        print(name, "| CRS:", layer.crs, "| Features:", len(layer))
    print("All analysis layers are being processed in EPSG:32644.")
    print("WGS84 export is available as facilities_wgs84.gpkg.")

def my_count():
    facilities, settlements, boundary, roads = load()
    points = settlement_points(settlements)
    buffers = points[["name", "geometry"]].copy()
    buffers.geometry = buffers.geometry.buffer(LIMIT)
    joined = gpd.sjoin(
        buffers, facilities[["geometry"]],
        how="left", predicate="intersects"
    )
    counts = joined.groupby(joined.index).agg(
        facility_count=("index_right", "count")
    )
    result = points.join(counts)
    result["facility_count"] = result["facility_count"].fillna(0).astype(int)
    save(result, "settlement_facility_counts_week11.gpkg")
    print(result[["name", "facility_count"]].to_string(index=False))

def my_reach():
    result, facilities, settlements, boundary, roads = nearest_analysis()
    result["reachable_5km"] = result["nearest_distance_m"] <= LIMIT
    save(result, "my_reach_results.gpkg")
    print("Reachable settlements:", int(result["reachable_5km"].sum()))
    print("Not within 5 km:", int((~result["reachable_5km"]).sum()))
    print("This is Euclidean distance, not road-network reachability.")

def my_validity():
    facilities, settlements, boundary, roads = load()
    for name, layer in [
        ("Facilities", facilities), ("Settlements", settlements),
        ("Boundary", boundary), ("Roads", roads)
    ]:
        print(name, "| total:", len(layer),
              "| valid:", int(layer.geometry.is_valid.sum()),
              "| invalid:", int((~layer.geometry.is_valid).sum()),
              "| empty:", int(layer.geometry.is_empty.sum()))

TASKS = {
    "area_wrong_and_right": area,
    "set_vs_to": set_to,
    "one_point": one_point,
    "spatial_ops": spatial_ops,
    "coverage_gap": coverage_gap,
    "nearest": nearest,
    "clip_dissolve": clip_dissolve,
    "fix_geometry": fix_geometry,
    "my_crs": my_crs,
    "my_count": my_count,
    "my_reach": my_reach,
    "my_validity": my_validity,
}

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2 or sys.argv[1] not in TASKS:
        raise SystemExit("Usage: py _week11_core.py TASK_NAME")
    TASKS[sys.argv[1]]()
