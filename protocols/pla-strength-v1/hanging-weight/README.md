# Hanging-weight creep test

An optional part of the [open PLA strength protocol](../README.md). Anyone can run it. No one has committed to running it, and no results exist yet.

**Question:** how much does a printed PLA bar keep sagging under a constant weight, does it break, and does the build direction matter?

A bar is clamped flat at one end, like a small shelf bracket. A weight hangs from the free end for six weeks. The sag is read with a ruler or dial gauge. Pulling the bar straight would need far heavier weights and would move it by only fractions of a millimetre.

## The set

| Factor | Levels |
|---|---|
| Direction | flat (weight bends the bar along its lines), upright (weight pulls the layers apart) |
| Load | 20, 40 and 60% of the short-term breaking weight in the same direction |
| Repeats | 5 per load and direction |
| Short-term breaking test | 5 bars per direction |
| No weight | 1 bar per direction, to show drift |

That is **42 bars in 2 print jobs, with 32 on the rack**. [`bars.csv`](bars.csv) gives the print order and rack station. [`readings.csv`](readings.csv) is the sheet to fill in.

## The bar

- 130 mm long, **12 mm wide and 6 mm thick**. Print it as a plain rectangular block with no holes.
- 3 walls, 100% infill, aligned rectilinear at ±45 degrees. Use the same filament, lot, printer and profile as the strength set, with 0.20 mm layers and 0.45 mm lines.
- Print flat bars on the 12 mm face. Print upright bars standing on end, with a brim if needed.
- Dry the filament and record how. Leave the bars at room conditions for at least 40 hours before testing, and record the temperature and humidity.

## The rack

1. Clamp the last 40 mm of the bar between two flat plates. Round the plate edge where the bar leaves it to about 2 mm, so it does not cut into the bar.
2. Hang the weight 80 mm from the clamp edge, from a loop that sits in a shallow saddle on the bar. Do not drill the bar.
3. Fix a scale or dial gauge at the loop.
4. Keep the rack away from sun, heaters and vibration. Hold the room at 23 C, within 2 C, and log it. PLA creeps faster as it warms.

**Safety.** Bars can break without warning. Keep each weight less than 50 mm above a padded tray, keep hands and feet out from under it, and wear eye protection.

## Run it

1. **Find the breaking weight.** Clamp a short-term bar and add water or sand to a hanging bucket at a steady rate, so that it breaks in 1 to 3 minutes. Weigh the bucket and hook. Do this for 5 bars in each direction and take the mean for each direction. For PLA, expect about 5 to 9 kg flat. Upright is likely to be lower.
2. **Set the weights.** Multiply each mean by 20, 40 and 60%. Include the hook and loop in the hung mass.
3. **Load gently**, without a drop, and start the clock.
4. **Read the sag** at 1 minute, 10 minutes, 1, 5, 24, 48 and 96 hours, then every week to 1008 hours (six weeks). Record the real time of each reading.
5. **If a bar breaks**, record the hours and where it broke. A camera taking one photo every few minutes will catch it.
6. **At six weeks**, leave the surviving bars loaded if you can and keep reading once a month.

Measure width, thickness and free length for every bar. Allowed `fate` values: `issued`, `print_failed`, `rejected_before_test`, `broke`, `did_not_break`, `slipped`. Allowed `break_location` values: `at_clamp`, `in_span`, `at_loop`, `not_broken`. Keep every row.

## Report

- **Sag ratio** = sag at each time divided by sag at 1 minute. Subtract the drift of the unloaded bar in the same direction first.
- **Surface stress in MPa** = 6 x F x L / (b x h x h). F is the weight in newtons (kg x 9.81), L the free length, b the width and h the thickness, in mm. This is the calculated stress at loading, at the clamp edge. It ignores large sag and any gaps in the print.
- Give every single bar, not only means. Write bars that survive as "did not break by X hours". Never leave them out of a mean time to break.
- Many bars are likely to break at the clamp, because the stress is highest there. Report where they broke.
- **Do not extend the curve past the last reading.** Six weeks of data does not show what happens in a year.

Bending is not the same as straight pulling. Compare these results with other bending tests, not with the tensile values in the strength set. One filament on one printer describes that filament and that printer.

**What 5 repeats can show.** This is a first look. It can show large differences between loads or directions. It is too small to set a safe long-term load.

## Share the results

Follow "Share the results" in the [main protocol](../README.md), and include `bars.csv`, `readings.csv`, the room log and photos of the rack.

License: protocol and data CC BY 4.0, code MIT.
