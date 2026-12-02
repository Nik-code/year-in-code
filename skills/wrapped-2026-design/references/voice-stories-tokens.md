# Voice, story map, starter tokens, pitfalls, unknowns

> Part of an unofficial study of the Spotify Wrapped 2026 design language. Not affiliated with or
> endorsed by Spotify. Use the language; do not ship their logo, the Wrapped name, the Spotify Mix
> typefaces, their illustrations or their photography.

Tags: **[M]** measured from native frames or the live page, **[E]** estimated by eye, **[I]** an inferred
recipe that matches the look, **[B]** built and verified in a browser, **[S]** a stand-in for an asset
the original has and this study does not. Sizes are in pt on a 440 x 956 canvas.

## Contents

- 11. Voice
- 12. Story map
- 13. Starter tokens
- 14. Getting it wrong
- 15. What is still unknown

## 11. Voice

- Second person, present or past tense, short. A statement of fact about the user followed by a
  dry aside that undercuts it.
- The aside is the personality: self-aware, a little teasing, never gushing.
- Numbers are specific and unrounded, and are the only bold words in body copy.
- Praise escalates with the number (four words across the minutes count).
- Gesture hints are plain and sometimes playful (the pack's hint adds a sound effect in
  asterisks).
- Kickers are literal labels ("Your top song"); titles are the payoff.

## 12. Story map

| # | Story | Ink | Art | Template |
|---|---|---|---|---|
| 0 | Loader, logo splash, Party cover, hub, share-card shelf | lime, lavender | Party cover bands, hub banner arcs | T16 |
| 1 | Opening: logo, greeting | lavender | Arc stacks, CW1 | T1 |
| 2 | Live count of people who opened Wrapped | lavender | Arcs and ghost globe | T3 |
| 3 | Intro track: first song of the year | coral | Video, then iso-glows CW3 | T7, T8 |
| 4 | Minutes listened | lime, then four count inks | Diagonal flow CW2 | T1, T2 |
| 5 | Listening age | lavender | Arc stacks CW1 | T1, T2 |
| 6 | Genres | coral, white active row | RGB rings and spiral | T1, T4 |
| 7 | Sound Status | lavender | Iridescent 3D objects | T1, T9 |
| 8 | Top songs countdown, list, playlist promo | coral | Diagonal ellipses CW3, cover cloud, video | T1, T6, T4 |
| 9 | Top playlists | lime | Ring disc on a green-tinted ground | T1, T5 |
| 10 | Top albums crate | lavender | Blob rings, albums variant | T12, T5 |
| 11 | Listening Place | lime, then lavender | Portal, then filmed scene | T1, T10 |
| 12 | Top artists pack and cards | lavender | Violet corner glows, foil, cards | T1, T11 |
| 13 | Audio Twin | lavender, then lime | Video, banded map and globe | T1, T13 |
| 14 | Time Machine | lavender | Starburst | T1 |
| 15 | Outro lockup, summary card, Party prompt | coral, lime | Arc stacks in two colourways | T14, T15 |

Inks rotate so that no two neighbouring stories of the same kind share one, and the ink always
complements the art behind it.

## 13. Starter tokens

```css
:root {
  color-scheme: dark;
  /* ground */
  --w26-ground: #1C1C1C;
  --w26-ground-deep: #131313;
  --w26-surface: #242424;
  /* inks: set --w26-ink per story */
  --w26-lavender: #9695F6;
  --w26-lime: #C7E867;
  --w26-coral: #F5877F;
  --w26-mint: #A5F2F5;
  --w26-teal: #45BCC4;
  --w26-ink: var(--w26-lavender);
  /* type: swap in licensed faces */
  --w26-display: "Anybody", "Archivo Expanded", system-ui, sans-serif;
  --w26-text: "Figtree", "DM Sans", system-ui, sans-serif;
  --w26-poster: "Anton", "Barlow Condensed", sans-serif;
  /* motion */
  --w26-ease-out: cubic-bezier(0.16, 1, 0.3, 1);
  --w26-ease-count: cubic-bezier(0.45, 0, 0.2, 1);
  --w26-rise: 600ms;
  --w26-fade: 400ms;
  --w26-stagger: 100ms;
  --w26-aside-delay: 850ms;
  --w26-push: 250ms;
  /* geometry at 440 wide */
  --w26-margin: 24px;
  --w26-bar-h: 4px;
  --w26-pill-h: 48px;
}

.w26-headline {
  font: 800 22px/1.2 var(--w26-display);
  font-stretch: 150%;            /* the web hero uses 156.25% */
  color: var(--w26-ink);
  text-align: center;
  letter-spacing: -0.01em;
}
.w26-aside { font: 400 13px/1.45 var(--w26-text); color: var(--w26-ink); text-align: center; }
.w26-rise  { animation: w26-rise var(--w26-rise) var(--w26-ease-out) both; }
@keyframes w26-rise { from { opacity: 0; transform: translateY(56px) } }
@media (prefers-reduced-motion: reduce) { .w26-rise { animation-duration: 1ms } }
```

## 14. Getting it wrong

- White or grey body text. Everything is the story ink.
- Two inks on one screen.
- A plain linear gradient standing in for a band stack. Bands need at least five ordered stops and
  a pale core.
- Sharp-edged shapes in the art, or blurred media.
- Rounded corners or drop shadows on covers and photos.
- Grain that is smooth, coloured, or tweened between frames.
- Bouncy text. Springs belong to objects only.
- Display type that is merely bold. It has to be wide.
- Art behind the text block.
- Beat-synced flashing. The art breathes with loudness; it does not strobe.

## 15. What is still unknown

- **Fonts in the app.** The web page confirms Spotify Mix UI and Spotify Mix UI Title Variable.
  The condensed face on the pack and cards is not identified; Anybody at width 50 is the working
  stand-in (16.4).
- **Font sizes** are estimates from cap heights. Cap heights themselves are measured.
- **Alpha values** of chips, buttons and scrims.
- **Recording colour.** Hexes come from an SDR screen recording. The ground matches the web value
  within one level, so any shift is small.
- **Auto-advance.** No story advanced by itself in the recording once its controls appeared.
- **Loop periods** of slow art (glows, object float, band breathing) were seen for about one cycle.
- **Taps not recorded**: a ranked-list row, the share flow, a year tab, the top-playlists collage.
- **Not captured at all**: the Listening Receipts view, Wrapped Party gameplay, the other two
  summary cards, and any story skipped in this session.
- **Audio reactivity** is a statistical finding (brightness against loudness), not a traced
  mapping.
