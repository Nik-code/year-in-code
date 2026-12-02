#!/usr/bin/env python3
"""GitHub source for a year-in-code recap.

Reads one developer's GitHub activity for one calendar year through the already
authenticated `gh` CLI. Only GraphQL queries and GET calls are made; nothing is
ever created, changed or posted. It needs no packages beyond the standard library.

Reads (via the API): the contribution calendar, repositories the account owns or
belongs to, pull requests and issues it opened, the review count, and the commit
history (author, timestamp and line counts only) of the repositories it touched
during the year. No diffs, file contents or commit messages are collected.

Writes one JSON file (default data/github.json) with the keys id, available,
window, login, totals, daily, hourly, weekday, repos, languages_bytes, prs,
releases, tags, orgs, extras and notes. If `gh` is missing or not logged in,
it writes {"id": "github", "available": false, "reason": ...} and exits 0.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SOURCE_ID = "github"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
LOW_BUDGET = 100  # stop making calls when fewer GraphQL points than this remain
PR_CAP = 200

REPO_FIELDS = """nameWithOwner name owner{login} isPrivate isFork isArchived createdAt pushedAt
 stargazerCount forkCount primaryLanguage{name}
 languages(first:25,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}
 releases(first:30,orderBy:{field:CREATED_AT,direction:DESC}){nodes{name tagName publishedAt isPrerelease}}
 refs(refPrefix:"refs/tags/",first:30){nodes{name target{... on Commit{committedDate} ... on Tag{tagger{date}}}}}"""

PROFILE_Q = """query($login:String!){user(login:$login){id login createdAt
 organizations(first:50){nodes{login}}
 contributionsCollection{contributionYears}}}"""

CALENDAR_Q = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
 contributionsCollection(from:$from,to:$to){
 totalIssueContributions totalPullRequestContributions totalRepositoryContributions
 restrictedContributionsCount
 contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}
 pullRequestReviewContributions(first:1){totalCount}
 commitContributionsByRepository(maxRepositories:100){repository{nameWithOwner}}
 pullRequestContributionsByRepository(maxRepositories:100){repository{nameWithOwner}}
 issueContributionsByRepository(maxRepositories:100){repository{nameWithOwner}}
 pullRequestReviewContributionsByRepository(maxRepositories:100){repository{nameWithOwner}}
}}}"""

YEARLY_Q = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
 contributionsCollection(from:$from,to:$to){
 contributionCalendar{totalContributions} restrictedContributionsCount}}}"""

REPOS_Q = """query($login:String!,$after:String){user(login:$login){repositories(first:20,after:$after,
 affiliations:[OWNER,COLLABORATOR,ORGANIZATION_MEMBER],ownerAffiliations:[OWNER,COLLABORATOR,ORGANIZATION_MEMBER],
 orderBy:{field:CREATED_AT,direction:ASC}){pageInfo{hasNextPage endCursor} nodes{""" + REPO_FIELDS + """}}}}"""

REPO_Q = "query($o:String!,$n:String!){repository(owner:$o,name:$n){" + REPO_FIELDS + "}}"

PRS_Q = """query($login:String!,$after:String){user(login:$login){pullRequests(first:50,after:$after,
 orderBy:{field:CREATED_AT,direction:DESC}){pageInfo{hasNextPage endCursor}
 nodes{title state createdAt mergedAt additions deletions changedFiles repository{nameWithOwner isPrivate}}}}}"""

ISSUES_Q = """query($login:String!,$after:String){user(login:$login){issues(first:50,after:$after,
 orderBy:{field:CREATED_AT,direction:DESC}){pageInfo{hasNextPage endCursor}
 nodes{createdAt repository{nameWithOwner isPrivate}}}}}"""

HISTORY_Q = """query($owner:String!,$name:String!,$since:GitTimestamp!,$until:GitTimestamp!,$author:ID!,$after:String){
 repository(owner:$owner,name:$name){defaultBranchRef{target{... on Commit{
 history(first:100,since:$since,until:$until,author:{id:$author},after:$after){
 pageInfo{hasNextPage endCursor} nodes{authoredDate additions deletions}}}}}}}"""


# ---------------------------------------------------------------- gh access
def gh(args):
    return subprocess.run(["gh", *args], capture_output=True, text=True)


def gql(query, **variables):
    cmd = ["api", "graphql", "-f", f"query={query}"]
    for key, value in variables.items():
        if value is None:
            continue
        cmd += ["-F" if isinstance(value, (int, bool)) else "-f", f"{key}={value}"]
    proc = gh(cmd)
    if proc.returncode != 0 and not proc.stdout.strip():
        raise RuntimeError(proc.stderr.strip()[:300] or "gh api graphql failed")
    body = json.loads(proc.stdout)
    if body.get("errors") and not body.get("data"):
        raise RuntimeError(json.dumps(body["errors"])[:300])
    return body.get("data") or {}


def graphql_remaining():
    proc = gh(["api", "rate_limit", "--jq", ".resources.graphql | [.remaining, .reset] | @tsv"])
    try:
        remaining, reset = proc.stdout.split()
        return int(remaining), int(reset)
    except ValueError:
        return None, None


def paged(query, field, **variables):
    """Yield every page of a `user.<field>` connection."""
    after = None
    while True:
        conn = gql(query, after=after, **variables)["user"][field]
        yield conn["nodes"]
        if not conn["pageInfo"]["hasNextPage"]:
            return
        after = conn["pageInfo"]["endCursor"]


# ---------------------------------------------------------------- small helpers
def parse_ts(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def to_z(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def system_tz_name():
    name = os.environ.get("TZ", "")
    if name.startswith(":"):
        name = name[1:]
    if not name:
        try:
            link = os.path.realpath("/etc/localtime")
            name = link.split("zoneinfo/", 1)[1] if "zoneinfo/" in link else ""
        except OSError:
            name = ""
    try:
        ZoneInfo(name)
        return name
    except (ZoneInfoNotFoundError, ValueError):
        return "UTC"


def write_json(path, obj):
    text = json.dumps(obj, indent=2, ensure_ascii=False, default=str)
    text = text.translate({0x2014: ",", 0x2013: "-"})  # keep authored text free of long dashes
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")


def unavailable(path, reason):
    write_json(path, {"id": SOURCE_ID, "available": False, "reason": reason})
    print(f"github: skipped ({reason})")


def parse_args():
    ap = argparse.ArgumentParser(
        description="Summarise one developer's GitHub activity for a year, using the logged-in `gh` CLI "
                    "(read-only: GET and GraphQL queries only).")
    ap.add_argument("--year", type=int, default=date.today().year,
                    help="calendar year to summarise (default: the current year; ends today if not over)")
    ap.add_argument("--tz", default=system_tz_name(),
                    help="IANA time zone for day and hour buckets (default: this machine's zone)")
    ap.add_argument("--out", type=Path, default=Path("data") / f"{SOURCE_ID}.json",
                    help="output JSON path (default: data/github.json)")
    ap.add_argument("--login", help="GitHub login to read (default: the account `gh` is logged in as)")
    ap.add_argument("--no-private", action="store_true",
                    help="leave private repositories out of every list (they still count in totals)")
    ap.add_argument("--max-repos", type=int, default=60,
                    help="cap on repositories whose commit history is fetched (default: 60)")
    return ap.parse_args()


# ---------------------------------------------------------------- fetching
def fetch_calendar(login, start_z, end_z):
    cc = gql(CALENDAR_Q, login=login, **{"from": start_z, "to": end_z})["user"]["contributionsCollection"]
    days = {d["date"]: d["contributionCount"]
            for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]}
    return cc, days


def fetch_yearly(login, years):
    out = {}
    for y in sorted(years):
        cc = gql(YEARLY_Q, login=login, **{"from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"}
                 )["user"]["contributionsCollection"]
        out[str(y)] = {"total": cc["contributionCalendar"]["totalContributions"],
                       "restricted": cc["restrictedContributionsCount"]}
    return out


def fetch_repos(login):
    nodes = {}
    for page in paged(REPOS_Q, "repositories", login=login):
        for n in page:
            nodes[n["nameWithOwner"]] = n
    return nodes


def fetch_prs(login, start):
    prs = []
    for page in paged(PRS_Q, "pullRequests", login=login):
        prs += page
        if page and parse_ts(page[-1]["createdAt"]) < start - timedelta(days=365):
            break
    return prs


def fetch_issues(login, start):
    issues = []
    for page in paged(ISSUES_Q, "issues", login=login):
        issues += page
        if page and parse_ts(page[-1]["createdAt"]) < start:
            break
    return issues


def fetch_commits(full_name, user_id, start_z, end_z):
    owner, name = full_name.split("/")
    out, after = [], None
    while True:
        data = gql(HISTORY_Q, owner=owner, name=name, since=start_z, until=end_z, author=user_id, after=after)
        ref = (data.get("repository") or {}).get("defaultBranchRef")
        target = ref and ref["target"]
        if not target or "history" not in target:
            return out
        out += target["history"]["nodes"]
        if not target["history"]["pageInfo"]["hasNextPage"]:
            return out
        after = target["history"]["pageInfo"]["endCursor"]


# ---------------------------------------------------------------- derived series
def streaks(daily, first_day, last_day):
    """Longest run of consecutive active calendar days (earliest wins a tie)."""
    best = {"days": 0, "start": None, "end": None}
    run, run_start = 0, None
    day = first_day
    while day <= last_day + timedelta(days=1):
        if day <= last_day and daily.get(day.isoformat(), 0) > 0:
            if run == 0:
                run_start = day
            run += 1
        else:
            if run > best["days"]:
                best = {"days": run, "start": run_start.isoformat(),
                        "end": (day - timedelta(days=1)).isoformat()}
            run = 0
        day += timedelta(days=1)
    return best


def language_totals(repos):
    totals = Counter()
    for n in repos:
        for e in n["languages"]["edges"]:
            totals[e["node"]["name"]] += e["size"]
    return dict(totals.most_common())


def release_and_tag_rows(repos, in_window):
    releases, tags = [], []
    for n in repos:
        for r in n["releases"]["nodes"]:
            if r["publishedAt"] and in_window(parse_ts(r["publishedAt"])):
                releases.append({"repo": n["nameWithOwner"], "name": r["name"], "tag": r["tagName"],
                                 "published_at": r["publishedAt"], "prerelease": r["isPrerelease"]})
        for t in n["refs"]["nodes"]:
            target = t["target"] or {}
            when = target.get("committedDate") or (target.get("tagger") or {}).get("date")
            if when and in_window(parse_ts(when)):
                tags.append({"repo": n["nameWithOwner"], "tag": t["name"], "date": to_z(parse_ts(when))})
    return releases, tags


def pr_summary(p):
    return {"repo": p["repository"]["nameWithOwner"], "title": p["title"][:120], "additions": p["additions"],
            "deletions": p["deletions"], "changed_files": p["changedFiles"], "state": p["state"]}


def pr_row(p):
    return {"repo": p["repository"]["nameWithOwner"], "private": p["repository"]["isPrivate"],
            "title": p["title"][:120], "state": p["state"], "created_at": p["createdAt"],
            "merged_at": p["mergedAt"], "additions": p["additions"], "deletions": p["deletions"],
            "changed_files": p["changedFiles"]}


def pr_stats(prs, tz, show):
    by_month = Counter(MONTHS[parse_ts(p["createdAt"]).astimezone(tz).month - 1] for p in prs)
    minutes = sorted((parse_ts(p["mergedAt"]) - parse_ts(p["createdAt"])).total_seconds() / 60
                     for p in prs if p["mergedAt"])
    visible = [p for p in prs if show(p["repository"]["isPrivate"])]
    biggest = sorted(visible, key=lambda p: -(p["additions"] + p["deletions"]))
    return {
        "by_month": {m: by_month[m] for m in MONTHS if by_month[m]},
        "by_repo": dict(Counter(p["repository"]["nameWithOwner"] for p in visible).most_common()),
        "private_prs": sum(1 for p in prs if p["repository"]["isPrivate"]),
        "median_minutes_to_merge": round(minutes[len(minutes) // 2], 1) if minutes else None,
        "merged_within_10_minutes": sum(1 for t in minutes if t <= 10),
        "merged_same_day_share": round(sum(1 for t in minutes if t <= 1440) / len(minutes), 3) if minutes else None,
        "lines_added_in_prs": sum(p["additions"] for p in prs),
        "lines_deleted_in_prs": sum(p["deletions"] for p in prs),
        "top_10_biggest": [pr_summary(p) for p in biggest[:10]],
    }, (pr_summary(biggest[0]) if biggest else None)


# ---------------------------------------------------------------- main
def main():
    args = parse_args()
    out = args.out
    try:
        tz = ZoneInfo(args.tz)
    except (ZoneInfoNotFoundError, ValueError):
        sys.exit(f"unknown time zone: {args.tz}")
    if shutil.which("gh") is None:
        return unavailable(out, "the GitHub CLI (gh) is not installed")
    if gh(["auth", "status"]).returncode != 0:
        return unavailable(out, "the GitHub CLI is not logged in (run `gh auth login`)")

    remaining, reset = graphql_remaining()
    if remaining is not None and remaining < LOW_BUDGET:
        return unavailable(out, f"GitHub API rate limit nearly used up ({remaining} left); resets at epoch {reset}")

    today = datetime.now(tz).date()
    first_day, last_day = date(args.year, 1, 1), min(today, date(args.year, 12, 31))
    if last_day < first_day:
        sys.exit(f"year {args.year} has not started yet")
    win_start = datetime.combine(first_day, time(0, 0, 0), tz)
    win_end = datetime.combine(last_day, time(23, 59, 59), tz)
    start_z, end_z = to_z(win_start), to_z(win_end)

    def in_window(dt):
        return win_start <= dt <= win_end

    try:
        login = args.login or gh(["api", "user", "--jq", ".login"]).stdout.strip()
        profile = (gql(PROFILE_Q, login=login).get("user")) if login else None
        if not profile:
            return unavailable(out, "could not read the GitHub profile (unknown login or no access)")
        result = build(args, profile, tz, win_start, win_end, in_window, start_z, end_z, first_day, last_day)
    except (RuntimeError, json.JSONDecodeError) as exc:
        return unavailable(out, f"GitHub API error: {str(exc)[:200]}")
    write_json(out, result)
    print(f"github: wrote {out} ({result['totals']['commits']} commits, "
          f"{result['totals']['calendar_contributions_window']} calendar contributions)")


def build(args, profile, tz, win_start, win_end, in_window, start_z, end_z, first_day, last_day):
    login, user_id = profile["login"], profile["id"]
    show = (lambda private: not private) if args.no_private else (lambda private: True)
    notes = []
    created = parse_ts(profile["createdAt"])
    orgs = {o["login"] for o in profile["organizations"]["nodes"]}
    own_logins = {login} | orgs

    cc, cal_days = fetch_calendar(login, start_z, end_z)
    cal_total = cc["contributionCalendar"]["totalContributions"]
    yearly = fetch_yearly(login, profile["contributionsCollection"]["contributionYears"])
    repo_nodes = fetch_repos(login)

    contributed_names = {r["repository"]["nameWithOwner"] for k in (
        "commitContributionsByRepository", "pullRequestContributionsByRepository",
        "issueContributionsByRepository", "pullRequestReviewContributionsByRepository") for r in cc[k]}
    pr_issue_names = {r["repository"]["nameWithOwner"] for k in (
        "pullRequestContributionsByRepository", "issueContributionsByRepository") for r in cc[k]}

    prs_all = fetch_prs(login, win_start)
    prs = [p for p in prs_all if in_window(parse_ts(p["createdAt"]))]
    prs_merged = [p for p in prs_all if p["mergedAt"] and in_window(parse_ts(p["mergedAt"]))]
    issues = [i for i in fetch_issues(login, win_start) if in_window(parse_ts(i["createdAt"]))]

    # Repositories the account contributed to but does not own or belong to.
    external = sorted(contributed_names - set(repo_nodes))[:args.max_repos]
    for full in external:
        owner, name = full.split("/")
        node = gql(REPO_Q, o=owner, n=name).get("repository")
        if node:
            repo_nodes[full] = node

    def touched(n):
        pushed = n["pushedAt"] and parse_ts(n["pushedAt"]) >= win_start
        return bool(pushed) or parse_ts(n["createdAt"]) >= win_start or n["nameWithOwner"] in contributed_names

    candidates = sorted((n for n in repo_nodes.values() if touched(n)),
                        key=lambda n: n["pushedAt"] or "", reverse=True)
    if len(candidates) > args.max_repos:
        notes.append(f"Commit history was fetched for the {args.max_repos} most recently pushed of "
                     f"{len(candidates)} touched repositories (--max-repos); older ones count 0 commits.")
        candidates = candidates[:args.max_repos]

    commit_rows = []  # (repo full name, local datetime, commit node)
    partial = False
    for i, n in enumerate(candidates):
        if i % 10 == 0 and i:
            left, _ = graphql_remaining()
            if left is not None and left < LOW_BUDGET:
                partial = True
                notes.append("Stopped fetching commit history early: the GitHub API budget was nearly used up, "
                             "so commit-derived numbers are partial.")
                break
        for c in fetch_commits(n["nameWithOwner"], user_id, start_z, end_z):
            dt = parse_ts(c["authoredDate"]).astimezone(tz)
            if in_window(dt):
                commit_rows.append((n["nameWithOwner"], dt, c))

    hourly = [0] * 24
    for _, dt, _c in commit_rows:
        hourly[dt.hour] += 1

    daily, weekday = {}, [0] * 7
    day = first_day
    while day <= last_day:
        daily[day.isoformat()] = cal_days.get(day.isoformat(), 0)
        weekday[day.weekday()] += daily[day.isoformat()]
        day += timedelta(days=1)
    best_key = max(daily, key=daily.get)

    by_repo = defaultdict(list)
    for full, dt, c in commit_rows:
        by_repo[full].append((dt, c))

    repo_out, commits_by_owner, active_names = [], Counter(), set()
    for full, n in repo_nodes.items():
        mine = by_repo.get(full, [])
        created_in = in_window(parse_ts(n["createdAt"]))
        pushed_in = bool(n["pushedAt"]) and in_window(parse_ts(n["pushedAt"]))
        if not (mine or full in pr_issue_names or created_in or pushed_in):
            continue
        owner = n["owner"]["login"]
        active_names.add(full)
        if show(n["isPrivate"]):
            times = [dt for dt, _c in mine]
            repo_out.append({
                "name": n["name"], "owner": owner, "full_name": full, "private": n["isPrivate"],
                "fork": n["isFork"], "archived": n["isArchived"], "created_at": n["createdAt"],
                "pushed_at": n["pushedAt"], "primary_language": (n["primaryLanguage"] or {}).get("name"),
                "languages": {e["node"]["name"]: e["size"] for e in n["languages"]["edges"]},
                "stars": n["stargazerCount"], "forks": n["forkCount"], "commits": len(mine),
                "additions": sum(c["additions"] for _d, c in mine),
                "deletions": sum(c["deletions"] for _d, c in mine),
                "owned_or_org": owner in own_logins,
                "first_commit": min(times).isoformat() if times else None,
                "last_commit": max(times).isoformat() if times else None,
            })
            commits_by_owner[owner] += len(mine)
    repo_out.sort(key=lambda r: -r["commits"])

    owned = [n for n in repo_nodes.values() if n["owner"]["login"] in own_logins and not n["isFork"]]
    visible_owned = [n for n in owned if show(n["isPrivate"])]
    listed_owned = [n for n in visible_owned if n["nameWithOwner"] in active_names]
    mine_by_age = sorted((n for n in repo_nodes.values()
                          if n["owner"]["login"] == login and show(n["isPrivate"])), key=lambda n: n["createdAt"])
    new_in_year = sorted((n for n in owned if in_window(parse_ts(n["createdAt"]))), key=lambda n: n["createdAt"])
    new_visible = [n for n in new_in_year if show(n["isPrivate"])]
    first_ever = ({"name": mine_by_age[0]["name"], "created_at": mine_by_age[0]["createdAt"],
                   "private": mine_by_age[0]["isPrivate"]} if mine_by_age else None)
    first_in_year = ({"name": new_visible[0]["name"], "owner": new_visible[0]["owner"]["login"],
                      "created_at": new_visible[0]["createdAt"], "private": new_visible[0]["isPrivate"]}
                     if new_visible else None)

    contrib_repos = {full for full, rows in by_repo.items() if rows}
    contrib_repos |= {p["repository"]["nameWithOwner"] for p in prs}
    contrib_repos |= {i["repository"]["nameWithOwner"] for i in issues}

    releases, tags = release_and_tag_rows(visible_owned, in_window)

    by_month = defaultdict(lambda: {"calendar_contributions": 0, "commits": 0, "active_days": 0,
                                    "additions": 0, "deletions": 0})
    for k, v in daily.items():
        m = by_month[MONTHS[int(k[5:7]) - 1]]
        m["calendar_contributions"] += v
        m["active_days"] += 1 if v else 0
    for _full, dt, c in commit_rows:
        m = by_month[MONTHS[dt.month - 1]]
        m["commits"] += 1
        m["additions"] += c["additions"]
        m["deletions"] += c["deletions"]

    stats, biggest_pr = pr_stats(prs, tz, show)
    private_commits = sum(1 for full, _d, _c in commit_rows if repo_nodes[full]["isPrivate"])
    total_commits = len(commit_rows)
    touched_with_commits = [r for r in (repo_nodes[f] for f in by_repo if by_repo[f])]

    visible_owner_logins = {r["owner"] for r in repo_out}
    orgs_out = {o: {"commits": cnt, "kind": "personal" if o == login else "org" if o in orgs else "external"}
                for o, cnt in commits_by_owner.items() if o in visible_owner_logins and (cnt or o in own_logins)}

    notes += [
        f"Window is {first_day} to {last_day} in {args.tz}. Contribution-calendar day buckets are GitHub's own "
        "for that window; `hourly` is built from commit author timestamps converted to the same zone.",
        "`totals.commits` counts commits authored by this account on each repository's default branch "
        "within the window, public and private repositories the logged-in token can read. Commits on other "
        "branches, or made with an email not linked to the account, are not counted.",
        f"GitHub's own contribution total for the window is {cal_total}, of which "
        f"{cc['restrictedContributionsCount']} are restricted (private or organisation activity GitHub does "
        "not itemise). `daily` and `weekday` come from the calendar, so they sum to that figure, not to commits.",
        "Language bytes are current repository sizes (not change during the year) for non-fork repositories "
        "owned by the account or its organisations that had activity in the window.",
        f"`prs` lists up to {PR_CAP} of the most recent pull requests by creation date; `totals.prs_opened` "
        "and `extras.pr_stats` cover all of them.",
        "Line counts are summed from commit stats and include generated or vendored files if committed.",
        "The earliest repository visible to the token may be later than the account creation date: "
        "deleted or inaccessible repositories are not visible through the API.",
    ]
    if args.no_private:
        notes.append("--no-private: private repositories are left out of repos, prs, releases, tags, orgs, "
                     "languages and the biggest-PR fields; they still count in totals and in aggregate numbers.")
    if reviews_total(cc) == 0:
        notes.append("No pull request reviews were recorded for the window.")

    return {
        "id": SOURCE_ID,
        "available": True,
        "partial": partial,
        "window": {"start": first_day.isoformat(), "end": last_day.isoformat(), "tz": args.tz},
        "login": login,
        "account_created": created.date().isoformat(),
        "years_on_github": round((win_end - created).days / 365.25, 2),
        "totals": {
            "commits": total_commits,
            "prs_opened": len(prs),
            "prs_merged": len(prs_merged),
            "issues_opened": len(issues),
            "reviews": reviews_total(cc),
            "repos_contributed_to": len(contrib_repos),
            "repos_created": len(new_in_year),
            "stars_received_total": sum(n["stargazerCount"] for n in owned),
            "restricted_contributions": cc["restrictedContributionsCount"],
            "calendar_contributions_window": cal_total,
        },
        "daily": daily,
        "hourly": hourly,
        "weekday": weekday,
        "best_day": {"date": best_key, "count": daily[best_key]},
        "longest_streak": streaks(daily, first_day, last_day),
        "active_days": sum(1 for v in daily.values() if v > 0),
        "repos": repo_out,
        "languages_bytes": language_totals(listed_owned),
        "first_repo_ever": first_ever,
        "first_repo_in_year": first_in_year,
        "prs": [pr_row(p) for p in prs if show(p["repository"]["isPrivate"])][:PR_CAP],
        "releases": releases,
        "tags": tags,
        "orgs": orgs_out,
        "extras": {
            "contribution_yearly_all_time": yearly,
            "pr_stats": stats,
            "private_vs_public": {
                "private_commits": private_commits,
                "public_commits": total_commits - private_commits,
                "private_share": round(private_commits / total_commits, 4) if total_commits else None,
                "private_repos_touched": sum(1 for n in touched_with_commits if n["isPrivate"]),
                "public_repos_touched": sum(1 for n in touched_with_commits if not n["isPrivate"]),
                "calendar_restricted_share": round(cc["restrictedContributionsCount"] / cal_total, 4)
                if cal_total else None,
            },
            "month_by_month": {m: dict(by_month[m]) for m in MONTHS if m in by_month},
            "biggest_pr": biggest_pr,
        },
        "notes": notes,
    }


def reviews_total(cc):
    return cc["pullRequestReviewContributions"]["totalCount"]


if __name__ == "__main__":
    main()
