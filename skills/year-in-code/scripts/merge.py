"""Merge the parsed sources into the one file the app reads: src/year.json.

Usage:
    python3 merge.py --data data --out app/src/year.json

Reads data/git.json (required) and, when present and available, data/github.json,
data/claude.json and data/codex.json. Two optional files are written by hand or by the agent:

    data/config.json    {"name": "Sam", "rename": {"repo": "Nice Name"}, "hide": ["client-*"],
                         "lanes": {"Work": "Acme"}, "status": "night",
                         "quote": {"text": "...", "note": "..."}}
    data/launches.json  [{"name", "tag", "label", "date", "fact"}, ...]   what shipped this year

Nothing is estimated. A figure the sources do not hold is left out, and the story that needs it
is dropped by the app. Standard library only.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
STATUSES = ("night", "dawn", "weekend", "streak", "agents", "steady")


def load(folder: Path, name: str):
    path = folder / f"{name}.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as err:
        sys.exit(f"{path} is not valid JSON: {err}")


def source(folder: Path, name: str):
    """A parser output, or None when the file is missing or says it had nothing to read."""
    d = load(folder, name)
    return d if isinstance(d, dict) and d.get("available", True) else None


def day_label(iso: str) -> str:
    d = datetime.fromisoformat(iso[:10])
    return f"{d.day} {d.strftime('%B')}"


def clock(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace(" ", "T")[:19])


def longest_run(flags: list[bool]) -> int:
    best = run = 0
    for on in flags:
        run = run + 1 if on else 0
        best = max(best, run)
    return best


def model_name(mid: str) -> str:
    """claude-opus-5-5 -> Opus 5.5, claude-3-5-sonnet-20241022 -> Sonnet 3.5, gpt-5.3-codex -> GPT-5.3 Codex."""
    if mid.startswith("claude-"):
        parts = [p for p in mid[7:].split("-") if not re.fullmatch(r"\d{8}", p)]
        words = [p for p in parts if not p.isdigit()]
        nums = [p for p in parts if p.isdigit()]
        return f"{' '.join(w.title() for w in words)} {'.'.join(nums)}".strip()
    if mid.startswith("gpt-"):
        head, *rest = mid[4:].split("-")
        return " ".join([f"GPT-{head}", *(r.title() for r in rest)])
    return mid


def tool_total(v) -> int:
    return int(v.get("total", 0)) if isinstance(v, dict) else int(v or 0)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", default="data", help="folder holding the parser outputs (default: data)")
    ap.add_argument("--out", default="src/year.json", help="where to write the merged file (default: src/year.json)")
    args = ap.parse_args()
    folder = Path(args.data)

    git = source(folder, "git")
    if not git:
        sys.exit(f"{folder / 'git.json'} is missing or empty. Run git.py first: local git history is the one required source.")
    gh, cl, cx = source(folder, "github"), source(folder, "claude"), source(folder, "codex")
    cfg = load(folder, "config") or {}
    launches = load(folder, "launches") or []

    start = date.fromisoformat(git["window"]["start"][:10])
    end = date.fromisoformat(git["window"]["end"][:10])
    year = start.year
    days = [start + timedelta(n) for n in range((end - start).days + 1)]

    rename, lanes_cfg, hide = cfg.get("rename", {}), cfg.get("lanes", {}), cfg.get("hide", [])
    hidden = lambda name: any(fnmatch.fnmatch(name, pat) for pat in hide)
    shown = lambda name: "Private repo" if hidden(name) else rename.get(name, name)
    lane_of = lambda lane: lanes_cfg.get(lane, lane) or ""

    # ---- activity by day ----
    series = lambda src: [src["daily"].get(d.isoformat(), 0) if src else 0 for d in days]
    commits_d, claude_d, codex_d = series(git), series(cl), series(cx)
    any_d = [a + b + c > 0 for a, b, c in zip(commits_d, claude_d, codex_d)]
    total_d = [a + b + c for a, b, c in zip(commits_d, claude_d, codex_d)]
    weekly = [sum(total_d[w:w + 7]) for w in range(0, len(days), 7)]
    monthly = lambda s: [sum(v for d, v in zip(days, s) if d.month == m) for m in range(1, 13)]
    hot_month = max(range(12), key=lambda m: monthly(total_d)[m])

    # ---- the clock ----
    commits = git["totals"]["commits"] or 1
    hourly_prompts = [(cl["hourly"][h] if cl else 0) + (cx["hourly"][h] if cx else 0) for h in range(24)]
    hourly_all = [git["hourly"][h] + hourly_prompts[h] for h in range(24)]
    weekday_all = [git["weekday"][i] + (cl["weekday"][i] if cl else 0) + (cx["weekday"][i] if cx else 0) for i in range(7)]
    night_share = round(sum(git["hourly"][:5]) / commits * 100)
    dawn_share = round(sum(git["hourly"][5:9]) / commits * 100)
    weekend_share = round(git.get("weekend_commits", sum(git["weekday"][5:])) / commits * 100)

    def chip(entry: dict | None) -> dict | None:
        if not entry:
            return None
        at = clock(entry["datetime"])
        private = hidden(entry["repo"])
        return {"repo": shown(entry["repo"]), "day": day_label(entry["datetime"]), "time": at.strftime("%H:%M"),
                "hour": at.hour, "subject": "A commit in a private repo" if private else entry["subject"]}

    # ---- languages: programming languages by lines added, minus code that was imported, not written ----
    suspects = git["extras"].get("imported_code_suspects") or []
    suspect_names = {s.get("name") if isinstance(s, dict) else s for s in suspects}
    imported = [r for r in git["repos"] if r["name"] in suspect_names or (r["commits"] <= 2 and r["additions"] > 100_000)]
    langs = dict(git["languages"]["programming_lines_added"])
    for r in imported:
        for k, v in r["languages"].items():
            if k in langs:
                langs[k] -= v
    langs = {k: v for k, v in langs.items() if v > 0}
    lang_repos = {k: sum(1 for r in git["repos"] if r["languages"].get(k, 0) > 200 and r not in imported) for k in langs}

    # ---- repos ----
    repos = [{"name": shown(r["name"]), "lane": lane_of(r.get("lane", "")), "commits": r["commits"],
              "active_days": r["active_days"], "language": r.get("top_language")}
             for r in sorted(git["repos"], key=lambda r: -r["commits"]) if not hidden(r["name"])][:12]

    out: dict = {
        "generated": datetime.now().isoformat(timespec="minutes"),
        "year": year,
        "totals": {"commits": git["totals"]["commits"], "repos": git["totals"]["repos_touched"],
                   "active_days": sum(any_d), "window_days": len(days)},
        "clock": {"peak_hour": max(range(24), key=lambda h: hourly_all[h]), "night_commits": sum(git["hourly"][:5]),
                  "night_prompts": sum(hourly_prompts[:5]), "night_share": night_share, "dawn_share": dawn_share,
                  "weekend_share": weekend_share, "top_weekday": WEEKDAYS[max(range(7), key=lambda i: weekday_all[i])]},
        "languages": {"count": len(langs),
                      "rows": [{"name": k, "lines": v, "repos": lang_repos[k]} for k, v in sorted(langs.items(), key=lambda kv: -kv[1])[:8]]},
        "repos": repos,
        "heat": {"weekly": weekly, "hot_month": MONTHS[hot_month], "streak_days": longest_run(any_d),
                 "gap_days": longest_run([not on for on in any_d]),
                 "busiest_week_commits": git["extras"].get("busiest_week", {}).get("commits", max(weekly, default=0))},
    }
    if cfg.get("name"):
        out["name"] = cfg["name"]
    if cfg.get("quote"):
        out["quote"] = cfg["quote"]
    if git.get("ai_coauthored", {}).get("commits"):
        out["totals"]["ai_coauthored"] = git["ai_coauthored"]["commits"]

    first = chip(git["extras"].get("first_non_merge_commit") or git.get("first_commit"))
    if first:
        out["first_commit"] = first
    latest = chip(git.get("latest_night"))
    if latest:
        out["clock"]["latest"] = latest

    big = git.get("biggest_day")
    if big and big["commits"] >= 10:
        top_repo, top_commits = max(big["commits_by_repo"].items(), key=lambda kv: kv[1])
        entry = {"day": day_label(big["date"]), "commits": big["commits"], "top_repo": shown(top_repo), "top_repo_commits": top_commits}
        hour = git["extras"].get("most_commits_in_one_hour")
        if hour and hour["hour"][:10] == big["date"]:
            entry["hour_commits"] = hour["commits"]
        session = (cl or {}).get("extras", {}).get("most_tool_calls_in_one_session")
        if session and session.get("date") == big["date"]:
            entry["session_tool_calls"] = session["tool_calls"]
        out["big_day"] = entry

    # ---- agents ----
    agents = []
    if cl and cl["totals"]["prompts"]:
        t = cl["totals"]
        active = sorted(d for d, v in cl["daily"].items() if v)
        agents.append({"id": "claude", "name": "Claude Code", "prompts": t["prompts"], "sessions": t["sessions"],
                       "hours": round(t["hours_active"]), "tool_calls": tool_total(t["tool_calls"]),
                       "first": day_label(active[0]), "last": day_label(active[-1]),
                       "streak": cl["longest_streak"]["days"], "monthly": monthly(claude_d)})
    if cx and cx["totals"]["prompts"]:
        t = cx["totals"]
        active = sorted(d for d, v in cx["daily"].items() if v)
        agents.append({"id": "codex", "name": "Codex", "prompts": t["prompts"], "sessions": t["sessions"],
                       "hours": round(t["hours_active"]), "tool_calls": tool_total(t["tool_calls"]),
                       "first": day_label(active[0]), "last": day_label(active[-1]),
                       "streak": cx["longest_streak"]["days"], "monthly": monthly(codex_d)})
    agents.sort(key=lambda a: -a["prompts"])

    if agents:
        models = []
        if cl:
            for mid, m in cl["tokens"]["by_model"].items():
                if mid.startswith("claude-"):
                    models.append({"name": model_name(mid), "tool": "Claude Code", "output": m["output"], "count": m["messages"],
                                   "count_label": "Replies", "cached": m.get("cache_read", 0)})
        if cx:
            turns = cx.get("models", {}).get("turns", {})
            for mid, m in cx["tokens"]["by_model"].items():
                if mid != "unknown":
                    models.append({"name": model_name(mid), "tool": "Codex", "output": m["output"], "count": turns.get(mid, 0),
                                   "count_label": "Turns", "cached": m.get("cached_input", 0)})
        models.sort(key=lambda m: -m["output"])
        total_output = sum(m["output"] for m in models) or 1
        for m in models:
            m["share"] = round(m["output"] / total_output * 100, 1)

        tools = [{"name": n.split("__")[-1] if n.startswith("mcp__") else n, "calls": c} for n, c in (cl["tools"]["top40"][:8] if cl else [])]
        if not tools and cx:
            parts = cx["totals"]["tool_calls"]
            tools = [{"name": k.title(), "calls": v} for k, v in parts.items() if k != "total"] if isinstance(parts, dict) else []

        openers: dict[str, int] = {}
        if cl:
            for w, c in cl["prompt_style"].get("opening_words_top20", []):
                openers[w] = openers.get(w, 0) + c
        if cx:
            for o in cx["prompt_style"].get("top_opening_words", []):
                openers[o["word"]] = openers.get(o["word"], 0) + o["count"]

        block: dict = {"list": agents, "models": models[:8], "tools": tools,
                       "openers": [list(o) for o in sorted(openers.items(), key=lambda kv: -kv[1])[:5]]}
        if cl:
            ps = cl["prompt_style"]
            block["manners"] = {"please": ps.get("contains_please", 0),
                                "thanks": ps.get("contains_thanks", 0) + ps.get("contains_thank_you", 0),
                                "interruptions": ps.get("interruptions", 0)}
        medians = [(a["prompts"], src["prompt_style"].get("median_words")) for a, src in
                   ((a, cl if a["id"] == "claude" else cx) for a in agents)]
        if medians and medians[0][1]:
            block["median_words"] = round(medians[0][1])
        if len(agents) == 2:
            # the month the agent you ended the year with took the lead for good
            last_month = lambda x: max((m for m in range(12) if x["monthly"][m]), default=0)
            a, b = sorted(agents, key=last_month, reverse=True)
            behind = [m for m in range(12) if b["monthly"][m] > a["monthly"][m]]
            ahead = [m for m in range(12) if behind and m > max(behind) and a["monthly"][m] > b["monthly"][m]]
            if ahead:
                block["switch_month"] = MONTHS[ahead[0]]
        out["agents"] = block
        out["totals"].update({"prompts": sum(a["prompts"] for a in agents), "tool_calls": sum(a["tool_calls"] for a in agents),
                              "agent_hours": sum(a["hours"] for a in agents)})

    # ---- GitHub ----
    if gh:
        yearly = {y: v["total"] if isinstance(v, dict) else v for y, v in gh["extras"].get("contribution_yearly_all_time", {}).items()}
        out["github"] = {"since": gh["account_created"][:4], "yearly": yearly,
                         "contributions": gh["totals"].get("calendar_contributions_window", 0),
                         "prs_merged": gh["totals"].get("prs_merged", 0), "repos_created": gh["totals"].get("repos_created", 0)}

    if isinstance(launches, list) and launches:
        out["launches"] = [{k: str(item.get(k, "")) for k in ("name", "tag", "label", "date", "fact")} for item in launches][:8]

    # ---- builder status: the trait that stands out most against a plain baseline ----
    scores = {
        "night": night_share / 20, "dawn": dawn_share / 18, "weekend": weekend_share / 40,
        "streak": out["heat"]["streak_days"] / 60,
        "agents": out["totals"].get("tool_calls", 0) / 250_000,
    }
    best = max(scores, key=lambda k: scores[k])
    status = cfg.get("status") if cfg.get("status") in STATUSES else (best if scores[best] >= 1 else "steady")
    out["status"] = {"id": status}

    dest = Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

    t = out["totals"]
    used = ", ".join(n for n, s in (("git", git), ("github", gh), ("claude", cl), ("codex", cx)) if s)
    print(f"wrote {dest}: {year}, sources {used}")
    print(f"  {t['commits']} commits, {t['repos']} repos, {t['active_days']} of {t['window_days']} days active, "
          f"{t.get('prompts', 0)} prompts, {t.get('tool_calls', 0)} tool calls")
    print(f"  status {status} (scores {', '.join(f'{k} {v:.2f}' for k, v in scores.items())}), "
          f"peak hour {out['clock']['peak_hour']}:00, {len(langs)} languages, {len(out.get('launches', []))} launches")
    if imported:
        print(f"  left out of the language table as imported code: {', '.join(shown(r['name']) for r in imported)}")
    if not cfg.get("name"):
        print('  tip: add {"name": "..."} to data/config.json for a personal greeting')


if __name__ == "__main__":
    main()
