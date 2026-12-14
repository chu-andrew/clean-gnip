"""Run the pipeline: raw GNIP station CSVs in, CSV and NetCDF out.

Writes to --output-dir:
  gnip_all_stations.csv              all records, cleaned
  gnip_gridded_monthly_<res>deg.csv  one row per cell-month with data
  gnip_gridded_monthly_<res>deg.nc   same data on a (time, latitude, longitude) grid
  gnip_summary_stats.csv             one row per resolution
"""

import argparse
from pathlib import Path

import polars as pl

from gnip.clean import clean
from gnip.grid import grid_summary_stats, gridded_table
from gnip.load import load_and_concatenate
from gnip.netcdf import write_gridded_nc


def main() -> None:
    parser = argparse.ArgumentParser(description="Grid GNIP station data by month.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    parser.add_argument(
        "--resolution", type=float, nargs="+", default=[1.0, 5.0], help="in degrees"
    )
    args = parser.parse_args()
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)

    df = clean(load_and_concatenate(args.data_dir))
    df.write_csv(out / "gnip_all_stations.csv")

    stats = []
    for res in args.resolution:
        grid = gridded_table(df, res)
        grid.write_csv(out / f"gnip_gridded_monthly_{res:g}deg.csv")
        write_gridded_nc(grid, res, out / f"gnip_gridded_monthly_{res:g}deg.nc")
        stats.append(grid_summary_stats(df, res))
    pl.DataFrame(stats).write_csv(out / "gnip_summary_stats.csv")

    print(f"Wrote {len(df):,} records to {out}/")


if __name__ == "__main__":
    main()
