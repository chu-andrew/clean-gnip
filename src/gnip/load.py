from __future__ import annotations

from pathlib import Path

import polars as pl

RAW_SCHEMA: dict[str, type[pl.DataType]] = {
    "Group": pl.String,
    "Project": pl.String,
    "Site": pl.String,
    "Country": pl.String,
    "WMO Code": pl.String,
    "Latitude": pl.Float64,
    "Longitude": pl.Float64,
    "Altitude": pl.Float64,
    "Type of Site": pl.String,
    "Source of Information": pl.String,
    "Sample Name": pl.String,
    "Media Type": pl.String,
    "Date": pl.Date,
    "Begin of Period": pl.Date,
    "End of Period": pl.Date,
    "Comment": pl.String,
    "O18": pl.Float64,
    "O18 Provider": pl.String,
    "H2": pl.Float64,
    "H2 Provider": pl.String,
    "H3": pl.Float64,
    "H3 Error": pl.Float64,
    "H3 Provider": pl.String,
    "Precipitation": pl.Float64,
    "Air Temperature": pl.Float64,
    "Vapour Pressure": pl.Float64,  # GNIP's spelling; must match the raw header
}


def load_and_concatenate(data_dir: Path) -> pl.DataFrame:
    # "NA" should not be a null marker: it is the ISO country code for Namibia.
    df = pl.read_csv(
        str(data_dir / "*.csv"),
        schema_overrides=RAW_SCHEMA,
        null_values=["", "NaN", "null"],
    )

    # Every record must have a date: it decides which month the record is gridded into.
    assert df["Date"].null_count() == 0, "Missing Date values in raw data"

    return df
