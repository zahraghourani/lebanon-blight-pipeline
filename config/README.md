# Towns

towns.csv is the documented list of towns the pipeline covers. Rule used to choose them:
two farming towns per agricultural governorate (three in the Bekaa), picked by hand from
the populated places in GeoNames. A population rule was not used because only 42 of the
3,723 populated places in GeoNames have a population figure.

The `town` column is only a reminder for people reading this file. The pipeline takes the
official name and the coordinates from GeoNames, using `geonameid`, and a data test stops
the run if a town is missing from GeoNames or has no coordinates.
