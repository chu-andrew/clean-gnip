from pathlib import Path

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

OUT = Path("output")
FIGURES = OUT / "figures"
RES = 5
GRAY = "#52514e"


def new_map(fig, position):
    ax = fig.add_subplot(position, projection=ccrs.Robinson())
    ax.set_global()
    ax.add_feature(cfeature.LAND, facecolor="#f0efec")
    ax.add_feature(cfeature.COASTLINE, edgecolor="#898781", linewidth=0.5, zorder=4)
    ax.spines["geo"].set_edgecolor("#c3c2b7")
    return ax


def cell_means(grid, iso):
    """Mean of each cell's monthly values, on a (lat, lon) array that is NaN where empty."""
    cells = grid.group_by("latitude", "longitude").agg(pl.col(iso).mean()).drop_nulls()
    rows = ((cells["latitude"] + 90) // RES).cast(int).to_numpy()
    cols = ((cells["longitude"] + 180) // RES).cast(int).to_numpy()
    arr = np.full((180 // RES, 360 // RES), np.nan)
    arr[rows, cols] = cells[iso].to_numpy()
    return arr


def main() -> None:
    plt.rcParams.update(
        {
            "font.family": ["Avenir Next", "Arial", "DejaVu Sans"],
            "mathtext.fontset": "custom",
            "mathtext.rm": "Avenir Next",
            "axes.titlesize": 12,
            "axes.titleweight": "semibold",
            "axes.titlelocation": "left",
        }
    )
    stations = (
        pl.read_csv(OUT / "gnip_all_stations.csv", infer_schema_length=None)
        .select("WMO Code", "Latitude", "Longitude")
        .unique(maintain_order=True)
    )
    grid = pl.read_csv(
        OUT / f"gnip_gridded_monthly_{RES}deg.csv", infer_schema_length=None
    )

    fig = plt.figure(figsize=(14, 10.5))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1], hspace=0.08, wspace=0.14)

    ax = new_map(fig, gs[0, :])
    ax.scatter(
        stations["Longitude"],
        stations["Latitude"],
        s=9,
        color="#2a78d6",
        edgecolors="white",
        linewidths=0.3,
        transform=ccrs.PlateCarree(),
        zorder=3,
    )
    ax.set_title("Stations")

    # Color ranges cover every cell. The H2 range is 8x the O18 range.
    isotopes = [
        ("O18", r"δ$^{18}$O", "viridis", -32, 2),
        ("H2", r"δ$^{2}$H", "plasma", -240, 16),
    ]
    for col, (iso, label, cmap, vmin, vmax) in enumerate(isotopes):
        arr = cell_means(grid, iso)
        ax = new_map(fig, gs[1, col])
        mesh = ax.pcolormesh(
            np.arange(-180, 181, RES),
            np.arange(-90, 91, RES),
            np.ma.masked_invalid(arr),
            cmap=cmap,
            vmin=vmin,
            vmax=vmax,
            transform=ccrs.PlateCarree(),
            zorder=3,
        )
        ax.set_title(f"Mean {label} over all sampled months, {RES}° grid")
        cb = fig.colorbar(
            mesh, ax=ax, orientation="horizontal", fraction=0.05, pad=0.04, aspect=40
        )
        cb.set_label(f"{label} (‰ VSMOW)")
        cb.outline.set_visible(False)

    fig.text(0.125, 0.015, "Data: IAEA/WMO GNIP, 1953–2020.", fontsize=9, color=GRAY)
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / "gnip_maps.png", dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    main()
