from pathlib import Path

import numpy as np
import polars as pl
import xarray as xr

from gnip.cell_stats import Weighting

# Weighting flags are stored as integers. A flag's position in this list is its code.
FLAGS = list(Weighting)


def write_gridded_nc(df: pl.DataFrame, resolution: float, path: Path) -> None:
    lat = -90.0 + (np.arange(round(180 / resolution)) + 0.5) * resolution
    lon = -180.0 + (np.arange(round(360 / resolution)) + 0.5) * resolution
    first_year, last_year = df["year"].min(), df["year"].max()
    months = np.arange(f"{first_year}-01", f"{last_year + 1}-01", dtype="datetime64[M]")

    t = ((df["year"] - first_year) * 12 + df["month"] - 1).to_numpy()
    i = np.searchsorted(lat, df["latitude"].to_numpy())
    j = np.searchsorted(lon, df["longitude"].to_numpy())

    axes = xr.Dataset(
        coords={
            "time": months.astype("datetime64[ns]"),
            "latitude": ("latitude", lat, {"units": "degrees_north"}),
            "longitude": ("longitude", lon, {"units": "degrees_east"}),
        },
        attrs={"resolution_deg": resolution},
    )
    axes.to_netcdf(path)

    for column in df.columns:
        if column in ("year", "month", "latitude", "longitude"):
            continue

        attrs = {}
        if column.endswith("_weighting"):
            values = df[column].replace_strict(FLAGS, range(len(FLAGS)), return_dtype=pl.Int8)
            attrs = {
                "flag_values": np.arange(len(FLAGS), dtype=np.int8),
                "flag_meanings": " ".join(FLAGS),
            }
        else:
            values = df[column]

        empty = np.nan if values.dtype.is_float() else 0
        grid = np.full((len(months), len(lat), len(lon)), empty, dtype=values.to_numpy().dtype)
        grid[t, i, j] = values.to_numpy()

        variable = xr.Dataset({column: (("time", "latitude", "longitude"), grid, attrs)})
        variable.to_netcdf(path, mode="a", encoding={column: {"zlib": True}})
