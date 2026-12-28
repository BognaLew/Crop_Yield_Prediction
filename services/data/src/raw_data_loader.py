
from pathlib import Path
from typing import Iterator
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import Row
import json


class RawDataLoader:
    """
    Dataloader for geospatial field data. First creates a manifest containing 
    paths to the available data. Actual metadata and file listings are loaded
    lazily during iteration.

    Attributes:
        data_dir (Path): Root directory containing dataset.
        spark (SparkSession): Active Spark session used to create and process 
            the manifest.
        batch_size (int): Number of field records returned in each batch.
        partitions (int): Number of partitions used for the manifest.
        manifest (DataFrame): Spark DataFrame containing the index
            of available fields and their associated data paths.
        _record_count (int): Number of records in the dataset.
    """

    def __init__(
        self,
        data_dir: str | Path,
        spark: SparkSession,
        batch_size: int = 4,
        partitions: int = 4,
    ):
        """
        Initializes the data loader and builds the field manifest.

        Args:
            data_dir (str | Path): Root directory containing subdirectories 
                with individual field data.
            spark (SparkSession): Active Spark session.
            batch_size (int): Number of fields to include in each batch.
                Defaults to 4.
            partitions (int): Number of partitions for the manifest.
                Defaults to 4.

        Raises:
            FileNotFoundError: If the root data directory does not exist.
            ValueError: If no field directories are found or if
                batch_size or partitions is less than 1.
        """
        if batch_size < 1:
            raise ValueError("batch_size must be greater than 0")

        if partitions < 1:
            raise ValueError("partitions must be greater than 0")

        self.data_dir = Path(data_dir)

        if not self.data_dir.is_dir():
            raise FileNotFoundError(
                f"Data directory does not exist: {self.data_dir}"
            )
        
        self.spark = spark
        self.batch_size = batch_size
        self.partitions = partitions

        self.manifest = self._build_manifest()

    def _build_manifest(self) -> DataFrame:
        """
        Creates a manifest containing paths to the data associated with each 
        field. The method does not load raster data or parse metadata files.

        Returns:
            DataFrame: Spark DataFrame containing one row per field. Each row 
                stores the field identifier and paths to its associated data.

        Raises:
            ValueError: If no field directories are found.
        """
        records = []

        for field_dir in self.data_dir.iterdir():
            if not field_dir.is_dir():
                continue

            records.append({
                "field_id": field_dir.name,
                "root": str(field_dir),
                "metadata": str(
                    next(field_dir.glob("metadata-*.json"), "")
                ),
                "s2_images": str(field_dir / "s2_images"),
                "scl_masks": str(field_dir / "scl_masks"),
                "dem": str(field_dir / "dem"),
                "soil": str(field_dir / "soil"),
                "weather": str(field_dir / "weather"),
                "yield_masks": str(field_dir / "yield_masks"),
            })

        if not records:
            raise ValueError(f"No records found in {self.data_dir}")

        self._record_count = len(records)
        return (
            self.spark.createDataFrame(records)
            .repartition(self.partitions)
        )

    def __len__(self) -> int:
        """
        Returns the total number of fields indexed in the manifest.

        Returns:
            int: Number of indexed fields.
        """
        return self._record_count

    def __iter__(self) -> Iterator[list[dict]]:
        """
        Iterates over the indexed fields and yields batches of records. Raster 
        and other data files are not loaded into memory by this method.

        Yields:
            list[dict[str, Any]]: A batch of field records.
                Each record contains:
                    - field_id (str): Unique field identifier.
                    - metadata (dict): Field metadata loaded from
                        the corresponding JSON file.
                    - paths (dict): Paths to the field's associated
                        data files, grouped by data type.
        """
        batch = []

        rows = self.manifest.toLocalIterator(
            prefetchPartitions=False
        )

        for row in rows:
            record = self._load_record(row)
            batch.append(record)

            if len(batch) >= self.batch_size:
                yield batch
                batch = []

        if batch:
            yield batch

    def _load_record(self, row: Row) -> dict:
        """
        Loads metadata and indexes data files for a single field.

        The method reads the field's metadata JSON file and retrieves
        paths to the available data files. Raster and CSV files
        themselves are not loaded into memory.

        Args:
            row (Row): Spark Row containing the field identifier
                and paths to its associated data directories.

        Returns:
            dict[str, Any]: Dictionary containing:
                - field_id (str): Unique field identifier.
                - metadata (dict): Parsed metadata from the JSON file.
                - paths (dict): Sorted lists of file paths grouped
                    by data type.
        """
        metadata = {}
        if row.metadata:
            with open(row.metadata, encoding="utf-8") as f:
                metadata = json.load(f)

        return {
            "field_id": row.field_id,
            "metadata": metadata,
            "paths": {
                "s2_images": sorted(
                    Path(row.s2_images).glob("*.tif")
                ),
                "scl_masks": sorted(
                    Path(row.scl_masks).glob("*.tif")
                ),
                "dem": sorted(
                    Path(row.dem).glob("*.tif")
                ),
                "soil": sorted(
                    Path(row.soil).glob("*.tif")
                ),
                "weather": sorted(
                    Path(row.weather).glob("*.csv")
                ),
                "yield_masks": sorted(
                    Path(row.yield_masks).glob("*.tif")
                ),
            },
        }
