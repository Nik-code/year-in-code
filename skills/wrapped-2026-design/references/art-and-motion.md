# Art styles and motion

> Part of an unofficial study of the Spotify Wrapped 2026 design language. Not affiliated with or
> endorsed by Spotify. Use the language; do not ship their logo, the Wrapped name, the Spotify Mix
> typefaces, their illustrations or their photography.

Tags: **[M]** measured from native frames or the live page, **[E]** estimated by eye, **[I]** an inferred
recipe that matches the look, **[B]** built and verified in a browser, **[S]** a stand-in for an asset
the original has and this study does not. Sizes are in pt on a 440 x 956 canvas.

## Contents

- 7. Art styles
- 7.1 Contour bands (the system)
- 7.2 Iridescent 3D objects
- 7.3 Printed objects
- 7.4 Media
- 8. Motion
- 8.1 Tokens
- 8.2 Rules
- 8.3 Number behaviours [M]
- 8.4 Object choreography [M]
- 8.5 Ambient loops [M unless tagged]

## 7. Art styles

### 7.1 Contour bands (the system)

What they are [M]: a smooth field (like a height map) coloured by a fixed palette, so equal values
share a colour and the picture reads as nested contours. Bands are 20 to 60 pt wide, edges blur
over 10 to 40 pt, and nothing has a hard edge. Grain on top.

How to make them [I]: draw a soft greyscale field (blurred blobs, a distance function, or noise),
then map luminance through the palette. In WebGL that is a 1D palette texture lookup. In SVG or
CSS it is `feComponentTransfer` with table values, for example CW1:

```html
<filter id="cw1" color-interpolation-filters="sRGB">
  <feComponentTransfer>
    <feFuncR type="table" tableValues=".11 .20 .30 .44 .38 .32 .73 .92"/>
    <feFuncG type="table" tableValues=".11 .16 .23 .59 .58 .52 .91 .78"/>
    <feFuncB type="table" tableValues=".11 .42 .80 .79 .38 .16 .88 .46"/>
  </feComponentTransfer>
  <feGaussianBlur stdDeviation="3"/>
</filter>
```

Feed it a black-to-white picture of blurred shapes (`filter: url(#cw1) blur(5px)` on the element).
`type="table"` interpolates linearly between stops, so this bands only when the field is steep;
for reliable bands use a lookup with plateaus (16.1).
Animate the grey shapes, not the colours, and the bands flow. `demo/statement.html` does exactly
this with a small canvas and was checked in a browser: the filter, the grain and all three
colourways render as described.

The same field appears in seven forms:

| Form | Geometry [M] | Motion [M] | Stories |
|---|---|---|---|
| **Arc stacks** | Flattened concentric rings centred on the screen centre, visible only as mirrored crescents at the top and bottom. Ring centres at about 235, 302, 361, 417, 470 from centre; spacing tightens outward. | Rings emerge outward one by one, 100 to 200 ms apart, then drift outward at 15 to 20 pt/s for as long as the page rests | Opening, age, outro, party prompt |
| **Diagonal flow** | Bands stretched along a 20 to 30 degree diagonal into fingers and loops, one cluster top-left, one bottom, cropped by the edges | Grow in from the corners over about 1.1 s, colours resolving from outside inward; then a slow breathing morph over several seconds | Minutes, songs statement, banners |
| **Iso-glows** | Free ellipses 150 to 200 wide, each a full band stack, tilted about 15 degrees | Drift about 35 pt up and down on a 3 to 4 s cycle, growing about 20 % at the top | First song |
| **Rings and spiral** | Thin concentric rings seen at a steep tilt, with red, green and blue fringes like chromatic aberration; a vortex with a neon green eye | Sweep in over about 1 s, then drift | Genres, playlists |
| **Portal** | A stadium (pill) 337 x 652 with a crisp inner edge and bands radiating from its rim | A swell starts at the top cap and a crest runs down both sides at about 280 pt/s | Listening place |
| **Starburst** | Tapered streaks from a vanishing point: thick rounded head outside, needle tail inward, each a band stack with an amber core | A particle loop that accelerates from a 0.6 s cycle to 0.2 s, heads heating from green to amber, then decelerates | Time machine |
| **Globe** | An orthographic sphere, lit flat. Land is a crisp silhouette filled with the cycling band field; sea is the ground. A blurred green ring `#345423` surrounds it | Spins about once per second, then zooms 1.7x and decelerates for about 1.1 s onto a location | Opening, audio twin |

The globe and the arcs are the "globe and topographic map" idea stated outright; everything else is
the same language abstracted.

**Audio**: band brightness follows the loudness of the playing track with no lag (correlation about
0.5 in four stories, none with beat onsets) [M]. So the art swells with volume. It does not pulse
on beats.

### 7.2 Iridescent 3D objects

Used only for Sound Status (illustrations by Karan Singh). Photoreal-stylised renders [M]:

- No outlines and no cel shading. Form comes from lighting alone; edges are crisp.
- Material is holographic chrome-plastic. Reflections break into rainbow bands that wrap along the
  form, echoing the contour bands.
- Hot pink-red base hue, deep black cavities, a thin bright pink rim light on every edge.
- Objects float with no ground shadow. A violet floor haze `#4633AE` is the only set.
- Subjects are love tokens with heart cut-outs: a rounded cube, a heart padlock, binoculars, a
  clover, cherries, a potion bottle, a heart-shaped tin.
- The same grain covers the renders.

### 7.3 Printed objects

Things that look manufactured, and the only place the Poster Condensed face appears.

- **Foil pack**: 386 x 571, square corners, 35 pt crimped seal bands, pearl-aqua-magenta
  holographic foil, black print.
- **Artist card**: 349 x 489, black body, one huge 120 pt radius on the top-left corner, a
  coloured gradient tab down the right edge (64 wide, stepping in to 43; paths and layers in
  16.8) with a vertical wordmark, a 240 pt circular photo with
  a thin silver bezel, name in 66 pt condensed, a hairline rule, a two-column stat grid, tiny plus
  shaped sparkles scattered over the body.
- **Sleeves**: 281 pt square covers stacked with 4 to 12 pt offsets and about 1 degree of random
  rotation. No border, no shadow.
- **Share poster**: 9:16, charcoal body, band-art header with a square photo, coral text.
- **Chrome stars**: four-point stars with concave sides, taller than wide (57 x 95 at the largest),
  polished blue `#1E6FE0` with copper `#E8803A` highlights. Never rotated.

### 7.4 Media

- Covers and photos are always sharp-cornered squares, or circles for people. No radius, no
  shadow, no border. The one exception is the video tile (radius about 10).
- Full-bleed video gets a scrim, never a flat overlay: a bottom ramp from clear at y 650 to about
  88 % ground colour at y 720, or top and bottom black ramps of 35 to 50 % over a filmed scene, or
  a warm maroon gradient over music video.
- Collages overlap deliberately and lean off-centre.

## 8. Motion

### 8.1 Tokens

| Token | Value [M] | Use |
|---|---|---|
| `page-push` | 200 to 280 ms, finger-driven, hard seam, no fade, chrome fixed | Every story change |
| `rise-in` | translateY +30 to +80 to 0 with opacity 0 to 1, 500 to 700 ms | Headlines, titles, list rows |
| `ease-out` | Remaining distance halves about every 120 ms. `cubic-bezier(0.16, 1, 0.3, 1)` [I] | All UI entrances |
| `fade-only` | Opacity 0 to 1, 300 to 700 ms, 0 to 6 pt of rise | Sub-lines, paragraphs, hints |
| `aside-delay` | 0.8 to 0.9 s after the headline starts | The sub-line |
| `stagger-row` | 100 ms | List rows, text stacks |
| `stagger-tile` | 70 to 100 ms, each 130 to 200 ms, scale 0.9 to 1 | Collage covers |
| `controls-in` | 100 to 300 ms after the bar completes, fade 300 to 500 ms, 4 to 8 pt rise | Next, share, badge |
| `blur-resolve` | Blur 10 pt to 0 with opacity, 600 to 700 ms | Lockup, wordmark, loader exit (reversed) |
| `morph` | 200 to 300 ms | Logo to now-playing pill and back |
| `flip` | 250 ms about the vertical axis | Card |
| `fling` | 200 ms accelerating, up to 10 degrees of rotation, fade over the last 80 ms | Swiped card or sleeve |

### 8.2 Rules

1. **Text never overshoots.** Rise, fade, settle. No scale, no bounce, no blur on body text.
2. **Blocks move as blocks.** A multi-line headline is one unit. No per-line or per-letter
   animation, except the odometer.
3. **Headline first, art second, aside last.** Typical statement: headline at +0.1 s, art growing
   from +0.1 to +1.2 s, aside at +0.9 s, controls after the bar.
4. **The bar is the choreography clock.** A 392 x 4 white bar fills linearly for exactly as long as
   the entrance runs: 1.3 s (a list), 1.8 s (a statement), 3.0 s, 4.1 s (a countdown reveal), up to
   7.5 s (the minutes count). Then it disappears and the controls take its place. Most stories then
   wait for a swipe; a few auto-advance into their own next beat (the tin opening, the pack launch).
5. **Numbers have their own behaviours** (8.3).
6. **Objects obey physics.** Overshoot, springs, gravity, rotation that follows drag direction.
7. **The world keeps moving.** Bands drift, glows breathe, objects float, the grain steps, even
   when nothing else does.
8. **Reduced motion exists.** The Party settings sheet has a "Limited Motion" toggle, and the web
   page honours `prefers-reduced-motion`.

### 8.3 Number behaviours [M]

| Behaviour | Spec | Where |
|---|---|---|
| **Tiered count-up** | The value is rewritten every frame; no digit animation, no scale. A chain of ease-out tweens that each land on a round milestone (500, 2,000, 10,000) and hold 0.2 to 0.3 s, getting faster each tier (peaks of 800, 5,000 and 27,000 per second). On a 1.0 s metronome the praise word cross-fades and the ink lerps. | Minutes |
| **Single count-up** | 0 to target in 1.73 s, ease-in-out with a long tail, roughly `cubic-bezier(0.45, 0, 0.2, 1)`. Holds at the end with no snap. | Listening age |
| **Odometer roll** | Old characters move up and out, new ones come from below inside a one-line clip window. Left to right, 25 to 40 ms per character, 130 to 160 ms travel each, 330 ms in all. One step, no intermediate values. | The clock time |
| **Hard swap** | The value changes in one frame, on irregular intervals driven by real data. Tabular figures so nothing shifts. | Loader percent, live counter (every 0.7 s) |

### 8.4 Object choreography [M]

| Object | Motion |
|---|---|
| Pack launch | Rises 370 pt in 0.23 s, overshoots its rest position by 232 pt, falls back over 0.85 s. One big overshoot, no second bounce |
| Pack tear | The top strip separates on a hard cut, lifts 83 pt over 0.45 s at 5.5 degrees; the body scales to 0.9 and tilts back; a lavender glow `#7473BA` blooms from the opening |
| Card stack | Cards sit at +9.5, +10 offsets. Drag follows the finger, release flings it off in 0.2 s with counter-clockwise rotation; the next card is already underneath |
| Card flip | 250 ms about the vertical axis, edge-on in the middle |
| Number-one reveal | A full spin in 0.5 s, growth to 1.2x with an 8 degree wobble while a violet glow builds, a second spin with a lavender flash at edge-on, then an 0.8 s cross-fade from black to holographic; stars pop with a quick overshoot |
| Crate | Four sleeves fly up from below as a fan and tighten into a pile: 700 ms spring, 6 pt overshoot. Drag rotates the front sleeve about 1 degree per 20 pt, up to 10 degrees, clockwise when dragged right |
| Cover cloud | A 5-column grid at 90 pt pitch of dim 27 pt covers (opacity 0.3). A moving lens enlarges covers to 92 pt at full opacity with a 1.5 cell falloff, wanders for about 1 s, then the grid pans so the winner lands centred at 214 pt |
| Zoom-through | The chosen cover scales 214 to 430 pt in 250 to 330 ms, accelerating, while fading out; the background (bands or video) fades in under it |
| Video to tile | The full-screen video's clip rectangle shrinks to a 183 x 325 tile in 0.45 s; right and bottom edges lead, left and top follow 0.2 s later |
| Hero pop | A 3D object scales 0 to 1 from the centre in 1.0 s, 75 % of it in the first 0.35 s, no overshoot |
| Lid snap | The tin's lid flips 110 degrees in 0.23 s, accelerating |
| Chain unzip | Two avatars slide apart 30 pt over 1.3 s while two covers grow from specks to 86 pt between them |

### 8.5 Ambient loops [M unless tagged]

| Element | Loop |
|---|---|
| Grain | 12 steps per second, 1 s loop |
| Arc rings | Constant outward drift, 15 to 20 pt/s, no pulse |
| Iso-glows | About 35 pt vertical swing, 3 to 4 s period [E] |
| 3D object clusters | Float 10 to 12 pt, upper and lower groups in anti-phase, about 7 s period [E] |
| CTA button gradient | Ends swap every 4.2 s, with a 1 to 3 pt organic wobble of the pill outline |
| Equaliser glyph | Three bars, continuous |
| Next arrow | After about 3.4 s of stillness, bobs 2 pt up and down on a 1.5 s cycle |
| Card stars | Large ones static; small pale ones twinkle with a 0.5 to 1 s life |
