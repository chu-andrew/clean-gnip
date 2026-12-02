from __future__ import annotations

import polars as pl

from gnip.cell_stats import (
    Weighting,
    propagated_tritium_error_expr,
    unweighted_isotope_exprs,
    weighted_isotope_expr,
    weighting_flag_expr,
)
from gnip.constants import ISOTOPE_COLS, STATION_KEY_COLS

# Identifies a grid cell-month.
CELL_KEY: list[str] = ["year", "month", "latitude", "longitude"]

GRID_CSV_COLS: list[str] = [
    *CELL_KEY,
    "station_count",
    "record_count",
    *(
        f"{iso}{suffix}"
        for iso in ISOTOPE_COLS
        for suffix in ("", "_weighting", "_unweighted", "_std", "_n")
    ),
    "H3_Error",
    "Precipitation",
    "Air_Temperature",
    "Vapor_Pressure",
    "elevation_mean",
    "elevation_min",
    "elevation_max",
]


def cell_center(coord: str, lo: float, hi: float, resolution: float) -> pl.Expr:
    n_cells = round((hi - lo) / resolution)
    index = ((pl.col(coord) - lo) / resolution).floor().clip(0, n_cells - 1)
    return lo + (index + 0.5) * resolution


def collapse_station_months(df: pl.DataFrame) -> pl.DataFrame:
    """Remove extra records for the same station and month.

    Some stations have more than one record in a month. Exact duplicates are
    dropped. If the records differ, we keep the one with the most isotope values,
    then the most other values. If that's still a tie, we keep all of them.
    They all go into the cell mean, but the station only counts once.
    """
    OTHER_MEASURED_COLS: list[str] = [
        "H3 Error",
        "Precipitation",
        "Air Temperature",
        "Vapour Pressure",
    ]

    keys = STATION_KEY_COLS + ["year", "month"]

    df = df.unique(
        subset=keys + ISOTOPE_COLS + OTHER_MEASURED_COLS,
        keep="first",
        maintain_order=True,
    )

    # One isotope field outweighs all four other fields.
    n_iso = pl.sum_horizontal(pl.col(c).is_not_null() for c in ISOTOPE_COLS)
    n_other = pl.sum_horizontal(pl.col(c).is_not_null() for c in OTHER_MEASURED_COLS)
    score = n_iso * 10 + n_other

    return df.filter(score == score.max().over(keys))


def prepare_station_months(
    df: pl.DataFrame, resolution: float
) -> tuple[pl.DataFrame, pl.DataFrame]:
    df = df.with_columns(
        pl.col("Date").dt.year().alias("year"),
        pl.col("Date").dt.month().alias("month"),
        cell_center("Latitude", -90.0, 90.0, resolution).alias("latitude"),
        cell_center("Longitude", -180.0, 180.0, resolution).alias("longitude"),
    )

    record_counts = df.group_by(CELL_KEY).agg(pl.len().alias("record_count"))

    return collapse_station_months(df), record_counts


def gridded_table(df: pl.DataFrame, resolution: float) -> pl.DataFrame:
    obs, record_counts = prepare_station_months(df, resolution)

    cells = obs.group_by(CELL_KEY).agg(
        *(weighted_isotope_expr(iso) for iso in ISOTOPE_COLS),
        *(weighting_flag_expr(iso) for iso in ISOTOPE_COLS),
        *(e for iso in ISOTOPE_COLS for e in unweighted_isotope_exprs(iso)),
        propagated_tritium_error_expr(),
        pl.col("Precipitation").mean(),
        pl.col("Air Temperature").mean().alias("Air_Temperature"),
        pl.col("Vapour Pressure").mean().alias("Vapor_Pressure"),
        pl.col("Altitude").mean().alias("elevation_mean"),
        pl.col("Altitude").min().alias("elevation_min"),
        pl.col("Altitude").max().alias("elevation_max"),
        pl.struct(STATION_KEY_COLS).n_unique().alias("station_count"),
    )

    return cells.join(record_counts, on=CELL_KEY).sort(CELL_KEY).select(GRID_CSV_COLS)


def grid_summary_stats(df: pl.DataFrame, resolution: float) -> dict[str, float | int]:
    def pct(k: int, of: int) -> float:
        return 100.0 * k / of if of else 0.0

    obs, _ = prepare_station_months(df, resolution)
    station = pl.struct(STATION_KEY_COLS)

    n_stations = obs.select(station.n_unique()).item()
    n_with_h3 = obs.filter(pl.col("H3").is_not_null()).select(station.n_unique()).item()

    out: dict[str, float | int] = {
        "resolution_deg": resolution,
        "stations": n_stations,
        "stations_with_tritium": n_with_h3,
        "pct_stations_with_tritium": pct(n_with_h3, n_stations),
    }
    for iso in ISOTOPE_COLS:
        cells = (
            obs.filter(pl.col(iso).is_not_null())
            .group_by(CELL_KEY)
            .agg(station.n_unique().alias("n"), weighting_flag_expr(iso).alias("flag"))
        )
        multi = cells.filter(pl.col("n") >= 2)
        incomplete = multi.filter(
            pl.col("flag").is_in([Weighting.PARTLY_WEIGHTED, Weighting.UNWEIGHTED])
        )
        unweighted = multi.filter(pl.col("flag") == Weighting.UNWEIGHTED)
        out |= {
            f"{iso}_cell_months": len(cells),
            f"{iso}_multi_station": len(multi),
            f"{iso}_incompletely_weighted": len(incomplete),
            f"{iso}_unweighted": len(unweighted),
            f"pct_{iso}_multi_station": pct(len(multi), len(cells)),
            f"pct_{iso}_incompletely_weighted": pct(len(incomplete), len(cells)),
            f"pct_{iso}_multi_station_incompletely_weighted": pct(
                len(incomplete), len(multi)
            ),
        }
    return out
