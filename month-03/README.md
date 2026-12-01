# Month 3 - Geospatial Analysis

## Question
How does healthcare facility availability and settlement distribution vary across Villupuram, and how does terrain vary across the same area?

## Pipeline
Weeks 10-13 cover GIS data preparation, coordinate handling and batch processing. Week 14 combines polygon, point, tabular and raster data in five stages: input validation, grid creation, spatial and table joins, raster analysis, and quality checks with exports.

## Run
From the repository root:

    uv run month-03/week-14/pipeline.py

## Inputs
- Villupuram boundary GeoPackage.
- Health facilities GeoPackage.
- Settlements GeoPackage.
- Settlement population/accessibility CSV.
- Copernicus GLO-90 elevation tiles downloaded at runtime.

See `data-notes.md` for dataset details and sources.

## Outputs
- `week-14/outputs/villupuram_indicators.gpkg`
- `week-14/outputs/villupuram_indicators.csv`
- `week-14/outputs/villupuram_indicator_map.png`
- `week-14/outputs/pipeline.log`

## Findings
The pipeline generated 56 grid polygons, assigned 169 health facilities and 124 settlements, and matched all 124 settlement names to the population table. Population values were available for only 3 settlements, with a partial total of 65,000. Mean elevation was 67.37 metres.

## Limitations
- Results depend on the 10 km grid size.
- Nearest-facility distance is straight-line distance, not road-network travel distance.
- Population data is available for only 3 of 124 settlements.
- Copernicus GLO-90 has approximately 90 m resolution.
- An unavailable DEM tile was skipped during processing.

## Weekly work
- [Week 10](week-10/README.md)
- [Week 11](week-11/README.md)
- [Week 13](week-13/README.md)
- [Week 14](week-14/README.md)
