from pathlib import Path
from typing import Any

import xarray as xr
import numpy as np


class NetCDFDataLoader:
    """
    Dataloader for a dataset in the NetCDF format. Reads data from a single 
    file and groups observations by unique combinations of the specified 
    grouping columns.

    Attributes:
        ds (xarray.Dataset): Dataset loaded from the NetCDF file.
        group_columns (list[str]): Column names used to group observations.
        metadata_columns (list[str]): Column names containing metadata
            associated with each group.
        groups (list): List of groups, where each group consists of
            a tuple containing grouping keys and the corresponding
            observations.
    """

    def __init__(
            self, 
            nc_path: Path,
            group_columns: list[str],
            metadata_columns: list[str],
        ):
        """
        Initializes the data loader and loads the NetCDF dataset. Opens the 
        specified NetCDF file, extracts grouping information and creates groups 
        of observations based on unique combinations of the specified grouping 
        columns.

        Args:
            nc_path (Path): Path to the NetCDF file.
            group_columns (list[str]): Column names used to group
                observations (e.g. farm identifier and field name).
            metadata_columns (list[str]): Column names containing
                metadata to be extracted for each group.
        """

        self.ds = xr.open_dataset(nc_path)

        self.group_columns = group_columns
        self.metadata_columns = metadata_columns

        grouping_data = self.ds[
            self.group_columns
        ].to_dataframe().reset_index()

        self.groups = list(
            grouping_data.groupby(
                self.group_columns,
                sort=False
            )
        )

    def __len__(self) -> int:
        """
        Returns the number of unique groups in the dataset.

        Returns:
            int: Number of unique combinations of grouping columns.
        """
        return len(self.groups)

    def __iter__(self):
        """
        Iterates over the dataset groups and yields their observations. Each 
        iteration returns a dictionary containing the identifiers of the group, 
        its metadata, input features (X), and target values (y).

        Yields:
            dict: Dictionary containing:
                - farm_identifier: Identifier of the farm.
                - field_shared_name: Name of the field.
                - metadata (dict): Metadata associated with the group.
                - bands (list[str]): Names of the features in the last
                    dimension of X.
                - row (numpy.ndarray): Row index of each observation in the
                    field raster.
                - col (numpy.ndarray): Column index of each observation in the
                    field raster.
                - X (numpy.ndarray): Input features for all observations
                    belonging to the group, with shape
                    (observation, time_step, band).
                - y (numpy.ndarray): Target values for all observations
                    belonging to the group.
        """

        bands = self.ds["band"].values.tolist()

        for (farm_id, field_name), group in self.groups:
            indices = group["index"].values  # Original indices

            records = self.ds.sel(index=indices)

            metadata = {
                column: self._decode(column, records[column].values[0])
                for column in self.metadata_columns
            }
            X = records["sample"].values
            y = records["target"].values

            yield {
                "farm_identifier": self._decode("farm_identifier", farm_id),
                "field_shared_name": self._decode(
                    "field_shared_name", field_name
                ),
                "metadata": metadata,
                "bands": bands,
                "row": records["row"].values,
                "col": records["col"].values,
                "X": X,
                "y": y
            }

    def _decode(self, column: str, value: Any) -> Any:
        """
        Maps an integer code to its label. The labels are stored in the
        attributes of each variable and differ between country files.

        Args:
            column (str): Name of the variable the value comes from.
            value (Any): Value read from the dataset.

        Returns:
            Any: Label of the code, or the value itself if the variable is not
                encoded.
        """
        labels = self.ds[column].attrs
        return labels[str(value)] if labels else value

    def close(self):
        """
        Closes the underlying NetCDF dataset. Should be called when the data 
        loader is no longer needed.
        """
        self.ds.close()

    def __enter__(self):
        """
        Returns the data loader when entering a context manager.

        Returns:
            NetCDFDataLoader: The current data loader instance.
        """
        return self


    def __exit__(self, exc_type, exc_value, traceback):
        """
        Closes the underlying NetCDF dataset when exiting a context manager.

        Args:
            exc_type: Type of the exception raised in the context, if any.
            exc_value: Exception raised in the context, if any.
            traceback: Traceback of the exception, if any.
        """
        self.close()
