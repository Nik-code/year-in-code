# Foundations: idea, principles, canvas, colour, type, grain

> Part of an unofficial study of the Spotify Wrapped 2026 design language. Not affiliated with or
> endorsed by Spotify. Use the language; do not ship their logo, the Wrapped name, the Spotify Mix
> typefaces, their illustrations or their photography.

Tags: **[M]** measured from native frames or the live page, **[E]** estimated by eye, **[I]** an inferred
recipe that matches the look, **[B]** built and verified in a browser, **[S]** a stand-in for an asset
the original has and this study does not. Sizes are in pt on a 440 x 956 canvas.

## Contents

- 0. Sources and how far to trust each number
- 1. The idea
- 2. Principles
- 3. Canvas, grid and chrome
- 4. Colour
- 4.1 Ground and neutrals [M]
- 4.2 Inks [M]
- 4.3 Band colourways [M]
- 4.4 Object colours [M]
- 5. Typography
- Type scale (pt at 440 wide; sizes [E] from measured cap heights)
- 6. Texture: grain

## 0. Sources and how far to trust each number

| Source | What it gave |
|---|---|
| A 206 s iPhone screen recording of the in-app stories (1320 x 2868 px at 60 fps, so a 440 x 956 pt canvas) | Everything about the in-app stories: layout, colour, art, motion, components |
| Spotify's public Wrapped 2026 web page (`spotify.com/wrapped`), read from the live DOM | Real font family names and settings, the exact grain filter, web type scale |
| Press coverage (Spotify Newsroom, Fast Company, Creative Review) | Intent: "the globe and the contours of topographic maps", visuals that respond to audio, illustrations by Karan Singh |

Every figure below carries one of three tags when it matters:

- **[M] measured**: sampled from native frames or the DOM. Colours are good to about 3 levels per
  channel, positions to about 1 pt, times to about 33 ms.
- **[E] estimated**: read by eye or derived (font sizes come from measured cap heights with an
  assumed 0.70 to 0.72 cap ratio; alpha values come from one or two backgrounds).
- **[I] inferred**: my recipe for reproducing an effect. It matches the look; it is not known to
  be how Spotify built it.

All sizes are in pt on a 440 x 956 canvas unless stated. Scale by `width / 440` for other sizes.

The recording and the stills taken from it are not part of this repository: they show one
person's listening data and Spotify's own screens. Section 12 lists every story that was studied.

## 1. The idea

A dark room, one coloured ink, and light that behaves like a map.

Every screen is a charcoal ground with a single ink colour for all of its text. All of the colour
comes from artwork made of soft, blurred contour bands: the same handful of hues stacked in a fixed
order like elevation lines on a topographic map or a thermal image, bent into arcs, rings, spirals,
portals, streaks and a globe. A fine animated film grain sits over everything and makes the neon
feel printed instead of digital. Type is set in a very wide, heavy grotesque, centred, small
relative to the canvas, sitting in the calm dark middle while the art lives at the edges.

On top of that system sit physical objects with real weight: a vinyl crate you flick through, a
foil trading-card pack you tear open, cards that flip, a heart-shaped tin that pops its lid. Text
never bounces. Objects do.

## 2. Principles

1. **One ground, one ink per story.** Charcoal everywhere. Each story picks one of three inks
   (lavender, lime, coral) and uses it for every word. No white body text, no secondary colour.
2. **Art carries the colour, type carries the meaning.** Bands are saturated and soft. Type is
   flat, crisp and small. They do not overlap: art hugs edges and corners, text holds the centre.
3. **Bands are ordered.** A band stack always runs through its hues in the same sequence from
   outside to inside, ending in a pale or warm core. Never a free two-colour gradient.
4. **Soft against sharp.** Bands blur over 10 to 40 pt. Covers, photos and cards have square
   corners, no border, no shadow. The contrast between the two is the look.
5. **Grain unifies.** The same monochrome grain covers art, ground and type.
6. **Width is the type contrast.** Very wide heavy display against normal-width text. A third,
   tall condensed face appears only on "printed objects" (the pack, the cards, the 2026 wordmark).
7. **Text rises and fades, objects have physics.** UI text eases out with no overshoot. Springs,
   overshoot, rotation and gravity are reserved for things you can hold.
8. **A story is a short timed intro, then it waits.** A progress bar times the entrance
   choreography. When it completes, the controls appear and the user drives.
9. **Data becomes an object.** A ranking is a countdown through a cloud of covers, a crate, or a
   deck of cards, not a table. The plain list comes last, as the receipt.
10. **Dry one-liners.** Every statement gets a small deadpan aside under it.

## 3. Canvas, grid and chrome

Canvas 440 x 956. The experience is a **vertical pager**: each story is a full-screen page and a
swipe up pushes the next page in from below [M]. A native scroll indicator flashes at the right
edge during the push.

| Zone | Geometry [M] | Notes |
|---|---|---|
| Status bar | y 0 to 62 | Art bleeds behind it |
| Top chrome row | centre y 88 | Fixed: does not move during page pushes |
| Content | y 120 to 860 | Centred on x 220 |
| Bottom row | centre y 908 | Progress bar first, then controls in the same place |
| Side margins | 24 | Bar and cards span x 24 to 416 (392 wide); list hairlines use 20 |

Text blocks are centred horizontally and sit at or a little above the vertical centre (statement
headline centre y about 450 to 475, block centre about 478). Art occupies the top 0 to 250 and the
bottom 640 to 956 and bleeds off every edge.

**Top chrome** (three items on y 88):

- Back: 40 pt circle at (32, 88), white chevron, 2 pt stroke.
- Sound: 40 pt circle at (408, 88), white outline speaker.
- Both circles are a translucent dark fill, about `rgba(0,0,0,0.4)` [E]. They vanish on plain
  charcoal and only read over bright art.
- Centre: white 33 pt Spotify disc at (220, 88) with the three arcs knocked out so the art shows
  through. It morphs into the now-playing pill (section 9.2).

**Bottom row**: section 9.3 to 9.5.

## 4. Colour

### 4.1 Ground and neutrals [M]

| Token | Hex | Use |
|---|---|---|
| `ground` | `#1C1C1C` | Every story. Web page uses `#1B1B1B`; same colour within grain |
| `ground-deep` | `#131313` | Card bodies, loading shell, status band of web views |
| `surface` | `#222222` to `#242424` | Hub cards, circular nav buttons outside the stories |
| `sheet` | `#171717` | Bottom sheet |
| `white` | `#FFFFFF` | Progress bar, share pill, hints, the active list row |
| `pill-label` | `#121212` | Text on white pills |
| `scrim` | `rgba(0,0,0,0.35 to 0.5)` [E] | Chips, buttons and gradients over video |

Stories sometimes tint the ground toward their art: `#1D221A` (green) on the playlists story,
violet corner glows `#382D7A` on the artists story, maroon edge haze `#372223` to `#4C292A` on the
songs stories.

### 4.2 Inks [M]

One ink per story, used for every text element in it.

| Token | Hex | Paired artwork | Stories |
|---|---|---|---|
| `ink-lavender` | `#9695F6` | Violet and green bands, violet glows | Opening, listening age, sound status, albums, listening place scene, artists, time machine |
| `ink-lime` | `#C7E867` | Bands with red and green in them | Loader, minutes statement, playlists, portal, audio twin, party prompt |
| `ink-coral` | `#F5877F` | Red, green, blue rainbow bands; video | Intro track, genres, top songs, summary share card |

Notes:

- The web page uses a lighter lavender, `#A1A2F7`, for all text. The app's lavender measured
  `#9695F6` in eight separate stories. Use the app value for story work.
- Small thin text looks dimmer than headlines only because of anti-aliasing. Treat sub-lines as
  the same ink at 85 to 100 % [E].
- The minutes count-up is the one place the ink changes on screen: mint `#A5F2F5`, teal `#45BCC4`,
  lavender `#9695F6`, lime `#C7E867`, each a 300 ms straight RGB lerp.
- White is used for hints ("Next", "Tap to flip"), the active row of a ranked list, and pills.

### 4.3 Band colourways [M]

Hexes are the band stops in order from the ground inward. Bands blend smoothly, so anything
between two stops is a mix.

**CW1 "Aurora"** (violet, green, mint, gold). The signature. Pairs with lavender ink.

```
#1C1C1C  ground
#34286A  deep violet halo
#4C3BCB  violet-blue
#7196CA  periwinkle / sky
#629461  sage
#528529  olive green   (the widest, most recognisable band)
#BBE7E1  pale mint core
#EAC775  warm gold     (only at the hottest cores; #FBB63F in the logo)
```

**CW2 "Thermal"** (green, red, violet, ice, teal). Pairs with lime ink.

```
#1C1C1C  ground
#2A411D  dark green
#4A802A  green
#D24643  red           (thin, hot; shifts to coral #F2675A on the globe)
#8476EF  periwinkle violet
#9CBDF7  ice blue
#BDF3FB  pale ice
#38C9C3  teal core
```

**CW3 "Prism"** (red, green, blue, cyan). Pairs with coral ink.

```
#1C1C1C  ground
#482122  red-brown halo
#A54939  red           (kept dark; #D0453F at its brightest)
#A26638  amber blend
#2FCA47  green         (thin and the most saturated; #20F94C at its peak)
#1DA993  teal
#4C9DF3  blue
#9FEDFC  pale cyan
#9AB6FB  lavender-white core
```

Variants built from the same stops:

- **Party cover**: olive `#413923`, coral `#E8594C`, pink `#D370B2`, lavender `#9A88E6`, cyan
  `#70CBE0`, ice `#E3FFFC`.
- **Portal rim**: periwinkle `#7870F1`, red `#D54F4C`, orange `#A86436`, olive `#69752E`, green
  `#3A6824` (CW2 run backwards from a violet edge).
- **Albums**: violet `#4032A2`, green `#6B9A2F`, mint `#9FDFD2`, yellow-orange `#F2B53C` (CW1 with
  the gold pushed forward).
- **Globe land**: teal `#3CBBC1`, mint ridge `#C2E9FD`, violet `#8D97F9`, coral `#F2675A`, olive
  `#516122`, cycling.
- **Logo and 2026 lockup gradient** (diagonal, hard-ish bands): amber `#FBB745`, olive `#4E6F05`,
  mint `#94C3B3`, periwinkle `#5C68D5`, violet `#4B3BDB`.

Rules of thumb [I]: keep red dark and thin, let green be the saturated band, end every stack in a
pale core, and leave real dark gaps between repeated rings (`#25233D` reads as a violet-tinted
ground).

### 4.4 Object colours [M]

| Object | Colours |
|---|---|
| Foil pack | Pearl `#E5E5E5`, aqua `#89D4D5`, magenta-lilac `#C174C7`, sky `#65BCE8`; print `#080808` |
| Artist cards | Body `#131313`; accent gold `#F7C673` (one warm card) or mint-white `#D6F5F4`; edge tab gradient gold `#F2B85A` to indigo `#6354D0` |
| Top-artist card | Holographic: gold `#EDC675` top-left, aqua `#CCE9ED`, blue `#4F8BC2`, indigo `#3B2E8E`, sage `#81A87E` bottom-right |
| 3D illustrations | Hot pink `#F65F7F` to `#FA4A46` base, iridescent accents olive `#7D8343`, green `#255421`, blue `#4485D4`, violet `#5057B9`; cavities `#000402` |
| CTA button gradient | Red-coral `#CD4648` to violet `#8478F8`, ends swapping every 4.2 s through magenta `#C15EA5` |
| Chip glow | Violet `#8F81F3` border, then pink `#D172A0`, coral `#D46D77`, orange `#A06B40`, olive `#616B29` falling below |

## 5. Typography

Three families by role. Names are confirmed on the web page [M]; the app is assumed to use the same
family [E].

| Role | Real face | What it looks like | Free stand-in [I] |
|---|---|---|---|
| **Display Wide** | Spotify Mix UI Title Variable, set wide. Web hero: weight 800, `font-stretch: 156.25%` | Very wide geometric grotesque, big round bowls, tight word spaces, letters nearly touching | Anybody (variable, wide end of its width axis) or Archivo Expanded, Black or ExtraBold |
| **Text** | Spotify Mix UI | Normal-width geometric humanist sans, double-storey a | Figtree, DM Sans |
| **Poster Condensed** | Unidentified | Tall, narrow, heavy grotesque with a huge x-height; an italic cut for the "2026" wordmark | Anton, Barlow Condensed ExtraBold; skew 10 to 15 degrees for the wordmark |

Display Wide is used at several weights, and the weight is part of the hierarchy:

- **Black**: big numerals, promo titles.
- **Heavy**: headlines, titles, list names.
- **Medium / semibold**: kickers and labels above a title ("Your sound status").
- The key number inside a headline is set one weight heavier than the words around it.

### Type scale (pt at 440 wide; sizes [E] from measured cap heights)

| Token | Size | Cap height [M] | Face / weight | Use |
|---|---|---|---|---|
| `numeral-giant` | 240 | 169 | Display Wide black | Listening age |
| `numeral-big` | 96 | 69 | Display Wide black | Minutes count |
| `numeral-load` | 70 | 52 | Display Wide black | Loader percent |
| `title-promo` | 45 | 32 | Display Wide black, tight | Playlist promo card |
| `title-hero` | 30 | 22 | Display Wide heavy | Reveal titles, the live counter |
| `headline` | 22 | 15.5 | Display Wide heavy, line pitch 26 to 28 | Every statement |
| `list-title-lg` | 25 to 30 | 18 to 21 | Display Wide black | Genre rows |
| `section-title` | 17 to 20 | 12 to 14 | Display Wide heavy | "Your top songs" |
| `list-title` | 14 to 16 | 10 to 11 | Display Wide heavy | Song and album rows |
| `kicker` | 13 to 17 | 9 to 12 | Display Wide medium | Label above a title, praise word |
| `caps-label` | 11 | 8 to 9 | Display Wide heavy, all caps | Card stat labels |
| `body` | 14 to 15 | 10 to 11 | Text regular, line pitch 19, bold on data words | Stat lines, paragraphs |
| `sub-line` | 11 to 14 | 8 to 10 | Text regular | The aside under a statement |
| `hint` | 10.5 to 12 | 7.5 | Text regular, white | "Next", gesture hints |
| `pill-label` | 14 to 16 | 10 to 11 | Text bold, near-black | Buttons |
| `card-name` | 66 | 48 | Poster Condensed heavy | Artist name on a card |
| `card-stat` | 33 | 24 | Poster Condensed heavy | Stat values on a card |
| `pack-title` | 145 | 106 | Poster Condensed heavy, pitch 122 | Pack front |

Web scale for comparison [M]: hero 96 / 150 % at stretch 156.25 %; H2 64 and 48, weight 700, line
height 100 %; H3 36; body 24 / 140 %; small 18. On mobile the hero drops to 48 / 130 %.

Setting rules:

- Sentence case everywhere. All caps only for the tiny `caps-label` and the wordmark.
- Centre aligned, except ranked lists and cards (left aligned).
- Tracking 0 to slightly tight on display. Never letter-space the wide face.
- Headlines are 1 to 4 short lines, wrapped by hand, never wider than about 345.
- Figures are tabular where a value changes in place (counter, clock).
- Data words inside body copy are bold; nothing else is.

## 6. Texture: grain

Measured from the recording [M]:

| Property | Value |
|---|---|
| Colour | Monochrome (identical on R, G and B) |
| Size | About 2 native px, so roughly 0.6 pt; autocorrelation is gone by 3 px |
| Strength | Luma sigma about 1.5 to 2 of 255 on the charcoal ground, 3.5 to 4.5 on mid-tone bands |
| Blend | Overlay-like: strongest in mid-tones, faint in near-black, present inside type |
| Animation | Steps to a new pattern every 5 frames at 60 fps (**12 per second**) |
| Loop | The same 12 patterns repeat every **1.0 s** |
| Scope | Everything in a story: art, ground, type, 3D renders. Photos and the foil are not visibly grained |

The entry pages outside the stories (the Party cover) use a static grain. The web page uses this
exact static layer [M]:

```css
.grain {
  position: fixed; inset: 0; z-index: 9999; pointer-events: none;
  opacity: 0.16; mix-blend-mode: overlay;
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='g' color-interpolation-filters='sRGB'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.8' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3CfeComponentTransfer%3E%3CfeFuncA type='linear' slope='0' intercept='1'/%3E%3C/feComponentTransfer%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23g)'/%3E%3C/svg%3E") repeat;
  background-size: 180px 180px;
}
```

To get the in-app animated grain from that layer [I], jump the tile 12 times a second on a 1 s loop.
Stepped, never tweened:

```css
.grain { animation: grain 1s steps(1) infinite; }
@keyframes grain {
  0%     { background-position:   0px   0px } 8.33%  { background-position: -47px  31px }
  16.66% { background-position:  83px -59px } 25%    { background-position: -19px  97px }
  33.33% { background-position: 131px  13px } 41.66% { background-position: -71px -43px }
  50%    { background-position:  29px 149px } 58.33% { background-position: 109px -89px }
  66.66% { background-position: -97px  67px } 75%    { background-position:  53px -17px }
  83.33% { background-position: -139px 113px } 91.66% { background-position:  7px -127px }
}
@media (prefers-reduced-motion: reduce) { .grain { animation: none } }
```

The app's grain reads stronger than 16 % overlay on the bands. Raise opacity to 0.25 to 0.35 for
the "strong grain" look [E].
