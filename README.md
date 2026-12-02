# clean-gnip

Converts [IAEA/WMO GNIP monthly station data](https://www.iaea.org/services/networks/gnip) into monthly gridded averages of isotopes in precipitation.

The data pipeline loads the per-station CSVs, cleans the data (blanks values with a "rejected" comment, negative precipitation, etc), and computes an average per (grid cell, month).
