---
name: wrapped-2026-design
description: Design language reference for the Spotify Wrapped 2026 look, for building new work in that style. Charcoal ground, one neon ink per screen, soft contour-band art, stepped film grain, extra-wide display type, a vertical story pager, and tactile objects (foil pack, holographic trading cards, vinyl crate, iridescent badge). Use this whenever someone wants a "Wrapped style", "year in review", "rewind", "recap" or swipeable story experience, a neon-on-charcoal grainy aesthetic, topographic or thermal gradient art, holographic cards or a pack opening, or asks to make something look or feel like Spotify Wrapped, even if they only describe the look. Unofficial study, it teaches the language and never Spotify's logo, name, fonts or artwork.
license: MIT
metadata:
  version: "1.0"
---

# Wrapped 2026 design language

A reverse-engineered reference for the visual and motion language of Spotify Wrapped 2026, measured
frame by frame from the in-app stories and the public web page, then proven by building a full
31-story recap from it.

This is a study of someone else's design, not affiliated with or endorsed by Spotify. Use the
language: colour logic, texture, type contrast, motion, the way data becomes an object. Never ship
Spotify's logo, the Wrapped name as a product name, the Spotify Mix typefaces, or their
illustrations and photography. Give the new work its own name, mark and copy.

## The idea

A dark room, one coloured ink, and light that behaves like a map.

Every screen is charcoal with a single ink colour for all of its text. All the colour comes from
artwork made of soft, blurred contour bands: the same few hues stacked in a fixed order, like
elevation lines or a thermal image, bent into arcs, rings, portals and streaks at the edges of the
screen. A fine film grain steps over everything, so the neon feels printed. Type is very wide and
heavy, centred, small, sitting in the calm dark middle. On top sit physical objects with weight.
Text never bounces. Objects do.

## Ten rules that make it read as this language

1. **One ground, one ink per story.** `#1C1C1C` everywhere. Each story picks one ink and sets every
   word in it. No white body text, no second colour.
2. **Art carries the colour, type carries the meaning.** They do not overlap: art hugs the top 250
   and bottom 300 pt and bleeds off the edges, text holds the centre.
3. **Bands are ordered.** A stack runs through its hues in the same sequence, dark outside to a
   pale or warm core. Never a free two-colour gradient.
4. **Soft against sharp.** Bands blur. Covers, photos and cards are crisp, square, with no border
   and no shadow.
5. **Grain unifies.** One monochrome grain over art, ground and type, stepped 12 times a second.
6. **Width is the type contrast.** Extra-wide heavy display against normal-width text. A tall
   condensed face appears only on printed objects.
7. **Text rises and fades, objects have physics.** No overshoot on type. Springs, rotation and
   gravity belong to things you can hold.
8. **A story is a short timed intro, then it waits.** A progress bar runs for exactly as long as
   the entrance. When it ends, the controls appear in its place and the user drives.
9. **Data becomes an object.** A ranking is a countdown through a cloud of covers, a crate or a
   deck of cards. The plain list comes last, as the receipt.
10. **Dry one-liners.** A fact about the user, then a small deadpan aside that undercuts it.

## Tokens to start from

| Token | Value |
|---|---|
| Ground | `#1C1C1C`, deeper `#131313`, surface `#242424` |
| Inks | lavender `#9695F6`, lime `#C7E867`, coral `#F5877F`, plus count inks mint `#A5F2F5`, teal `#45BCC4` |
| Colourway 1 (violet to gold) | `#1C1C1C #34286A #4C3BCB #7196CA #629461 #528529 #BBE7E1 #EAC775` |
| Colourway 2 (green to cyan) | `#1C1C1C #2A411D #4A802A #D24643 #8476EF #9CBDF7 #BDF3FB #38C9C3` |
| Colourway 3 (red to ice) | `#1C1C1C #482122 #A54939 #A26638 #2FCA47 #1DA993 #4C9DF3 #9FEDFC #9AB6FB` |
| Canvas | 440 x 956 pt, 24 pt margins, chrome row at y 88, bottom row at y 908 |
| Display | a very wide heavy grotesque. Free stand-in: Anybody at `font-stretch: 150%`, weight 800 |
| Text | Figtree or DM Sans, 13 pt body |
| Poster | Anton or Anybody at `font-stretch: 50%`, on printed objects only |
| Entrance | rise 56 pt with fade over 600 ms, `cubic-bezier(0.16, 1, 0.3, 1)`, rows staggered 100 ms |
| Aside | fades in 850 ms after the headline starts |
| Bar | 392 x 4, linear, 1.3 s for a list, 1.8 s for a statement, 3 s for a number, 4.1 s for a reveal |
| Page change | a hard vertical push, 250 ms, no fade, chrome stays put |

Ink usually pairs with a colourway: lavender with 1, lime with 2, coral with 3.

`assets/tokens.css` has these as CSS variables, with the grain, the bar and the band canvas rule.

## Building a story

1. **Pick the template** from the 16 in `references/components-and-templates.md` (T1 statement, T2
   big number, T3 live count, T4 ranked list, T6 countdown reveal, T9 hero object, T11 card stack,
   T12 crate, T14 share card, T16 loader, and the rest). Most recaps alternate a T1 statement that
   sets up a beat with the template that pays it off.
2. **Pick one ink** and its colourway. Change ink between beats, never inside one.
3. **Add the band art** with `assets/bands.js`: `mountBands(canvas, { form, cw })`, where form is
   one of `arcs`, `diagonal`, `glows`, `rings`, `portal`, `starburst`, `corners`, `halo`, `spot`,
   `orb`, or your own `(dx, dy, t) => 0..1` height field. Style the canvas with `.w26-bands`. Keep
   the field at zero behind the text block.
4. **Set the type.** Headline 22 pt wide heavy, centred, at or just above the vertical centre. The
   key number inside a headline goes one weight heavier. Aside 13 pt in the same ink.
5. **Time it.** Headline at +0.1 s, art growing until about +1.2 s, aside at +0.9 s. Set the bar
   to the length of that entrance, then fade the controls in 300 ms after it ends.
6. **Lay the grain over everything**, including the type (`.w26-grain`).
7. **Give objects physics**, and nothing else: drag, fling, flip, float.
8. **Honour `prefers-reduced-motion`**: hold the bands on a still frame and stop the grain.

Open `assets/demo.html` in a browser to see one statement story with every form, colourway and ink.

## Where to read more

Read only what the task needs. Each file opens with a table of contents.

| File | Read it when |
|---|---|
| `references/foundations.md` | You need exact colour, the type scale, canvas zones and chrome, or the grain recipe (sections 0 to 6) |
| `references/art-and-motion.md` | You are drawing band art, an iridescent or printed object, or timing anything: motion tokens, number behaviours, object choreography, ambient loops (sections 7 and 8) |
| `references/components-and-templates.md` | You are building a component (pill, bar, ranked list, share card) or choosing and laying out one of the 16 screen templates (sections 9 and 10) |
| `references/voice-stories-tokens.md` | You are writing copy, planning the order of stories, or want the pitfalls and open questions (sections 11 to 15) |
| `references/build-notes.md` | You are implementing in code: band plateaus and field recipes, render cost, numeral fit rule, the story shell, covers without media, the foil pack, holographic cards with their layer stack and clip paths, an iridescent badge in pure SVG, and how to map the stories onto data that is not music (section 16) |

Figures are tagged by confidence: [M] measured, [E] estimated, [I] an inferred recipe, [B] built
and verified, [S] a stand-in. Trust [M] and [B] over the others.

## Getting it wrong

These are the mistakes that break the look fastest:

- White or grey body text, or two inks on one screen.
- A plain linear gradient standing in for a band stack. Bands need at least five ordered stops,
  each held as a plateau, and a pale core.
- Art behind the text block.
- Sharp shapes in the art, or blur, rounded corners and drop shadows on covers and photos.
- Grain that is smooth, coloured, or tweened between frames.
- Display type that is merely bold. It has to be wide.
- Bouncy text. Springs belong to objects only.
- Beat-synced flashing. The art breathes slowly; it does not strobe.
- A table where an object would do, or rounded numbers where exact ones are available.

## A complete example

The `year-in-code` skill in the same repository is a full build of this language on different
data: a 31-story recap of a developer's year, with every template above running in React and plain
CSS. Its `template/src` folder is the working reference for the shell, the band component, the
pack and the cards.
