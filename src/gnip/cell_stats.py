from __future__ import annotations

from enum import StrEnum

import polars as pl

from gnip.constants import STATION_KEY_COLS

PRECIP = pl.col("Precipitation")


class Weighting(StrEnum):
    """Cell weighted mean calculation metadata."""

    NONE = "none"  # no values
    SINGLE = "single"  # one value, used as is
    ALL_WEIGHTED = "all_weighted"  # all values have precipitation
    PARTLY_WEIGHTED = "partly_weighted"  # values without precipitation dropped
    UNWEIGHTED = "unweighted"  # no values have precipitation; plain mean


def weighted_isotope_expr(isotope_col: str) -> pl.Expr:
    """Precipitation-weighted mean, sum(P * x) / sum(P).

    Values without precipitation are omitted.
    If none have precipitation, this is a non-weighted average.
    """
    iso = pl.col(isotope_col)
    weighted = (PRECIP > 0) & iso.is_not_null()
    total_precip = PRECIP.filter(weighted).sum()

    return (
        pl.when(total_precip > 0)
        .then((PRECIP * iso).filter(weighted).sum() / total_precip)
        .otherwise(iso.mean())
        .alias(isotope_col)
    )


def weighting_flag_expr(isotope_col: str) -> pl.Expr:
    has_iso = pl.col(isotope_col).is_not_null()
    n_obs = has_iso.sum()
    n_weighted = ((PRECIP > 0) & has_iso).sum()

    return (
        pl.when(n_obs == 0)
        .then(pl.lit(Weighting.NONE))
        .when(n_obs == 1)
        .then(pl.lit(Weighting.SINGLE))
        .when(n_weighted == n_obs)
        .then(pl.lit(Weighting.ALL_WEIGHTED))
        .when(n_weighted > 0)
        .then(pl.lit(Weighting.PARTLY_WEIGHTED))
        .otherwise(pl.lit(Weighting.UNWEIGHTED))
        .alias(f"{isotope_col}_weighting")
    )


def propagated_tritium_error_expr() -> pl.Expr:
    """Propagated error of the H3 mean, sqrt(sum((w * error)^2)).

    Weights match the H3 mean: w = P / sum(P).
    If none have precipitation, w = 1/n.
    Null if any value in the mean lacks an error.
    """
    err = pl.col("H3 Error")
    has_h3 = pl.col("H3").is_not_null()
    has_err = err.is_not_null()

    # Weighted by precipitation.
    weighted = has_h3 & (PRECIP > 0)
    total_precip = PRECIP.filter(weighted).sum()
    weighted_err = (PRECIP * err).filter(weighted).pow(2).sum().sqrt() / total_precip
    weighted_complete = (weighted & has_err).sum() == weighted.sum()

    # No precipitation: equal weights.
    n_h3 = has_h3.sum()
    unweighted_err = err.filter(has_h3).pow(2).sum().sqrt() / n_h3
    unweighted_complete = (has_h3 & has_err).sum() == n_h3

    return (
        pl.when(total_precip > 0)
        .then(pl.when(weighted_complete).then(weighted_err))
        .otherwise(pl.when((n_h3 > 0) & unweighted_complete).then(unweighted_err))
        .alias("H3_Error")
    )


def unweighted_isotope_exprs(isotope_col: str) -> list[pl.Expr]:
    """Non-weighted average, sample standard deviation and station count.

    The standard deviation uses ddof=1.
    If there are fewer than two values, the standard deviation is null.
    Stations are counted once, however many values they have.
    """
    iso = pl.col(isotope_col)
    return [
        iso.mean().alias(f"{isotope_col}_unweighted"),
        iso.std(ddof=1).alias(f"{isotope_col}_std"),
        pl.struct(STATION_KEY_COLS)
        .filter(iso.is_not_null())
        .n_unique()
        .alias(f"{isotope_col}_n"),
    ]
