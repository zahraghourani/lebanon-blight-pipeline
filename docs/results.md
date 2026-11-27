# Results log (for the report)

## Run 1: default model (best_match), 27 Nov 2026
- Files extracted: 121 (1 GeoNames + 10 towns x 12 years)
- Hours extracted: 1,042,320; hours quarantined: 0
- Days built: 43,440; days quarantined: 20 (first and last day of the period
  for each town, cut short because GMT and Beirut midnight differ); days loaded: 43,420
- Row count check: 43,420 + 20 = 43,440 = 10 towns x 4,344 days
- Hutton days: 3,663
- Run time: 458 s (extraction); 2.6 s with --skip-extract
- Re-run with --skip-extract twice: identical counts (idempotent)
- Problem found: step change in 2017 (Srifa 29 -> 108 days, Tyre 73 -> 15).
  Default model mixes ERA5, ERA5-Land and ECMWF IFS (IFS from 2017).
  Screenshots: before_era5land_trend.png, before_era5land_months.png

## Run 2: ERA5-Land for the whole period, 27 Nov 2026 (final)
- Files extracted: 121; hours extracted: 1,042,320; hours quarantined: 0
- Days built: 43,440; days quarantined: 20; days loaded: 43,420 (same as run 1)
- Hutton days: 4,192 (3,835 in 2015-2025, 357 in 2026 up to 21 Nov); run 1 had 3,663
- Run time: 266 s
- The 2017 jump is gone: Srifa 29 -> 53 (was 108), Tyre 73 -> 94 (was 15).
  Towns now rise and fall together (2018 high, 2025 low for all), as real weather would.
  Screenshots: after_era5land_trend.png, after_era5land_months.png

### Where: average Hutton days per year, 2015-2025
| Town | Area | Average | Lowest year | Highest year |
|---|---|---|---|---|
| Tyre | South | 85.6 | 65 | 117 |
| Nabatieh | Nabatieh | 62.6 | 24 | 94 |
| Srifa | South | 42.0 | 10 | 71 |
| Aaitanit | Bekaa | 40.1 | 22 | 65 |
| Cheikhlar | Akkar | 37.0 | 17 | 49 |
| Halba | Akkar | 31.2 | 19 | 46 |
| Anjar | Bekaa | 21.5 | 10 | 43 |
| Zahle | Bekaa | 14.2 | 4 | 32 |
| Hermel | Baalbek-Hermel | 10.5 | 6 | 17 |
| Baalbek | Baalbek-Hermel | 3.8 | 0 | 8 |

Tyre has about 22 times as many risk days as Baalbek. The South and Nabatieh come
first, Akkar and West Bekaa (Aaitanit) next, and the central and north Bekaa last.

### When: average Hutton days per town, by month, 2015-2025
Jan 0.4, Feb 0.4, Mar 0.7, Apr 2.1, May 2.7, Jun 4.1, Jul 3.7,
Aug 5.3, Sep 5.8, Oct 5.2, Nov 3.1, Dec 1.3.
Risk is highest from August to October (September 5.8 days) and lowest from
January to March, when nights inland drop below 10 C. Tyre is the exception,
with risk days in every month and a peak in June and July.

### Trend: Hutton days per year, all ten towns
2015: 417, 2016: 327, 2017: 392, 2018: 509, 2019: 367, 2020: 317,
2021: 249, 2022: 303, 2023: 368, 2024: 397, 2025: 189, 2026 (to 21 Nov): 357.
No rising trend. Averages: 411 a year in 2015-2018, 309 in 2019-2022, 383 in 2023-2024.
A straight-line fit over 2015-2025 falls by about 13 days a year (all towns together),
but most of that comes from 2025; without 2025 the fall is about 7 a year. Eleven years
is too short to call this a trend, so the honest answer is: no sign of an increase.
2025 was the lowest year for every town, and 2026 is already near the average.