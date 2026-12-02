# clean-gnip

![GNIP stations, and mean δ¹⁸O and δ²H over all sampled months on the 5° grid](output/figures/gnip_maps.png)

Converts [IAEA/WMO GNIP monthly station data](https://www.iaea.org/services/networks/gnip) into monthly gridded averages of isotopes in precipitation.

The data pipeline loads the per-station CSVs, cleans the data (blanks values with a "rejected" comment, negative precipitation, etc), and computes an average per (grid cell, month).

## Output schema

`<iso>` is one of {`O18`, `H2`, `H3`}.

| Column                                             | Unit            | Meaning                                                                                               |
| -------------------------------------------------- | --------------- | ----------------------------------------------------------------------------------------------------- |
| `year`, `month`                                    |                 | Month of the samples                                                                                  |
| `latitude`, `longitude`                            | degrees         | Center of the grid cell                                                                               |
| `station_count`                                    |                 | Number of stations in the cell                                                                        |
| `record_count`                                     |                 | Number of raw records in the cell                                                                     |
| `O18`, `H2`                                        | ‰ VSMOW         | Precipitation-weighted mean                                                                           |
| `H3`                                               | TU              | Precipitation-weighted mean                                                                           |
| `<iso>_weighting`                                  |                 | How the weighted mean was formed: `none`, `single`, `all_weighted`, `partly_weighted` or `unweighted` |
| `<iso>_unweighted`                                 | same as `<iso>` | Unweighted mean                                                                                       |
| `<iso>_std`                                        | same as `<iso>` | Standard deviation between stations                                                                   |
| `<iso>_n`                                          |                 | Number of stations with a value                                                                       |
| `H3_Error`                                         | TU              | Propagated error of `H3`                                                                              |
| `Precipitation`                                    | mm              | Mean monthly precipitation                                                                            |
| `Air_Temperature`                                  | °C              | Mean air temperature                                                                                  |
| `Vapor_Pressure`                                   | hPa             | Mean vapor pressure                                                                                   |
| `elevation_mean`, `elevation_min`, `elevation_max` | m               | Station elevation                                                                                     |
