# Customising the stories

## Contents

- The story list
- Builder status
- Rewording a story
- Adding a story
- Design rules to keep
- URL switches
- Recording tips

## The story list

Stories are built in `app/src/stories.tsx` by `buildPages`. Each entry has an `id` (shown after
`#` in the address bar), one `ink`, a `bar` length in seconds and a `render` function that returns
a template from `templates.tsx`. An entry whose data is missing evaluates to `false` and is
filtered out.

| Id | Template | Shows | Needs |
|---|---|---|---|
| `loader` | Loader | The year, tap to begin | always |
| `hello` | Statement | Greeting, repos and agents | always |
| `tool-calls` | LiveCount | Tool calls run by agents, counting up | agents |
| `first-commit` | Dated | Date and time of the first real commit | `first_commit` |
| `talked`, `prompts` | Statement, BigNumber | Prompts sent, with escalating praise | agents |
| `manners` | Statement | Please, thanks and interruptions | Claude Code logs |
| `openers` | RankedRows | The words prompts start with | agents, 3 or more openers |
| `agents` | Split | Agents by month, and the month you switched | agents |
| `clock-intro`, `clock` | Statement, BigNumber | Peak hour, night commits | always |
| `langs-intro`, `langs` | Statement, RankedRows | Top languages by lines added | 2 or more languages |
| `status` | Hero | The builder-status badge | always |
| `repos-intro`, `repo-3`, `repo-2`, `repo-1`, `repos` | Statement, Countdown x3, RankedCovers | Top repos, counted down through a cloud of covers | 3 or more repos |
| `launches-intro`, `launches` | Statement, Crate | What shipped, as sleeves in a crate | `launches.json`, 2 or more |
| `cast-intro`, `cast` | Statement, CardPack | Top models: a foil pack to tear open, cards to flip, a holographic winner | 3 or more models |
| `big-day-intro`, `big-day` | Statement, BigNumber | The day with the most commits | `big_day` |
| `year` | YearMap | The year as a heat field, streak and gap | always |
| `latest` | Dated | The latest a commit went in | `clock.latest` |
| `time-machine` | Statement with tabs | GitHub contributions, first year to this one | GitHub |
| `outro` | Statement lockup | The year and a quote or the totals | always |
| `share` | ShareCards | Swipeable summary posters | always |
| `cta` | Cta | See you next year, play again | always |

## Builder status

`merge.py` scores five traits against a plain baseline and picks the highest that reaches 1.0.
With none, the status is Steady Hand.

| Id | Title | Score |
|---|---|---|
| `night` | Midnight Shipper | share of commits between 00:00 and 05:00, divided by 20% |
| `dawn` | Dawn Patrol | share of commits between 05:00 and 09:00, divided by 18% |
| `weekend` | Weekend Warrior | share of commits on Saturday and Sunday, divided by 40% |
| `streak` | Streak Keeper | longest run of active days, divided by 60 |
| `agents` | Agent Wrangler | agent tool calls, divided by 250,000 |
| `steady` | Steady Hand | the fallback |

Titles, ring lettering, emblem and copy are in the `STATUS` table in `stories.tsx`. The emblems
are mask shapes in `Badge.tsx` (`GLYPHS`): white is metal, black is cut away, and the lighting
does the rest. To add a status, add a glyph, a `STATUS` entry and a score in `merge.py`.

## Rewording a story

Change the JSX passed as `headline`, `aside`, `para` or `label`. The voice that fits the design:

- A fact about the person, then a short dry aside that undercuts it. Never gushing.
- Second person, short sentences.
- Numbers exact and unrounded, wrapped in `<b>`. They are the only bold words.
- Kickers are literal labels ("Your peak hour"). Titles are the payoff.

## Adding a story

1. Pick the template that suits the figure: `Statement` for a sentence, `BigNumber` for one
   number, `RankedRows` for a top five, `Dated` for a moment in time, `Hero` for an object.
2. Add the figure to `year.json` in `merge.py` (the parser outputs hold far more than the app
   uses; see `data-format.md`) and to the `YearData` type in `data.ts`.
3. Add an entry to `buildPages`, guarded by the data it needs:

```tsx
data.extra?.busiest_file && {
  id: 'busiest-file', ink: 'coral', bar: 1.8,
  render: () => <Statement art={{ form: 'glows', cw: 'cw3' }}
    headline={<>You touched one file<br /><b>{data.extra.busiest_file.commits}</b> times.</>}
    aside="It knows what it did." />,
},
```

4. Set `bar` to the length of the entrance: 1.8 s for a statement, 3 s for a number, 1.3 s for a
   list. The controls appear when it ends.

## Design rules to keep

The full language is in the `wrapped-2026-design` skill. The short version:

- One ink per story, used for every word. Change ink between beats, not inside one.
- Ink pairs with a colourway: lavender with `cw1`, lime with `cw2`, coral with `cw3`.
- Band art stays at the top and bottom edges. Nothing colourful behind the text block.
- Text rises and fades with no bounce. Only objects (cards, sleeves, the pack) get physics.
- A setup statement, then the payoff. A ranking ends on the winner.
- Numerals are sized by `min(104, 380 / units)` px, where a digit is about 1.05 em wide and
  punctuation about 0.42 em. `BigNumber` does this for you.

## URL switches

| Switch | Effect |
|---|---|
| `#<id>` | Open on a story. The address bar follows as you move |
| `?status=<id>` | Preview another builder status |
| `?still` | Hold the film grain still, which keeps recordings small |

## Recording tips

`scripts/record.mjs` captures stories from the running dev server.

- A story argument is `id[:seconds[:actions]]`. Default length is 6 seconds; give a number story
  its bar length plus 3.
- The pack needs input: `"cast:16:tap@1.2,swipe@4,swipe@5.5,swipe@7,swipe@8.5"` tears it open and
  flings four cards away to reach the holographic one.
- GIFs come out 360 px wide at 15 frames a second, usually 2 to 5 MB each. `--width 300` and
  `--fps 12` cut that by half. `--format mp4` is far smaller and is what X and Reddit prefer.
- `--reel NAME` joins the stories into one file in the order given.
