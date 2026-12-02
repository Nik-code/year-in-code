# Build notes: what a full build taught

> Part of an unofficial study of the Spotify Wrapped 2026 design language. Not affiliated with or
> endorsed by Spotify. Use the language; do not ship their logo, the Wrapped name, the Spotify Mix
> typefaces, their illustrations or their photography.

Tags: **[M]** measured from native frames or the live page, **[E]** estimated by eye, **[I]** an inferred
recipe that matches the look, **[B]** built and verified in a browser, **[S]** a stand-in for an asset
the original has and this study does not. Sizes are in pt on a 440 x 956 canvas.

## Contents

- 16. Build notes: what the first full build taught
- 16.1 Bands need plateaus [B]
- 16.2 Field recipes [B]
- 16.3 Cost [B]
- 16.4 Type [B]
- 16.5 Shell [B]
- 16.6 Covers without media [B][S]
- 16.7 The pack [B]
- 16.8 The cards [B]
- 16.9 An iridescent object without a 3D render [S]
- 16.10 Using the language for other data [B]
- 16.11 Not yet reproduced

## 16. Build notes: what the first full build taught

The year-in-code app in this repository (`skills/year-in-code/template`) is a recap built from this document alone
(React, plain CSS, one canvas component). Everything below was found by building it and checking
it in a browser. Tags: [B] built and verified, [S] a stand-in for something the original does with
assets we do not have.

### 16.1 Bands need plateaus [B]

A palette lookup that interpolates linearly between stops gives a gradient, not bands, and section
14 already lists that as a mistake. `feFuncX type="table"` interpolates linearly, so the filter in
7.1 only bands when the grey field is steep. Two fixes, both verified:

- Build a 256-entry lookup where each stop **holds** and blends into the next only across the
  middle of its segment, then blur the result 4 to 6 pt:

```js
const p = (i / 255) * (stops.length - 1), k = Math.min(stops.length - 2, Math.floor(p));
const f = smoothstep(0.3, 0.7, p - k);          // plateau, blend, plateau
rgb[i] = mix(stops[k], stops[k + 1], f);
```

- Or keep the SVG filter and switch to `type="discrete"` followed by `feGaussianBlur`.

Do the lookup in the pixel loop (or a shader), not in a CSS filter over a large element: it is
cheaper and the plateau width is under your control.

### 16.2 Field recipes [B]

Every art form is one function `v = f(dx, dy, t)` in points from the canvas centre, 0 to 1, fed to
the lookup. The ones that worked:

| Form | Field |
|---|---|
| Arc stacks | `ring = 0.5 - 0.5 cos(2π (r - 17t) / 66)` with `r = hypot(1.25 dx, dy)`, times a horizontal lens `exp(-(dx / w(r))²)` that widens outward, times a mask that keeps `abs(dy) < 190` empty |
| Diagonal flow | Six elongated Gaussians rotated 25 degrees, each with its cross axis warped by `26 sin(u / 95 + phase + 0.35t)`; length grows over 1.1 s |
| Iso-glows | Sum of tilted elliptical Gaussians, each bobbing 35 pt on a 3.5 s sine and swelling 10 % |
| Rings | `(0.5 + 0.5 cos(r / 15 - 1.4t))³` with `r = hypot(dx, 3.1 dy)`, on a faint floor so the disc reads between lines |
| Portal | Distance to a stadium, `exp(-d / (70 + 60 crest))`, zero inside; `crest` is a Gaussian in `dy` running down at 280 pt/s |
| Starburst | 34 angular slots; each has a head radius that loops outward, a Gaussian across the slot and an exponential tail toward the centre |
| Corner glows | Two `exp(-dist / 200)` lobes minus a floor of 0.13, capped at 0.27, so only the lowest two bands appear and the middle of the page stays ground |
| Spot (behind a cover) | `exp(-(r / R)⁴)`: the fourth power gives a steep edge, so text 30 pt outside the cover sits on ground |
| Data map | Any series becomes a field: a year of weekly totals as `h(x)^0.8 · exp(-(dy / (16 + 92 h))²)` reads as a thermal strip |

Rules that came out of this:

- **Mask the text zone in the field**, not with an overlay. Multiply by `smoothstep(150, 250, abs(dy))`.
- **A soft Gaussian is too wide to sit behind text.** Use the fourth-power falloff or a floor.
- **Square-root the data** before mapping it to height, or one outlier week owns the palette.
- Stand-in for loudness when there is no audio: multiply the field by `1 + 0.04 sin(1.9t)` [S].

### 16.3 Cost [B]

A 176 x 382 canvas (0.4 scale) repainted about 24 times a second, upscaled and blurred 5 pt, is
indistinguishable from full resolution and costs about 10 ms a frame for the heaviest field on a
laptop. Half scale at 30 frames a second cost twice that. Only the visible story runs its loop.
Freeze a field (the time machine) by stopping the clock, not by swapping in a still.

### 16.4 Type [B]

- **Numerals overflow before you expect.** In Display Wide black a digit is about 1.05 em and
  punctuation about 0.42 em. Size a numeral as `min(104, 380 / units)` for the 392 pt column:
  "6,912" lands at 80 pt, "214" at 104. A six-digit live count fits at 56.
- **Poster Condensed stand-in**: Anybody at `wdth 50, wght 780` is closer than Anton and comes
  from the same file as the wide stand-in. Pack title 134/122, card name 70, card value 34.
- **Stat labels on cards** are the wide face in caps at about 8.6 pt, weight 800.
- Use tabular figures on every counting number, and one number format (grouping style, K/M/B
  suffixes) across the whole piece.

### 16.5 Shell [B]

- Two stacked pages and a 250 ms translate, no fade. Give each page a key so it remounts on entry:
  every timeline is then plain CSS delays and a replay is a remount.
- One CSS variable carries the choreography clock: `--bar: 1.8s` drives the bar fill, the bar's
  disappearance, and the delays of Next (+200 ms), share pill and badge (+300 ms).
- **One story per scroll gesture.** A trackpad keeps emitting wheel events while it coasts; count a
  new gesture only after 180 ms of silence or two or three stories fly past.
- Put the story id in the URL hash. It makes review, screenshots and sharing a single story easy.
- Objects that take a drag (card, sleeve, share rail) stop pointer events from reaching the pager.

### 16.6 Covers without media [B][S]

When the subject has no artwork (a repo, a model, a product), generate a square of band art from a
seeded field, print a label in Display Wide caps at the bottom left and a small kicker at the top
left. Size the label from its longest word so it never breaks mid-word. Draw at 300 px or the
enlarged cover in a countdown looks pixelated.

### 16.7 The pack [B]

- Foil is stacked gradients on a pearl base `#E5E5E5`: a mint pool bottom-left `#6DE0DD`, a
  magenta plume upper right `#C174C7`, lilac lower centre, sky blue at the top right `#65BCE8`, a
  hard white streak at about 30 % across, then a `soft-light` layer of repeating 95 degree streaks.
- Crimps are a 35 pt band of 2 pt vertical ribs in `overlay`.
- The top strip is a separate element sharing the same background (same size, offset position), so
  the tear is a transform, not a redraw.
- Launch: `translateY(760) → (-232)` in 21 % of 1.08 s, then ease out to rest. Tear: strip
  `translateY(-83) rotate(-5.5deg)` in 450 ms, body `scale(.9) rotateX(24deg) rotateZ(2deg)`, a
  blurred `#7473BA` ellipse fades in between them. About 1.1 s later the strip leaves upward and the
  body falls in 230 ms while the stack rises 70 pt into place.

### 16.8 The cards [B]

Silhouette at 349 x 489, as two clip paths (plate, then tab on top):

```
plate  M120 0H335A14 14 0 0 1 349 14V472A17 17 0 0 1 332 489H25A25 25 0 0 1 0 464V120A120 120 0 0 1 120 0Z
tab    M285 0H335A14 14 0 0 1 349 14V472A17 17 0 0 1 332 489H306V219C306 205 285 206 285 192Z
```

- The tab is 64 wide for its top 192 pt, then steps in to 43 through an S curve. It carries, rotated
  clockwise: a 26 pt black disc, the wordmark in condensed type (41 pt), the rank line in tiny wide
  caps, a hairline level with the stat rule, and a score.
- Front: 240 pt photo circle at (23, 24) with a 3 pt conic silver bezel, name at left 17, a 1.5 pt
  rule at y 399 with a 50 pt white glint, two stats (label over value) and a tiny pill.
- Back: the plate mirrored (`scaleX(-1)` on the shapes only, never the text), name at the top, a
  2 x 2 grid, a 59 pt square with a label and title.
- **Cards still to come are slabs of their tab gradient**, offset (+9.5, +10). You only see a right
  edge and a bottom lip; the last one is dark grey `#363636`. The plate turns black when a card
  reaches the front.
- Three nested elements keep the transforms apart: position and fling, flip, tilt.
- Dust: 25 to 90 plus signs of 2 to 7 pt, placed along a diagonal band through the lower half,
  about half of them twinkling on a 2.6 s cycle.

Holographic plate for number one, back to front:

1. The measured gradient: gold top-left, pale aqua top-right, blue down the left, indigo through
   the lower body, sage at the bottom-right corner.
2. A repeating rainbow at 118 degrees in `color-dodge`, 300 % size, its position **and a radial
   mask** both tied to the light position, at 34 %.
3. Two crossed hairline patterns in `overlay` (the diffraction texture).
4. Glitter: thresholded fractal noise (`feTurbulence` then an alpha `feColorMatrix`) in
   `color-dodge`, masked to the light and sliding against it.
5. A radial white glare at the light position in `soft-light`.
6. The tab is the same plate under a white veil of 8 to 20 %.

The light follows the pointer, and drifts on a slow Lissajous when idle; the card tilts up to
8 and 6 degrees with it. A flat animated gradient reads as cheap; the mask and the tilt are what
make it read as foil.

Reveal as built: sealed black card, one turn in 0.5 s, growth to 1.2 with an 8 degree wobble while
a lavender glow builds, a second turn back to 1.0 with the glow peaking, plate cross-fades to
holographic over 0.8 s, then photo, name (+0.3 s) and stats (+1.0 s), title rising 38 pt, caption,
and twelve chrome stars popping with overshoot (large ones last).

### 16.9 An iridescent object without a 3D render [S]

The Sound Status objects are 3D renders. A convincing stand-in in pure SVG: draw the form twice, a
dark radial body and a rainbow-filled copy, and put the copy through

```
feGaussianBlur(SourceAlpha) → feSpecularLighting(fePointLight) → feComposite(SourceGraphic in spec)
```

so the rainbow shows only where light catches the bevel and the face. Animate the light's x and y
over 7 to 9 s and rotate the gradient slowly. Add a second dimmer light from the opposite side, a
thin pink rim stroke, lettering on a circular path, and a two-tone blurred halo (teal core, violet
edge) behind. Pop in over 1 s with no overshoot, then float.

### 16.10 Using the language for other data [B]

| Wrapped story | What it needs | Coding-year example |
|---|---|---|
| Live count (T3) | One large running total | Tool calls run by agents |
| First song (T7, T8) | A dated first event and a named item | First commit: date, time, subject |
| Minutes (T2 tiered) | The headline volume number | Prompts sent |
| Listening age (T2) | One surprising single number | Peak coding hour |
| Genres (T4 rows) | Five categories with sizes | Languages by lines; opening words |
| Sound Status (T9) | A one-line persona from a ratio | "Midnight Shipper" from night share |
| Top songs (T6, T4) | A ranked set with a clear winner | Repos by commits |
| Albums crate (T12) | Five to six items with a story each | Products shipped, one dated fact each |
| Top artists (T11) | Five entities with two stats and a back | Models by output |
| Listening place (portal) | One standout moment | Biggest day |
| Audio twin (T13) | A map and a fact grid | The year as a heat strip with four facts |
| Time machine | An origin year | Account creation and yearly totals |
| Summary (T14) | Two lists and two stats per card | Three cards: code, agents, company |

Things that held up when the data changed: one statement before every payoff, an aside that
undercuts the number, exact unrounded figures, and a rank order that ends on the winner.

### 16.11 Not yet reproduced

Audio and the now-playing morph with real tracks, video stories (T7 video, T10), the globe, the
cover-cloud pan (the build settles the lens on the centre cell instead), and true 3D renders.
