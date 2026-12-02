---
name: year-in-code
description: Build a personal "year in code" recap, a swipeable Wrapped-style story app made from the user's own local git history, GitHub activity and coding-agent logs (Claude Code, Codex). Use this whenever someone asks for their coding wrapped, code rewind, dev year in review, GitHub wrapped, Claude Code wrapped, "how much did I code this year", a recap of their commits, prompts or agent usage, or shareable GIFs of their coding stats, even if they do not say "year in code". Parses everything locally with bundled scripts, merges it into one JSON file, and runs a ready-made React app with 31 animated stories, a foil card pack of their top models, and a builder-status badge.
license: MIT
compatibility: Needs git, Python 3.9+ and Node 20+. Optional - the gh CLI (GitHub stats), Claude Code or Codex logs on this machine (agent stats), Chrome and ffmpeg with Node 22+ (GIF export).
metadata:
  version: "1.0"
---

# Year in code

Turn a developer's year into a story app: 31 full-screen animated stories in the look of a music
recap, driven by their real numbers. Commits, repos, languages, peak hour, longest streak, biggest
day, prompts sent to coding agents, the models that wrote the most, and a builder status earned
from the data.

Everything is computed on the user's machine by the scripts in this skill. The app is a small
Vite + React project in `template/` that reads one file, `src/year.json`.

Paths below are relative to this skill's folder (the folder holding this file; in Claude Code,
`${CLAUDE_SKILL_DIR}`). Call it `SKILL` and substitute the real path in commands.

## What the user ends up with

```
<project>/
  data/     git.json, github.json, claude.json, codex.json, config.json, launches.json
  app/      the story app (a copy of template/), with src/year.json holding their year
  media/    GIFs or MP4s of chosen stories, if they asked for them
```

## Workflow

### 1. Settle four things

Work these out from the conversation and the machine before asking. Ask only for what is missing.

- **Year.** Default: the current year (the window ends today if the year is not over).
- **Where their code lives.** One or more folders to search for git repositories, for example
  `~/code`. If unsure, look for the usual suspects (`~/code`, `~/dev`, `~/Developer`, `~/projects`,
  `~/src`, `~/work`) and confirm.
- **Where to build.** Default: `./year-in-code` in the current folder. Never build inside this
  skill's folder.
- **First name** for the greeting. Optional.

### 2. Parse the sources

Run all four at once: they are independent and read-only. Each writes one JSON file of aggregates
and prints a short summary. A source that is not on this machine writes `"available": false` and
exits cleanly, and its stories are simply left out. Only local git is required.

```bash
python3 SKILL/scripts/git.py    --root ~/code --year 2026 --out <project>/data/git.json
python3 SKILL/scripts/github.py --year 2026 --out <project>/data/github.json
python3 SKILL/scripts/claude.py --year 2026 --out <project>/data/claude.json
python3 SKILL/scripts/codex.py  --year 2026 --out <project>/data/codex.json
```

- `git.py` takes `--root` more than once, `--exclude '<glob>'` to skip folders (forks, vendored
  code, backups), and `--email` when the user commits under addresses that are not in their git
  config. It counts each commit once across clones and worktrees.
- `github.py` uses the logged-in `gh` CLI, read-only. If `gh auth status` fails, skip it and say so;
  do not try to log the user in. `--no-private` keeps private repositories out of every list.
- `claude.py` and `codex.py` read session logs under `~/.claude` and `~/.codex`. Large histories
  take a few minutes: run them in the background and carry on with step 3.
- All four take `--tz <IANA zone>` when the user's year happened in a zone other than this
  machine's.

Read each script's printed summary. If a number looks wrong (zero commits, a repo count far off),
fix the inputs now: usually a missing `--root` or `--email`.

### 3. Add the human parts

Two small files the scripts cannot write. Both are optional, both make the result much better.

**`data/config.json`** shapes what is shown:

```json
{
  "name": "Sam",
  "hide": ["client-*", "acme-internal"],
  "rename": { "tidepool-web": "Tidepool" },
  "lanes": { "work": "Day job", "oss": "Open source" },
  "quote": { "text": "It works on my machine, and now on yours.", "note": "From a commit in October" }
}
```

`hide` takes glob patterns for repositories that must not appear by name (employer and client
work). Their commits still count in the totals; their names and commit subjects are replaced.
Look at the repo list in `git.json` and **ask the user which repositories are private to an
employer or client before going further**. People share these recaps, and a leaked client name is
the one mistake that cannot be taken back.

**`data/launches.json`** is the "things that shipped" crate, three to six entries:

```json
[{ "name": "tidepool", "tag": "v1.0", "label": "Shipped", "date": "14 March",
   "fact": "A tide tracker that finally left localhost." }]
```

Draft it yourself from evidence: tags and releases in `git.json` and `github.json`, repositories
created this year, READMEs and changelogs of the top repos. One dry, specific line each (under 60
characters reads best). Show the draft to the user and let them correct it. Leave the file out if
nothing shipped; the story is skipped.

### 4. Merge and run

```bash
cp -R SKILL/template <project>/app
python3 SKILL/scripts/merge.py --data <project>/data --out <project>/app/src/year.json
cd <project>/app && npm install && npm run dev
```

`merge.py` prints what it used, the totals, and the builder status it picked with the scores
behind it. Open the address Vite prints. Arrow keys, scroll or swipe move between stories; `r`
replays one.

### 5. Check it like a designer would

Walk every story before handing it over. If you have a browser tool, use it; otherwise ask the
user to click through once. Look for:

- **Text that overflows or wraps badly.** Long repository names are the usual cause. Fix with a
  `rename` in `config.json` and merge again.
- **Private names** on the repo countdown, the top-repos list, the first-commit and latest-night
  chips, the big-day story and the share posters.
- **A status that does not fit.** Override with `"status"` in `config.json`: `night`, `dawn`,
  `weekend`, `streak`, `agents` or `steady`. Preview any of them with `?status=dawn` in the URL.
- **A story with nothing to say** (a streak of 3 days, a "big day" of 12 commits). Remove its entry
  from `buildPages` in `app/src/stories.tsx`.

Then tune the copy. The asides in `app/src/stories.tsx` are written to be generic; one or two
lines rewritten for this person's actual year (their real project, their real habit) are what make
it feel made for them. Keep the voice: a fact about them, then a dry aside. Numbers exact and
bold, nothing else bold. `references/customising.md` has the story list and how to add one.

### 6. Share it, if they want to

```bash
node SKILL/scripts/record.mjs --url http://localhost:5173 --out <project>/media hello prompts:9 status
```

Each argument is a story id (the part after `#` in the address bar), optionally with seconds and
taps: `"cast:16:tap@1.2,swipe@4,swipe@5.5"`. Add `--format mp4` for video and `--reel my-year` to
also join the stories into one file. It drives a headless Chrome and needs ffmpeg.

Good first picks for a post: `hello`, `prompts`, `clock`, `status`, `cast`, `big-day`, `year`.
Before anything is posted, look at every frame once more for private names.

`npm run build` writes a static site to `app/dist` for hosting. The built site contains
`year.json` in full, so the same privacy check applies.

## Privacy rules

- Everything runs locally. The only network use is `github.py` reading the user's own account
  through `gh`, and the fonts the app loads from Google Fonts.
- The scripts write counts, names and dates. They never write prompt text, file contents, email
  addresses or absolute paths. The first and the latest commit subject are the only free text
  carried into the app.
- Do not print the contents of the user's logs or parsed files into the conversation beyond the
  figures needed to do the work, and never send them to any other service.
- Do not commit `data/` or `app/src/year.json` to a public repository unless the user asks.

## When something is missing

| Situation | What to do |
|---|---|
| No `gh`, or not logged in | Skip GitHub. The time-machine story and one share poster drop out |
| No agent logs | Skip them. The app becomes a 20-story git recap, still complete |
| Only one agent | The split chart becomes a single-agent chart on its own |
| Fewer than 3 models | The card pack is skipped |
| Fewer than 3 repositories | The countdown and top-repos stories are skipped |
| Uses another agent (Cursor, Aider, Gemini CLI) | Write a small parser that emits the shape in `references/data-format.md` and add it to `merge.py` |
| Year not finished | Fine. The window ends today and the app says "N of M days" |

## Reference files

- `references/data-format.md`: the `year.json` schema the app reads, what each parser emits, and
  the config and launches files. Read it before changing `merge.py` or adding a source.
- `references/customising.md`: every story with its template and the data it needs, the
  builder-status rules, how to add or reword a story, the design rules to keep, and recording tips.
- The look itself is documented in the sibling skill `wrapped-2026-design`.
