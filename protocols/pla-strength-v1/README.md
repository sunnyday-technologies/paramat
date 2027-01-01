# Open protocol: PLA strength by walls, infill and orientation

This is an open test plan. Anyone can run it. No one has committed to running it, and no results exist yet.

**Question:** how do wall count, infill and build direction change the tensile strength of one PLA on one printer?

## The set

| Factor | Levels |
|---|---|
| Walls | 2, 4, 6 |
| Infill | 15, 35, 55% |
| Solid reference | 4 walls, 100% infill |
| Direction | flat (XY), upright (Z) |
| Repeats | 5 per condition and direction |

That is 10 conditions x 2 directions x 5 repeats = **100 coupons in 10 print jobs**. [`plan.csv`](plan.csv) gives the print order, plate position, specimen ID and test order. [`results.csv`](results.csv) is the sheet to fill in.

## Keep these fixed

| Setting | Value |
|---|---|
| Filament | One PLA product, one color, one lot. Record all three. |
| Printer and nozzle | One printer, one 0.4 mm nozzle |
| Line width | 0.45 mm |
| Layer height | 0.20 mm |
| Top and bottom layers | 5 each with 2 walls, 9 each with 4 walls, 14 each with 6 walls |
| Infill pattern | Gyroid. Use aligned rectilinear at ±45 degrees for the 100% reference. |
| Temperatures, speed, fan, flow | One profile. Save the slicer project file and its SHA-256. |

**Why the top and bottom layers change with the walls.** Printed flat, a coupon has walls on two sides and top and bottom layers on the other two. Printed upright, it has walls on all four sides. With one fixed number of top and bottom layers, the upright coupon is more solid at the same settings, so it can look stronger than it is. These counts make the shell about equally thick on every side.

The wall count in this plan therefore stands for shell thickness. A flat result shows the effect of walls and top and bottom layers together, not of walls alone.

The 100% reference uses a different pattern, because gyroid is not made for 100%. Treat it as a reference point and not as the end of the infill series.

## Use a thicker coupon

Print the same coupon in both directions, with a **12 x 8 mm** narrow section, a 60 mm parallel length, 20 mm wide grips, 76 mm shoulder radii and about 150 mm total length.

A standard ASTM D638 Type I section (13 x 3.2 mm) does not work here. Printed upright, walls close all four sides. At 4 or 6 walls they fill the whole section, so infill has nothing left to change:

| Solid share of the section at 15 / 35 / 55% infill | 2 walls | 4 walls | 6 walls |
|---|---|---|---|
| 13 x 3.2 mm, upright | 0.68 / 0.76 / 0.83 | 1 / 1 / 1 | 1 / 1 / 1 |
| 12 x 8 mm, flat | 0.46 / 0.59 / 0.71 | 0.67 / 0.75 / 0.83 | 0.86 / 0.89 / 0.93 |
| 12 x 8 mm, upright | 0.44 / 0.57 / 0.70 | 0.67 / 0.75 / 0.83 | 0.85 / 0.88 / 0.92 |

The cost is that this is not a standard coupon. Do not compare its values directly with ISO 527 or ASTM D638 results. The shape is also untested, so print and break two upright pilots at 2 walls and 15% infill first. If they break at the shoulder or grip, change the shape before printing the set.

Expect loads of up to about 5 kN. Check the range of the test frame.

## Print

1. Dry the filament and record how.
2. Follow `plan.csv`. Each job holds one coupon of each condition in one direction.
3. Print the five blocks on at least two different days. Five days is better.
4. Keep 10 coupons on every plate, so layer time stays similar.
5. Mark the specimen ID on the grip, outside the narrow section.
6. Reprint nothing silently. If a coupon fails, record its fate. A replacement gets a new ID.

## Test

1. Condition at 23 C and 50% relative humidity for at least 40 hours, or record what you did.
2. Measure width and thickness at three points in the narrow section. Record the means.
3. Weigh each coupon.
4. Follow `test_order`. Pull at 5 mm/min until break.
5. Record peak load, load at break and where it broke.
6. Photograph the broken face with the ID and a scale in view. Record the SHA-256 of the file.

Allowed `fate` values: `issued`, `print_failed`, `damaged`, `rejected_before_test`, `tested`. Allowed `break_location` values: `in_gauge`, `outside_gauge`, `at_grip`, `slipped`, `did_not_break`, `not_tested`. Keep every row.

## Report

- Strength is peak load divided by measured width times thickness. This is strength over the whole section, including the gaps.
- Report the solid share of the section beside every strength. It lets a coupon be compared with a real part of another size. It does not by itself predict the strength of that part.
- For each condition give the mean, standard deviation, count and every single value.
- Include grip breaks and slips in the data, and show the means with and without them.

**What 5 repeats can show.** This plan assumes scatter of about 4.8% flat and 12.5% upright. At those levels, comparing two single conditions with 5 repeats each has a good chance (80%) of detecting a difference of about 10% flat but only about 25% upright. For a finer upright result, run `python generate.py --upright-repeats 10 --out my-run`, which gives 150 coupons and brings the upright figure to about 17%.

One filament on one printer describes that filament and that printer. Other combinations need their own runs.

## Optional: long-term load

The [hanging-weight test](hanging-weight/README.md) adds 42 bars and measures sag and breakage under a constant weight for six weeks.

## Share the results

1. Publish the raw sheet, photos, load curves and slicer project in a repository that issues a DOI, such as Zenodo. Use CC BY 4.0.
2. Each row can also be written as a [print outcome receipt](https://paramat3d.com/outcome-receipt-1.1.0.schema.json), version 1.1.0, using its `mechanical_test` block.
3. Send the DOI to paramat3d@sunn3d.com. Results are reviewed before they are added to the lookup.

ParaMat3D work is independently undertaken by Sunnyday Technologies. It is not sponsored, supported or endorsed by ASTM International, NIST or any other outside organization.

## Changes

**January 1, 2027.** Top and bottom layers now match the walls: 5, 9 or 14 instead of 4. The specimen IDs, print order and test order are the same. If you already printed with 4, keep the results and report 4 top and bottom layers.

License: protocol and data CC BY 4.0, code MIT.
