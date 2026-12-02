# Components and the 16 screen templates

> Part of an unofficial study of the Spotify Wrapped 2026 design language. Not affiliated with or
> endorsed by Spotify. Use the language; do not ship their logo, the Wrapped name, the Spotify Mix
> typefaces, their illustrations or their photography.

Tags: **[M]** measured from native frames or the live page, **[E]** estimated by eye, **[I]** an inferred
recipe that matches the look, **[B]** built and verified in a browser, **[S]** a stand-in for an asset
the original has and this study does not. Sizes are in pt on a 440 x 956 canvas.

## Contents

- 9. Components
- 9.1 Story shell
- 9.2 Now-playing pill
- 9.3 Progress bar
- 9.4 Next hint
- 9.5 Pills and badge
- 9.6 Ranked list
- 9.7 Track chip (over video)
- 9.8 Fact grid
- 9.9 Avatar badge
- 9.10 Banner card (outside the stories)
- 9.11 Bottom sheet
- 9.12 Summary share card
- 10. Screen templates
- T1 Statement
- T2 Big number
- T3 Live count
- T4 Ranked list
- T5 Collage summary
- T6 Countdown reveal
- T7 Video statement
- T8 Tile result
- T9 Hero object
- T10 Look-around scene
- T11 Card stack
- T12 Crate
- T13 Globe and profile
- T14 Share card
- T15 Call to action
- T16 Loader and splash

## 9. Components

### 9.1 Story shell

Charcoal page, art layer, grain over art and under chrome, fixed top chrome, per-page bottom row.

### 9.2 Now-playing pill

- Replaces the centre logo once a story has its own track.
- 40 tall, y 68 to 108, fully rounded, width hugs content up to about 250, centred on x 220.
- Fill translucent dark with backdrop blur [E], 1 pt lighter hairline.
- Content: 3-bar animated equaliser, track title in Text bold 11 to 13 white, a middle dot, artists
  in regular. Long text scrolls as a marquee.
- Morph, 200 to 300 ms: the logo shrinks, becomes a small grey pill, widens, text fades in. The
  reverse on exit, during the page push.
- The track follows the content: each card or sleeve switches the audio and the pill text about
  0.2 s after it lands.

### 9.3 Progress bar

x 24 to 416, y 906 to 910, 4 pt, round caps, white fill on a faint 25 % white track. Linear. One bar
per page, not a segmented story bar. It first appears 4 to 6 pt low and settles in 100 ms, and
vanishes within about 80 ms of completing.

### 9.4 Next hint

Label "Next" (Text regular about 11, white) centred at (44, 868) over a 48 pt circle at (44, 908):
translucent dark fill, white down arrow, 2 pt stroke. Appears only after the bar completes. The
arrow points down; the gesture is a swipe up.

### 9.5 Pills and badge

| Element | Spec [M] |
|---|---|
| Share pill | 149 x 48 at (220, 908), radius 24, white, label "Share this story" Text bold 14 to 16 in `#121212`. Fades in through grey. Only on stories with a payoff |
| CTA pill | Same shape, width to fit (124 to 170). White for library actions, solid lime for the party prompt |
| Small pill | 76 x 32 or 90 x 32, white, bold 13 to 14; "Replay" carries a 14 pt icon. Pressed state `#C8C8C8` |
| Gradient CTA | 219 x 56, animated red-to-violet gradient, dark label `#241D2E` |
| TOP N badge | 36 to 48 pt circle at about (395, 908), translucent dark, two lines "TOP" / "20" in tiny heavy caps |
| Year tab | 66 x 32 pills, 14 gap, selected one filled lavender with dark label and snapped to centre |

### 9.6 Ranked list

Two variants.

**Rows with hairlines** (genres): margins 20, rows 85.5 tall with 1 pt hairlines in a desaturated
ink `#D0918A`. Number column centred at x 30 (Text regular 20), title at x 52 (Display Wide black
30), a 15 pt play triangle right-aligned at x 418. The active row is 124 tall, all white including
its hairlines, with a smaller title (25), a hint line under it and an equaliser in place of the
triangle. Rows enter 100 ms apart, each rising 55 pt.

**Tapered covers** (songs): square covers at left x 50 shrinking 135, 121.5, 108, 94.5, 81 (100 %
down to 60 %), rows touching. Rank at x 27, text 16 pt right of the cover so the text column steps
left as covers shrink. Title Display Wide heavy 16 with ellipsis, artist Text regular 15.

A centred variant with no covers (playlists) uses rank plus title at 14, 31 pt pitch.

### 9.7 Track chip (over video)

70 tall, radius about 12, width to fit. 40 pt thumbnail, 13.5 gap, title Display Wide bold 11 over
artist Text regular 11. Near-black fill at about 0.85. A 2.5 pt violet border that brightens toward
the bottom, with a blurred violet, pink, coral, orange, olive glow falling about 20 pt below it and
none above. While the scene moves the chip is bare (thumbnail and text only); the card state fades
in over about 0.1 s as the scene comes to rest.

### 9.8 Fact grid

2 x 2, columns centred 94 either side of x 220, row pitch 72. Each cell: label (Text regular 12)
over value (Display Wide bold 13 to 14), 21 pt apart, centre aligned. No dividers, no cards. All
four cells fade in together.

### 9.9 Avatar badge

108 pt circle with a three-line glowing ring: coral outside, violet, then cyan or green inside.

### 9.10 Banner card (outside the stories)

408 x 219, radius 17, grainy `#1C1C1C` ground, slowly drifting band art cropped by the card, title
in Display Wide heavy 22 at the ink colour, subtitle in Text 14 to 15, white 76 x 32 pill 16 pt
above the bottom edge. Press feedback is a thin coloured rim fading in over 3 to 4 frames.

### 9.11 Bottom sheet

`#171717`, top radius about 28, a 28 x 4 grabber `#3D3D3D`, a grey section title, rows at 52 pt
pitch with a 22 pt outline icon at x 24, a bold 15 label at x 60, and a 40 x 22 toggle (on: light
track `#EBEBE7` with a dark knob; off: `#3A3A3A` with a light knob). Slides up in 280 ms over a
60 % black scrim.

### 9.12 Summary share card

The main shareable artefact. 322 x 574 (9:16), square corners, charcoal body, soft red-brown halo.

- Header: band art (CW3) from the top to about 41 % of the height, fading into the body, with a
  188 pt square photo centred 27 pt below the top.
- Padding 24. Two columns starting 24 and 169 from the left edge.
- Lists: label (Text regular 11.5, ink at 85 %) then five numbered rows (Text bold 15, pitch 17),
  truncated with an ellipsis.
- Stats: label, then a 24 pt bold value; a two-line value uses a 29 pt pitch.
- Footer: a 31 pt logo disc in the ink colour at the left, and the URL in bold caps 15 right
  aligned, 26 pt above the bottom.
- One ink (coral) for everything on the card.
- It sits in a three-card horizontal carousel with 42 pt of the next card showing, page dots
  (6 pt, 16.5 pitch) and a "Share" pill below. The other cards use other inks.

## 10. Screen templates

Each is a slot list plus a timeline from the moment the page lands (t0).

### T1 Statement

The workhorse: 14 of the stories open with one.

- Slots: headline (1 to 4 lines, `headline`, centred, block centre about y 462), aside
  (`sub-line`, 22 pt below), art at top and bottom, bar, Next.
- t0 +0.1: headline rises 40 to 125 and fades in, 550 to 700 ms.
- t0 +0.1 to +1.2: art grows in from the corners or blooms outward, outside colours first.
- t0 +0.9: aside fades in, 300 to 600 ms, no travel.
- t0 +1.8: bar completes and vanishes. +0.1 to +0.3: Next fades in. Wait.
- Variants: inside a portal; over 3D objects (which expand outward from a small central cluster
  in 0.5 s); over a frozen starburst.

### T2 Big number

- Slots: kicker or praise word (y about 370), numeral (centre y about 447 to 469), label or
  paragraph below, optional share pill.
- The numeral arrives with the page already reading "0". The label rises 26 to 30 and fades.
- The count runs (8.3). A paragraph fades in when the count is about 78 % done.
- 0.3 s after the count stops: share pill and Next fade in.

### T3 Live count

A 230 pt globe fades in over 450 ms, drops to a 20 % ghost after 0.65 s, and the number rises 40 pt
into its place. Two small lines fade in 0.85 s later. The value hard-swaps every 0.7 s.

### T4 Ranked list

Section title rises and fades, then rows at 100 ms intervals (9.6). Bar 1.3 s. Then share pill,
Next and the TOP N badge.

### T5 Collage summary

Title, a hint ("Tap to explore"), 3 to 5 overlapping square covers appearing 70 to 100 ms apart,
then a numbered list. Covers are axis-aligned for playlists and rotated up to 8 degrees for albums.

### T6 Countdown reveal

One 4.1 s story per rank: cover cloud and lens (1 s), pan to centre (0.7 s), hold (0.4 to 0.6 s),
zoom-through (0.3 s), then background and text. Rank 3 lands on band art with a 382 pt cover; ranks
2 and 1 dissolve into full-screen video under a maroon scrim. Text stack: rank label, title
(+40 ms), artist (+100 ms), stat line (+0.7 to 0.95 s), each rising 15 to 20.

### T7 Video statement

Full-bleed looping video, bottom scrim, three centred lines (kicker 16 regular wide, headline 30,
value 30) sliding up 70 to 100 ms apart. The value rolls like an odometer. Then the text fades in
100 ms and the video collapses into a tile for a T8 result.

### T8 Tile result

Glow art, a 9:16 video tile with a square cover overlapping its lower right, three text lines, then
share pill and Next.

### T9 Hero object

No text. A glow rides in with the page and expands to full bleed; the object scales up from the
centre; it rests; its action plays (lid opens); it hands its contents to a reveal: kicker 15 at
y 213, title 30 at y 246, the object at centre with a two-tone halo, a three-line paragraph at
y 703 to 741, share pill.

### T10 Look-around scene

Filmed plate with top and bottom scrims, kicker and title at the top, caption at the bottom, a
"Look around" hint with arrows that fades out on the first drag. Horizontal drag pans the plate;
chips are anchored in the scene, not the screen.

### T11 Card stack

Rank label above (fixed position, cross-fades on change), the stack, a two-line hint below ("Tap to
flip" / swipe). Tap flips to a back face with a 2 x 2 stat grid and a top song. Preceded by a pack
opening and followed by a number-one reveal.

### T12 Crate

Stack above, text block below it (label 14, title 22, artist 13 bold, stat 13). On each swipe the
old block fades out over 150 ms, a 100 ms gap, the new one fades in over 250 ms with a 6 pt rise.
The crate wraps around to its cover sleeve after the last album.

### T13 Globe and profile

Globe spins, zooms and lands; meanwhile avatar, label and place name cascade in 60 to 70 ms apart,
then the fact grid 0.8 s later.

### T14 Share card

The card slides in from the right and up 80 pt over 0.5 s; title above fades in; the share pill
pops from a dot in 0.2 s.

### T15 Call to action

Arcs bloom, then title, body (+0.9 s) and button (+0.7 s). Each arrival re-centres the block
upward by about 12 pt.

### T16 Loader and splash

A single lime percentage in `numeral-load` centred at (220, 508), updated by hard cuts as real
progress arrives. At 100 % it holds 0.55 s, then blurs to 8 pt, fades and shrinks slightly over
0.6 s. A 386 pt logo disc made of flowing bands wipes in over 450 ms, holds 1.3 s, shrinks and
dissolves.
