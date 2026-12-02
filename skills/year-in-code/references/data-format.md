# Data format

## Contents

- The pipeline
- `year.json`: what the app reads
- Parser outputs: the keys `merge.py` uses
- `config.json`
- `launches.json`
- Adding a source

## The pipeline

```
git.py     \
github.py   \                    config.json, launches.json
claude.py   /--> data/*.json --> merge.py --> app/src/year.json --> the app
codex.py   /
```

Each parser is independent, read-only and writes aggregates only. `merge.py` is the single place
where sources are combined, renamed, hidden and turned into the figures the stories print. The app
never computes a statistic: it formats what `year.json` holds.

## `year.json`: what the app reads

The types live in `template/src/data.ts`. Blocks marked optional may be absent; the stories that
need them are left out.

| Key | Shape | Notes |
|---|---|---|
| `year` | number | The calendar year |
| `name` | string, optional | First name for the greeting |
| `totals` | `commits`, `repos`, `active_days`, `window_days`, optional `prompts`, `tool_calls`, `agent_hours`, `ai_coauthored` | `active_days` counts days with a commit or a prompt |
| `first_commit` | `repo`, `day`, `time`, `hour`, `subject`, optional | First non-merge commit of the year |
| `clock` | `peak_hour`, `night_commits`, `night_prompts`, `night_share`, `dawn_share`, `weekend_share`, `top_weekday`, optional `latest` | Shares are whole percentages of commits. Night is 00:00 to 04:59, dawn is 05:00 to 08:59. `latest` is the commit made latest into a night |
| `languages` | `count`, `rows[]` of `name`, `lines`, `repos` | Programming languages by lines added. Data and markup formats are not counted |
| `repos[]` | `name`, `lane`, `commits`, `active_days`, `language` | Sorted by commits, at most 12. `lane` is the first folder under the search root |
| `big_day` | `day`, `commits`, `top_repo`, `top_repo_commits`, optional `hour_commits`, `session_tool_calls` | Left out below 10 commits |
| `heat` | `weekly[]`, `hot_month`, `streak_days`, `gap_days`, `busiest_week_commits` | `weekly` is commits plus prompts in 7-day buckets from 1 January |
| `agents` | `list[]`, `models[]`, `tools[]`, `openers[]`, optional `switch_month`, `manners`, `median_words` | Present when at least one agent has prompts |
| `agents.list[]` | `id`, `name`, `prompts`, `sessions`, `hours`, `tool_calls`, `first`, `last`, `streak`, `monthly[12]` | Sorted by prompts |
| `agents.models[]` | `name`, `tool`, `output`, `count`, `count_label`, `cached`, `share` | Sorted by output tokens. `share` is a percentage of all output |
| `github` | `since`, `yearly{}`, `contributions`, `prs_merged`, `repos_created` | `yearly` maps a year to GitHub's contribution total |
| `launches[]` | `name`, `tag`, `label`, `date`, `fact` | From `launches.json` |
| `status` | `id` | `night`, `dawn`, `weekend`, `streak`, `agents` or `steady` |
| `quote` | `text`, optional `note` | From `config.json`; shown on the outro |

`template/src/year.json` in this skill is a made-up example with every block filled in.

## Parser outputs: the keys `merge.py` uses

All four share: `id`, `available` (false with a `reason` when the source is missing), `window`
(`start`, `end`, `tz`), `daily` (ISO date to count), `hourly` (24 counts), `weekday` (7 counts,
Monday first), `longest_streak`, `notes` (how each figure was counted).

| File | Keys read by `merge.py` |
|---|---|
| `git.json` | `totals.commits`, `totals.repos_touched`, `repos[]` (`name`, `lane`, `commits`, `additions`, `active_days`, `top_language`, `languages`), `languages.programming_lines_added`, `biggest_day`, `latest_night`, `weekend_commits`, `ai_coauthored.commits`, `extras.first_non_merge_commit`, `extras.most_commits_in_one_hour`, `extras.busiest_week`, `extras.imported_code_suspects` |
| `github.json` | `account_created`, `totals.calendar_contributions_window`, `totals.prs_merged`, `totals.repos_created`, `extras.contribution_yearly_all_time` |
| `claude.json` | `totals` (`prompts`, `sessions`, `hours_active`, `tool_calls`), `tokens.by_model` (`output`, `messages`, `cache_read`), `tools.top40`, `prompt_style` (`opening_words_top20`, `contains_please`, `contains_thanks`, `contains_thank_you`, `interruptions`, `median_words`), `extras.most_tool_calls_in_one_session` |
| `codex.json` | `totals` (`prompts`, `sessions`, `hours_active`, `tool_calls.total`), `tokens.by_model` (`output`, `cached_input`), `models.turns`, `prompt_style` (`top_opening_words`, `median_words`) |

Each parser writes more than this (per-project tables, monthly series, tool and shell breakdowns,
commit-subject statistics, pull request lists). Those extra keys are there for stories you add
yourself. Open the file and read its `notes` before using a figure.

## `config.json`

Optional, in the data folder. Every key is optional.

| Key | Effect |
|---|---|
| `name` | Greeting: "Hey Sam." |
| `hide` | Glob patterns. Matching repositories vanish from lists. Where one must be named (first commit, big day) it becomes "Private repo" and its commit subject is replaced |
| `rename` | Map of repository folder name to display name |
| `lanes` | Map of lane (first folder under the search root) to display label. Map a lane to `""` to hide the label |
| `status` | Force a builder status instead of the computed one |
| `quote` | `{ "text", "note" }` for the outro, in place of the totals line |

## `launches.json`

Optional, in the data folder: an array of up to eight objects with `name`, `tag` (a short version
or word printed on the sleeve), `label` (a category such as Shipped, Open source, Beta), `date`
(free text, "14 March") and `fact` (one line).

## Adding a source

1. Write `scripts/<tool>.py` that emits the shared keys above plus `totals.prompts`,
   `totals.sessions`, `totals.hours_active`, `totals.tool_calls` and `tokens.by_model`. Aggregates
   only, read-only, `"available": false` when there is nothing to read.
2. In `merge.py`, load it with `source(folder, "<tool>")`, add it to the day series, and append an
   entry to `agents` the way the Codex block does.
3. The app needs no change for a second or third agent in the totals, the model cards and the
   openers. The split chart shows the top two.
