from datetime import datetime
import os
from pathlib import Path

import rasterio
import numpy as np

def read_raster(
   path: str | Path,
) -> np.ndarray:
    """
    Reads raster and returns it as numpy array.

    Args:
        path (str | Path): Path to the raster.
    
    Returns:
       np.ndarray: Loaded raster.
    """  
    
    with rasterio.open(path) as src:  
        return src.read()  

       
def read_raster_time_series(
    raster_paths: list[str] | list[Path],
) -> list[tuple[np.ndarray, datetime]]:
    """
    Reads time series of rasters.

    Args:
        raster_paths (list[str] | list[Path]): List of paths to rasters. 
    
    Returns:
        list[tuple[np.ndarray, datetime]]: List of pairs of loaded raster 
            and date.
    """
   
    loaded_pairs = []

    for path in sorted(raster_paths):       
        image = read_raster(path=path)     
        
        date = datetime.strptime(path.stem.split("_")[-1], "%Y%m%d").date()

        loaded_pairs.append((image, date))

    return loaded_pairs
