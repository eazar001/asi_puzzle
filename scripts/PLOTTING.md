# Plotting and coordinate transforms

How the scripts in this folder turn `a201a6`'s position reports into the letter images
(`analysis/a201a6_letters_deskew.png`), and the maths behind each step. The answer `GNRVJ` was read from
those images.

| Script | Output | Coordinates |
|---|---|---|
| `plot_track.py` | `analysis/a201a6_track.{svg,png}`: overview, 7700 zoom, altitude vs time | lat/lon degrees, aspect corrected |
| `plot_strokes.py` | `analysis/a201a6_strokes.{svg,png}`: one panel per stroke | lat/lon degrees, aspect corrected |
| `plot_letters.py` | `analysis/a201a6_letters_deskew.png`: the letters, north-up / sheared / rotated | **local nm grid** (below) |
| `drawio_track.py`, `drawio_7700.py` | `analysis/*.drawio` exploration maps | equirectangular, scaled to pixels |

## 1. From reports to strokes (`plot_strokes.strokes`)

1. **Input:** `data/traffic.norm.json` (ts in seconds, time-sorted), filtered to one `hex`.
2. **Drop off-track reports:** a report more than `OUTLIER_NM` = 5 nm from *both* neighbours is a
   single-point jump, not flight. 5 reports are dropped for `a201a6`.
3. **Split into strokes:** a new stroke starts wherever altitude changes by more than `ALT_JUMP_FT` =
   500 ft between consecutive reports. Normal flight never does that between reports ~9 s apart.
   `a201a6` gives 12 strokes: 0 is the squawk-4436 approach, and 1–11 are the 7700 phase.

### Pen-down vs pen-up

The two states differ **only in altitude**: a step of about 1,200 ft between consecutive reports.
Ground speed (193 kt) and vertical rate (−64 fpm) are the same in both.

| Transition | Steps (ft) | Mean |
|---|---|---|
| pen lift (down → up) | +1,200, +1,175, +1,225, +1,200, +1,175 | +1,195 |
| pen drop (up → down) | −1,275, −1,250, −1,200, −1,200, −1,200 | −1,225 |

The whole pattern sinks about 7,000 ft over 101 min, so "up" is **relative** to the previous stroke, never
an absolute altitude. That is why the split uses the jump between reports, not an altitude threshold.
Odd strokes (low) are pen-down. Even strokes (high) are pen-up, and most of them fly a hold, which marks
the gap between letters. Stroke 6 is pen-up with **no** hold, a pen lift inside the R.

| Stroke | Pen | Letter | Minutes after 7700 switch |
|---|---|---|---|
| 1 | down | G | 0.0 – 10.1 |
| 2 | up + hold | | 10.4 – 24.8 |
| 3 | down | N | 25.0 – 36.1 |
| 4 | up + hold | | 36.3 – 49.9 |
| 5 | down | R (upright + loop) | 50.0 – 59.1 |
| 6 | up, no hold | R (pen lift) | 59.3 – 60.2 |
| 7 | down | R (diagonal leg) | 60.4 – 62.3 |
| 8 | up + hold | | 62.5 – 76.5 |
| 9 | down | V | 76.6 – 83.8 |
| 10 | up + hold | | 84.0 – 94.9 |
| 11 | down | J | 95.1 – 100.8 |

## 2. Degrees to a local nautical-mile grid (`plot_letters.to_nm`)

Plotting raw lat/lon would stretch every shape east–west. At 27.9°N a degree of longitude is only
0.88 of a degree of latitude. That would distort the letters and the leg angles, and the rotation
in step 3 is found from those angles. So each report is first mapped to a flat grid in nautical miles:

```
x = (lon − LON0) · 60 · cos(LAT0)      # nm east of the origin
y = (lat − LAT0) · 60                  # nm north of the origin
```

In matrix form, with p = (lon, lat) and p₀ = (LON0, LAT0):

```
[x]   [60·cos(LAT0)   0 ] [lon − LON0]
[y] = [     0        60 ] [lat − LAT0]       i.e.  q = S·(p − p₀)
```

- **60:** a nautical mile is one arcminute of latitude, so 1° of latitude = 60 nm everywhere.
  Meridians converge, so 1° of longitude = 60·cos(lat) nm, about 53 nm here. (The SI nautical mile is
  1,852 m exactly; the ×60 rule is within 1% at this latitude.)
- **LAT0 = 27.9, LON0 = −99.1:** the centre of the 7700 box, rounded to 0.1°. Median 7700 position
  27.865, −99.094; extent about 27.75–28.02°N, 98.90–99.27°W, just NE of Laredo.
  - The **origin** (p₀) only shifts the picture. Shapes do not depend on it. Centring it keeps the
    axis numbers small.
  - The **reference latitude** fixes the cos factor, so it must lie inside the plotted area. Across
    this box cos(lat) varies by about 0.15%, invisible on letters a few nm tall.
- This is the **equirectangular projection** with cos(lat) held constant. On a sphere the map is
  non-linear, because the longitude scale depends on latitude. Freezing it at LAT0 makes it **affine**
  (a translation plus a linear scaling), and over a ~25 nm box the error is negligible.

The draw.io scripts use the same projection (`Proj.xy`, `kx = cos(mean_lat)`), then scale to pixels
and flip y so north is up. `plot_track.py` and `plot_strokes.py` stay in degrees but set the axis
aspect to `1/cos(mean_lat)`, which gives the same picture.

## 3. Standing the letters upright: a −34° rotation (`plot_letters.frames`)

Every straight leg's heading falls on 45° steps offset by about 33° (33/78/123/168/213/258/303/348).
So the letters were drawn on a grid tilted about 34° clockwise. Rotating the nm coordinates by
`SLANT_DEG` = 34° about the origin undoes the tilt:

```
[x']   [cos34°  −sin34°] [x]
[y'] = [sin34°   cos34°] [y]        i.e.  q' = R·q
```

- R is **linear and orthogonal**. It preserves lengths and angles, so the letters change orientation
  but not shape. After it the holds become level racetracks and the uprights vertical, which confirms
  the angle.
- The middle row of the image tries a **shear** instead, `x' = x − y·tan34°, y' = y`. It is also
  linear, but it skews angles and lengths. It is kept only for comparison. The rotated row is the reading.

**Whole pipeline:** `q' = R·S·(p − p₀)`, one affine map from (lon, lat) to upright letter coordinates.

## 4. Joining the points

Within a stroke, consecutive reports are joined by **straight segments in time order**, with no
smoothing, interpolation or curve fitting. Reports arrive about every 9 s; at 193 kt that is about
0.5 nm apart, against letters a few nm tall, so the polyline follows the flown path closely. Affine
maps send straight lines to straight lines, so joining before or after transforming gives the same
picture. Panels use `set_aspect("equal")` so 1 nm is the same length on both axes.

Markers: a green dot marks a stroke's first report and a black square its last. In the 5+6+7 panel the
pen-up hop (stroke 6) is grey and dashed.

## Reproduce

```sh
python -I scripts/plot_strokes.py data/traffic.norm.json a201a6 analysis/a201a6_strokes
python -I scripts/plot_letters.py data/traffic.norm.json a201a6 analysis/a201a6_letters_deskew.png
```
