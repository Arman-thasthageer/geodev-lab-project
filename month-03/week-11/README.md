# Month 3 – Week 11: CRS and Spatial Operations

## Study area
Villupuram District, Tamil Nadu, India.

## Coordinate reference system
EPSG:32644 – WGS 84 / UTM zone 44N.
The source GeoPackages and health facility points were checked and already use this CRS. EPSG:4326 is used only for the CRS transformation demonstration.

## Data
- 9,431 road features
- 124 settlements (118 points and 6 polygons)
- 169 health facilities
- 1 Villupuram district boundary polygon

## Analysis
- Compared incorrect area measurement in geographic CRS with correct projected area measurement.
- Demonstrated set_crs() versus to_crs().
- Inspected a settlement geometry and representative point.
- Created 5 km facility buffers and clipped roads to the district boundary.
- Calculated nearest health facility distances and classified settlements within/outside 5 km.
- Dissolved facility buffers and checked/fixed geometry validity.
- Counted facilities within 5 km of settlement representative points.

## Results
- Correct projected district area: 3,660.15 square kilometres.
- 106 of 124 settlements are within 5 km of a health facility.
- 18 settlements are outside 5 km.
- Maximum nearest-facility distance: 8.81 km.
- All checked source geometries are valid.

## Outputs
Generated in data/processed/:
- settlement_coverage_week11.gpkg
- settlements_outside_5km_week11.gpkg
- nearest_health_facility.gpkg
- settlement_facility_counts_week11.gpkg
- roads_clipped_week11.gpkg
- dissolved_facility_coverage.gpkg
- facility_5km_buffers.gpkg
- facilities_wgs84.gpkg
- my_reach_results.gpkg

Map: week11_coverage_map.png

## Method limitations
The 5 km analysis uses straight-line Euclidean distance from settlement representative points to the nearest health facility. It does not calculate road-network distance, travel time, transport availability, or physical barriers. For polygon settlements, the representative point is used as a location proxy. This is not a substitute for population-weighted or household-level accessibility analysis.

## Run
From this folder:
py coverage_gap.py

Required packages: geopandas, pandas, matplotlib, shapely.
