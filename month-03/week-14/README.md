# Week 14 - Villupuram GIS Pipeline

## Question
How does healthcare facility availability, settlement distribution and terrain vary across Villupuram?

## Run
From the repository root: `uv run month-03/week-14/pipeline.py`

## Five stages
1. Read and validate boundary, health facility, settlement and CSV inputs.
2. Create 10 km grid polygons clipped to the Villupuram boundary.
3. Calculate facility count, nearest-facility distance, settlement count and name-joined population.
4. Download Copernicus GLO-90 DEM tiles and calculate mean elevation per grid cell.
5. Run quality checks and export the results.

## Indicators
- Health facility count per grid cell (spatial join).
- Nearest health facility distance from grid centroid (km).
- Settlement count per grid cell (spatial join).
- Joined population total per grid cell (settlement-name join).
- Mean elevation (m) from Copernicus GLO-90 raster.

## Inputs
`data/input/villupuram_boundary.gpkg`, `health_facilities.gpkg`, `settlements.gpkg`, `settlements_population.csv`. DEM tiles are downloaded to a cache outside the repository.

## Outputs
`outputs/villupuram_indicators.gpkg`, `villupuram_indicators.csv`, `villupuram_indicator_map.png` (with legend), and `pipeline.log`.

## Limitations
The 10 km grid generalizes local variation. Nearest distance is straight-line, not road-network travel distance. Population results depend on name matching. Copernicus GLO-90 is approximately 90 m resolution.
