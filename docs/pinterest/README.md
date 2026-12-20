# Pinterest pin images (issue #1074)

`pins.csv` lists every tall (2:3, 1000x1500) pin image with its page, in Pinterest's bulk-upload
format (Pinterest > Create > Create Pin > Bulk create, upload a .csv). It is made by
`scripts/make_og_images.py`; don't edit it by hand, as the next run overwrites it.

Before uploading, fill in the `Pinterest board` column with a board that already exists on the
account (it is left blank on purpose). Pinterest caps how many rows one upload takes, so upload it in
chunks. The images are served from `https://passthelicense.com/assets/og/pin/` once this is merged.
Descriptions come from each page's meta description, so question counts in them reflect the bank on
the day the sheet was made.

Cheat sheet pins (#1750) are listed separately in `sheet-pins.csv`, made by `scripts/sheet_pdf.py`
(one 1000x1500 image per main cheat sheet, served from `https://passthelicense.com/assets/sheets/`). The
same board and upload steps apply.
