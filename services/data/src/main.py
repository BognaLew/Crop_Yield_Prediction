import os
from pathlib import Path

from pyspark.sql import SparkSession

from netcdf_data_loader import  NetCDFDataLoader
from raw_data_loader import RawDataLoader
from utils import read_raster_time_series


# Load constants

DATA_DIR = os.getenv("DATA_DIR")
RAW_SUBDIR = os.getenv("RAW_SUBDIR")
PREPROCESSED_SUBDIR = os.getenv("PREPROCESSED_SUBDIR")

GROUP_COLUMNS = os.getenv("GROUP_COLUMNS").split(",")
METADATA_COLUMNS = os.getenv("METADATA_COLUMNS").split(",")

# Test NetCDFDataLoader
processed_data_dir=Path(os.path.join(DATA_DIR, PREPROCESSED_SUBDIR))

with NetCDFDataLoader(
    nc_path=processed_data_dir,
    group_columns=GROUP_COLUMNS,
    metadata_columns=METADATA_COLUMNS,
) as loader:

    print("Number of fields:", len(loader))
    i = 0

    for field in loader:

        print("\nFarm:", field["farm_identifier"])
        print("Field:", field["field_shared_name"])

        print("X shape:", field["X"].shape)
        print("y shape:", field["y"].shape)
            
        print("Years:", field["metadata"]["year"])
        print("Dates:", field["metadata"]["times"])

        i+=1
        if i == 3:
            break

# Test RawDataLoader
raw_data_dir=Path(os.path.join(DATA_DIR, RAW_SUBDIR))

spark = (
    SparkSession.builder
    .appName("CropYieldPrediction")
    .getOrCreate()
)

loader = RawDataLoader(
    data_dir=raw_data_dir,
    spark=spark,
    batch_size=4,
    partitions=4,
)

for batch_idx, batch in enumerate(loader):
    print(f"Processing batch: {batch_idx}")
    print(f"Number of fields: {len(batch)}")

    for field in batch:
        print("Field:", field["field_id"])

        rasters = read_raster_time_series(
            raster_paths=field["paths"]["s2_images"]
        )

        for (image, date) in rasters:
            print("Image shape:", image.shape)
            print("Dates:", date)
            print()
            break
    break
    
spark.stop()
