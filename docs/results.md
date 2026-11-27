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

## Run 2: ERA5-Land for the whole period
- Hutton days:
- Days quarantined:
- Does the 2017 jump disappear?
- Areas with most risk days:
- Months with most risk days:
- Trend 2015-2025:
  Screenshots: after_era5land_trend.png, after_era5land_months.png