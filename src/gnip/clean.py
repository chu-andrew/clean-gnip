"""
Clean fields by blanking:
- all isotopes, if the comment is "rejected";
- any isotope whose value is cited as rejected in the comment
  ("Rejected value(s): d18O: x, d2H: y, 3H: z");
- H3 Error, whenever H3 is blanked;
- Precipitation, if negative.
"""

from __future__ import annotations

import polars as pl


def clean(df: pl.DataFrame) -> pl.DataFrame:
    comment = pl.col("Comment").str.to_lowercase().str.strip_chars()
    rejected = comment == "rejected"

    def cited_as_rejected(col: str, label: str) -> pl.Expr:
        cited = comment.str.extract(rf"{label}:\s*([+-]?\d+\.?\d*)").cast(pl.Float64)
        still_present = (pl.col(col) - cited).abs() <= 0.05
        return comment.str.contains("reject") & still_present

    remove = {
        "O18": rejected | cited_as_rejected("O18", "d18o"),
        "H2": rejected | cited_as_rejected("H2", "d2h"),
        "H3": rejected | cited_as_rejected("H3", "3h"),
        "Precipitation": pl.col("Precipitation") < 0,
    }
    remove["H3 Error"] = remove["H3"]

    return df.with_columns(
        pl.when(cond.fill_null(False)).then(None).otherwise(pl.col(col)).alias(col)
        for col, cond in remove.items()
    )
