"""Reproducible five-stage Villupuram GIS analysis pipeline."""
import logging, math, re
from pathlib import Path
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio, requests
from rasterio.merge import merge
from rasterio.mask import mask
from shapely.geometry import box, mapping

# SETTINGS
WEEK=Path(__file__).resolve().parent
IN=WEEK/'data'/'input'; OUT=WEEK/'outputs'
CACHE=Path.home()/'AppData'/'Local'/'geodev-dem-cache'
BOUNDARY=IN/'villupuram_boundary.gpkg'; FACILITIES=IN/'health_facilities.gpkg'
SETTLEMENTS=IN/'settlements.gpkg'; TABLE=IN/'settlements_population.csv'
CRS='EPSG:32644'; GRID_M=10000
OUT.mkdir(parents=True,exist_ok=True); CACHE.mkdir(parents=True,exist_ok=True)
logging.basicConfig(level=logging.INFO,format='%(asctime)s | %(levelname)s | %(message)s',
 handlers=[logging.FileHandler(OUT/'pipeline.log',mode='w',encoding='utf-8'),logging.StreamHandler()])
log=logging.getLogger('week14')

def norm(v):
    """Normalize names for the settlement attribute join."""
    return re.sub(r'[^a-z0-9]','',str(v).strip().lower()) if pd.notna(v) else ''

def pick_name(cols):
    """Find a settlement, village or place-name field."""
    for c in cols:
        if any(k in str(c).lower() for k in ('settlement','village','name')): return c
    raise ValueError(f'No name field found in: {list(cols)}')

def read_inputs():
    """Read and reproject the three vector inputs and population table."""
    for p in (BOUNDARY,FACILITIES,SETTLEMENTS,TABLE):
        if not p.exists(): raise FileNotFoundError(f'Missing required input: {p}')
    b=gpd.read_file(BOUNDARY); f=gpd.read_file(FACILITIES); s=gpd.read_file(SETTLEMENTS); t=pd.read_csv(TABLE)
    for n,g in [('boundary',b),('facilities',f),('settlements',s)]:
        if g.crs is None: raise ValueError(f'{n} layer has no CRS')
    return b.to_crs(CRS),f.to_crs(CRS),s.to_crs(CRS),t

def make_grid(boundary):
    """Create 10 km polygons clipped to the district boundary."""
    geom=boundary.geometry.union_all(); x0,y0,x1,y1=geom.bounds; cells=[]; i=1
    x=math.floor(x0/GRID_M)*GRID_M
    while x<x1:
        y=math.floor(y0/GRID_M)*GRID_M
        while y<y1:
            g=box(x,y,x+GRID_M,y+GRID_M).intersection(geom)
            if not g.is_empty and g.area>0: cells.append({'cell_id':f'VIL-{i:03d}','geometry':g}); i+=1
            y+=GRID_M
        x+=GRID_M
    grid=gpd.GeoDataFrame(cells,geometry='geometry',crs=CRS)
    if grid.empty: raise ValueError('No grid cells created; check boundary CRS')
    return grid

def get_dem(bounds):
    """Download public Copernicus GLO-90 COG tiles and mosaic them locally."""
    minx,miny,maxx,maxy=bounds; tiles=[]
    for lat in range(math.floor(miny),math.ceil(maxy)):
        for lon in range(math.floor(minx),math.ceil(maxx)):
            ns='N' if lat>=0 else 'S'; ew='E' if lon>=0 else 'W'
            name=f'Copernicus_DSM_COG_30_{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00_DEM'
            folder=CACHE/name; tif=folder/(name+'.tif'); folder.mkdir(parents=True,exist_ok=True)
            if not tif.exists():
                url=f'https://copernicus-dem-90m.s3.eu-central-1.amazonaws.com/{name}/{name}.tif'
                log.info('Downloading DEM tile %s',name)
                r=requests.get(url,timeout=240)
                if r.status_code == 404:
                    log.warning('DEM tile unavailable (likely ocean/no-data): %s', name)
                    continue
                r.raise_for_status()
                tif.write_bytes(r.content)
            tiles.append(tif)

    if not tiles:
        raise RuntimeError('No Copernicus DEM tiles were available for the study area.')

    srcs=[rasterio.open(p) for p in tiles]
    try:
        arr,transform=merge(srcs); profile=srcs[0].profile.copy()
        profile.update(driver='GTiff',height=arr.shape[1],width=arr.shape[2],transform=transform,compress='deflate')
        dest=CACHE/'villupuram_glo90_mosaic.tif'
        with rasterio.open(dest,'w',**profile) as ds: ds.write(arr)
    finally:
        for ds in srcs: ds.close()
    return dest

def vector_indicators(grid,fac,sett,table):
    """Calculate facility and settlement counts, nearest distance and joined population."""
    fac=fac[fac.geometry.notna() & ~fac.geometry.is_empty].copy(); fac.geometry=fac.geometry.representative_point()
    sett=sett[sett.geometry.notna() & ~sett.geometry.is_empty].copy(); sett.geometry=sett.geometry.representative_point()
    # Name join: settlement feature name -> population table name.
    sn=pick_name(sett.columns); tn=pick_name(table.columns)
    pop_candidates=[c for c in table.columns if c!=tn and any(k in str(c).lower() for k in ('population','pop','people','total'))]
    if not pop_candidates: pop_candidates=[c for c in table.columns if c!=tn and pd.to_numeric(table[c],errors='coerce').notna().any()]
    if not pop_candidates: raise ValueError(f'No numeric population field in table: {list(table.columns)}')
    pc=pop_candidates[0]
    available_col=next((c for c in table.columns if str(c).lower()=='population_available'),None)
    keep=[tn,pc]+([available_col] if available_col else [])
    table=table[keep].copy(); table['_key']=table[tn].map(norm)
    rename={pc:'_table_population'}
    if available_col: rename[available_col]='_table_population_available'
    table=table.rename(columns=rename)
    sett['_key']=sett[sn].map(norm)
    join_cols=['_key','_table_population']+(['_table_population_available'] if available_col else [])
    sett=sett.merge(table.drop_duplicates('_key')[join_cols],on='_key',how='left')
    matched=int(sett['_table_population'].notna().sum())
    name_matches=int(sett['_table_population_available'].notna().sum()) if available_col else matched
    log.info('Settlement-name join matched %s/%s features; population values available for %s',name_matches,len(sett),matched)
    if matched==0: log.warning('No population values are available; population indicator will remain missing.')
    sett['_table_population']=pd.to_numeric(sett['_table_population'],errors='coerce')
    if available_col:
        sett['_table_population_available']=sett['_table_population_available'].fillna(False).astype(bool)
    else:
        sett['_table_population_available']=sett['_table_population'].notna()
    fj=gpd.sjoin(fac[['geometry']],grid[['cell_id','geometry']],how='left',predicate='within')
    fc=fj.groupby('cell_id').size().rename('health_facility_count')
    result=grid.merge(fc,on='cell_id',how='left'); result.health_facility_count=result.health_facility_count.fillna(0).astype(int)
    sj=gpd.sjoin(sett[['geometry','_table_population','_table_population_available']],grid[['cell_id','geometry']],how='left',predicate='within')
    sc=sj.groupby('cell_id').size().rename('settlement_count')
    ps=sj.groupby('cell_id')['_table_population'].sum(min_count=1).rename('joined_population')
    pa=sj.groupby('cell_id')['_table_population_available'].sum().rename('population_records_available')
    result=result.merge(sc,on='cell_id',how='left').merge(ps,on='cell_id',how='left').merge(pa,on='cell_id',how='left')
    result['settlement_count']=result['settlement_count'].fillna(0)
    result['population_records_available']=result['population_records_available'].fillna(0).astype(int)
    if fac.empty: result['nearest_facility_km']=np.nan
    else:
        centres=result[['cell_id','geometry']].copy(); centres.geometry=centres.geometry.centroid
        near=gpd.sjoin_nearest(centres,fac[['geometry']],how='left',distance_col='dist_m')
        nd=near.groupby('cell_id').dist_m.min().div(1000).rename('nearest_facility_km')
        result=result.merge(nd,on='cell_id',how='left')
    return result

def raster_indicator(grid,dem):
    """Calculate mean DEM elevation in metres within each grid polygon."""
    vals=[]
    with rasterio.open(dem) as src:
        for geom in grid.to_crs('EPSG:4326').geometry:
            try:
                a,_=mask(src,[mapping(geom)],crop=True,filled=False); v=a[0].compressed(); v=v[np.isfinite(v)]
                vals.append(float(v.mean()) if v.size else np.nan)
            except ValueError: vals.append(np.nan)
    out=grid.copy(); out['mean_elevation_m']=vals; return out

def save_outputs(gdf):
    """Write GeoPackage, CSV and a choropleth PNG with a legend."""
    gdf.to_file(OUT/'villupuram_indicators.gpkg',layer='grid_indicators',driver='GPKG')
    gdf.drop(columns='geometry').to_csv(OUT/'villupuram_indicators.csv',index=False)
    fig,ax=plt.subplots(figsize=(10,9)); gdf.plot(column='nearest_facility_km',ax=ax,cmap='viridis',legend=True,
      edgecolor='white',linewidth=.35,missing_kwds={'color':'lightgrey','label':'No data'},
      legend_kwds={'label':'Nearest health facility (km)','shrink':.7})
    ax.set_title('Villupuram Healthcare Accessibility - 10 km Grid'); ax.set_axis_off(); fig.tight_layout()
    fig.savefig(OUT/'villupuram_indicator_map.png',dpi=220,bbox_inches='tight'); plt.close(fig)

def main():
    """Run all five pipeline stages and log validation warnings and summary metrics."""
    log.info('STAGE 1/5: Read and validate source datasets'); b,f,s,t=read_inputs()
    log.info('Loaded boundary=%d facilities=%d settlements=%d table_rows=%d',len(b),len(f),len(s),len(t))
    log.info('STAGE 2/5: Build clipped 10 km grid'); grid=make_grid(b)
    log.info('STAGE 3/5: Spatial joins, nearest distance and name-based population join'); result=vector_indicators(grid,f,s,t)
    log.info('STAGE 4/5: Download Copernicus DEM and calculate raster statistic')
    dem=get_dem(tuple(b.to_crs('EPSG:4326').total_bounds)); result=raster_indicator(result,dem)
    log.info('STAGE 5/5: Quality checks and exports')
    if result.health_facility_count.sum()==0: log.warning('No facilities assigned to grid cells')
    if result.mean_elevation_m.notna().sum()==0: log.warning('No valid raster elevation values found')
    if result.nearest_facility_km.isna().any(): log.warning('Some grid cells have no nearest-facility distance')
    if result.joined_population.sum()==0: log.warning('Joined population total is zero; inspect name matching')
    if result.population_records_available.sum() < result.settlement_count.sum(): log.warning('Population coverage is incomplete: only %d of %d settlements have population values', int(result.population_records_available.sum()), int(result.settlement_count.sum()))
    save_outputs(result)
    log.info('RESULTS grid_cells=%d facilities_assigned=%d settlements_assigned=%d population_total=%.0f mean_elevation_m=%.2f',
      len(result),int(result.health_facility_count.sum()),int(result.settlement_count.sum()),
      float(result.joined_population.sum()),float(result.mean_elevation_m.mean()))
    log.info('PIPELINE COMPLETED')

if __name__=='__main__': main()
