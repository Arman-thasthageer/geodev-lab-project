"""Reusable Week 14 geospatial helper functions."""
import re
import pandas as pd

def normalize_name(value):
    """Normalize a place name for table joins."""
    return re.sub(r'[^a-z0-9]','',str(value).strip().lower())

def find_name_column(columns):
    """Find a likely settlement or village name column."""
    for col in columns:
        if any(x in str(col).lower() for x in ('name','village','settlement')): return col
    raise ValueError('No place-name column found')

def find_numeric_column(frame, exclude=None):
    """Find a column containing numeric values."""
    for col in frame.columns:
        if col not in (exclude or []) and pd.to_numeric(frame[col],errors='coerce').notna().any(): return col
    raise ValueError('No numeric column found')

def validate_crs(layer, label):
    """Check that a spatial layer declares a coordinate reference system."""
    if layer.crs is None: raise ValueError(f'{label} has no CRS')
    return True

def summarize(frame):
    """Return descriptive statistics for numeric indicators."""
    return frame.select_dtypes(include='number').describe().round(2)
