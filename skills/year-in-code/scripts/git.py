#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.9"
# ///
"""Git source: count one developer's commits across local repositories for a year.

Reads: the git history of every repository found under the given root folders, through
read-only commands only (`git log`, `git for-each-ref`, `git rev-parse`, `git worktree list`,
`git config --get`). Nothing is fetched, modified, committed or pushed.

Writes: one JSON file of aggregates (counts, line totals per language, dates, commit
subjects, repository names and root-relative paths). No file contents, diffs, absolute paths
or author email addresses are written.

Commits are matched on author email (and optionally author name), counted once per hash
across all repositories, and bucketed into days and hours in the chosen time zone.

Run:  uv run scripts/git.py --root ~/code --year 2025
"""
import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python 3.8 or older without the backport
    ZoneInfo = None

SOURCE_ID = "git"
MAX_REPO_DEPTH = 5  # repositories deeper than this below a root are not looked for
MAX_FILE_ADDS = 20000  # a single file adding more lines than this in one commit is ignored
IMPORT_MAX_COMMITS = 2  # imported_code_suspects: at most this many commits ...
IMPORT_MIN_ADDS = 100000  # ... and more added lines than this
NIGHT_COUNT_BEFORE_HOUR = 5  # night_commits: local hour below this
LATEST_NIGHT_BEFORE_HOUR = 6  # latest_night: the latest commit made before this local hour
SINCE_BUFFER_DAYS = 3  # git filters on commit date, so widen the git window and filter again
UNTIL_BUFFER_DAYS = 45  # (rebased commits keep their author date but get a later commit date)

# Folders never searched for repositories.
DISCOVERY_SKIP = {
    "node_modules", ".venv", "venv", "__pycache__", ".cache", "pods", "site-packages",
    ".trash", ".npm", ".cargo", ".rustup", ".gradle", ".m2", ".pnpm-store",
}

# ---------------------------------------------------------------- languages
EXT_LANG = {
    "ts": "TypeScript", "tsx": "TypeScript", "mts": "TypeScript", "cts": "TypeScript",
    "js": "JavaScript", "jsx": "JavaScript", "mjs": "JavaScript", "cjs": "JavaScript",
    "py": "Python", "pyi": "Python", "swift": "Swift", "rs": "Rust", "go": "Go",
    "java": "Java", "kt": "Kotlin", "kts": "Kotlin", "c": "C", "h": "C/C++ Header",
    "cc": "C++", "cpp": "C++", "cxx": "C++", "hpp": "C++", "hh": "C++", "m": "Objective-C",
    "mm": "Objective-C++", "cs": "C#", "rb": "Ruby", "php": "PHP", "lua": "Lua",
    "sh": "Shell", "bash": "Shell", "zsh": "Shell", "fish": "Shell", "ps1": "PowerShell",
    "sql": "SQL", "html": "HTML", "htm": "HTML", "css": "CSS", "scss": "SCSS", "sass": "SCSS",
    "less": "Less", "vue": "Vue", "svelte": "Svelte", "astro": "Astro", "dart": "Dart",
    "glsl": "GLSL", "wgsl": "WGSL", "frag": "GLSL", "vert": "GLSL", "metal": "Metal",
    "hlsl": "HLSL", "gd": "GDScript", "tscn": "Godot Scene", "r": "R", "jl": "Julia",
    "scala": "Scala", "ex": "Elixir", "exs": "Elixir", "erl": "Erlang", "hs": "Haskell",
    "ml": "OCaml", "clj": "Clojure", "zig": "Zig", "nim": "Nim", "pl": "Perl", "tcl": "Tcl",
    "ino": "Arduino", "v": "Verilog", "sv": "SystemVerilog", "vhd": "VHDL", "cmake": "CMake",
    "gradle": "Gradle", "mdx": "MDX", "jsonc": "JSON", "json": "JSON", "json5": "JSON",
    "yaml": "YAML", "yml": "YAML", "toml": "TOML", "ini": "INI", "cfg": "INI", "conf": "Config",
    "plist": "Plist", "xml": "XML", "xib": "XML", "storyboard": "XML", "md": "Markdown",
    "markdown": "Markdown", "rst": "reStructuredText", "tex": "TeX", "bib": "BibTeX",
    "prisma": "Prisma", "graphql": "GraphQL", "gql": "GraphQL", "proto": "Protocol Buffers",
    "tf": "Terraform", "nix": "Nix", "ipynb": "Jupyter Notebook", "applescript": "AppleScript",
    "pbxproj": "Xcode Project", "entitlements": "Plist", "strings": "Strings",
    "xcconfig": "Xcode Config", "bat": "Batch", "cmd": "Batch", "service": "Systemd",
}
NAME_LANG = {
    "dockerfile": "Dockerfile", "makefile": "Makefile", "cmakelists.txt": "CMake",
    "gemfile": "Ruby", "rakefile": "Ruby", "podfile": "Ruby", "justfile": "Justfile",
    "caddyfile": "Caddyfile", "procfile": "Config",
}
# Not "programming" languages: excluded from top_language and the programming totals.
NON_PROGRAMMING = {
    "Markdown", "JSON", "YAML", "TOML", "INI", "Config", "Plist", "XML", "reStructuredText",
    "Strings", "Xcode Project", "Xcode Config", "Jupyter Notebook", "BibTeX", "Godot Scene",
    "Systemd", "Protocol Buffers", "Prisma", "GraphQL", "Terraform", "Nix", "Caddyfile",
    "Dockerfile", "Makefile", "CMake", "Gradle", "Justfile", "Batch", "MDX", "TeX",
    "HTML", "CSS", "SCSS", "Less",
}
# Counted in additions and deletions but never as a language: assets and data dumps.
ASSET_EXT = {
    "svg", "png", "jpg", "jpeg", "gif", "webp", "ico", "icns", "pdf", "mp4", "mov", "webm", "glb",
    "gltf", "obj", "fbx", "bin", "wasm", "ttf", "otf", "woff", "woff2", "eot", "mp3", "wav", "ogg",
    "csv", "tsv", "jsonl", "ndjson", "parquet", "db", "sqlite", "txt", "log", "xlsx", "xls",
    "docx", "pptx", "zip", "gz", "tar", "tgz", "pyc", "dat", "npy", "pt", "safetensors", "onnx",
    "hdr", "exr", "ktx2", "usdz", "blend", "psd", "ai", "fig", "key", "numbers", "pages",
    "dds", "tga", "bmp", "tiff", "tif", "avif", "heic", "srt", "vtt", "ass", "atlas", "map",
}
LOCKFILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb", "uv.lock",
    "poetry.lock", "cargo.lock", "gemfile.lock", "composer.lock", "go.sum", "podfile.lock",
    "flake.lock", "pipfile.lock", "mix.lock", "pubspec.lock", "packages.lock.json",
    "package.resolved", "npm-shrinkwrap.json", "deno.lock", "shrinkwrap.yaml",
}
# Directories whose files are vendored, built or generated: excluded from every line count.
SKIP_DIRS = {
    "node_modules", "vendor", "vendors", "dist", "build", ".next", ".nuxt", ".svelte-kit", "out",
    "coverage", "__pycache__", ".venv", "venv", "third_party", "third-party", "thirdparty", "pods",
    ".git", "deriveddata", ".gradle", ".turbo", ".cache", "site-packages", ".parcel-cache",
    "bower_components", "generated", "__generated__", "_generated", ".output", "storybook-static",
    "target", ".expo", ".dart_tool", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "checkouts", "carthage", ".yarn", ".pnpm-store", "bundle", "dist-newstyle",
}
GENERATED_SUFFIXES = (
    ".min.js", ".min.css", ".map", ".snap", ".bundle.js", ".chunk.js", ".pb.go", "_pb2.py",
    "_pb2_grpc.py", ".pb.swift", ".g.dart", ".freezed.dart", ".generated.ts",
)


def classify(path):
    """Return (counted, language). counted False means the file is left out of every line stat."""
    parts = path.replace("\\", "/").split("/")
    low = parts[-1].lower()
    if any(p.lower() in SKIP_DIRS for p in parts[:-1]):
        return False, None
    if low in LOCKFILES or low.endswith(".lock"):
        return False, None
    if ".min." in low or ".generated." in low or ".gen." in low or low.endswith(GENERATED_SUFFIXES):
        return False, None
    if low in NAME_LANG:
        return True, NAME_LANG[low]
    if "." not in low:
        return True, None
    ext = low.rsplit(".", 1)[1]
    if ext in ASSET_EXT:
        return True, None
    return True, EXT_LANG.get(ext)  # None means an unmapped extension


# ------------------------------------------------------------------ commit text
PREFIX_WORDS = {"feat", "fix", "chore", "docs", "refactor", "test", "tests", "style", "perf",
                "build", "ci", "revert", "wip", "merge", "release", "init", "deploy"}
PREFIX_RE = re.compile(r"^\s*([A-Za-z]+)(\([^)]*\))?!?\s*:\s*\S")
WORD_RE = re.compile(r"[A-Za-z][A-Za-z\-']{2,}")
STOP = set("""a an the and or but of to in on at for with from by as is are was were be been it its
this that these those into onto over under up down out off not no yes so than then too very can will
just all any some more most also via per vs etc when while where which who what how why if else
we our us you your i my me they them their he she his her do does did done has have had having
use uses used using new now only own same other such get gets got set sets""".split())
AI_PATTERNS = [
    ("Claude", re.compile(r"claude|anthropic", re.I)),
    ("Codex", re.compile(r"codex|openai|chatgpt|gpt-", re.I)),
    ("Copilot", re.compile(r"copilot", re.I)),
    ("Cursor", re.compile(r"cursor", re.I)),
    ("Gemini", re.compile(r"gemini|google ai|jules", re.I)),
    ("Devin", re.compile(r"devin", re.I)),
    ("Aider", re.compile(r"aider", re.I)),
]
TRAILER_RE = re.compile(r"^\s*(co-authored-by:\s*(.+)|.*generated (?:with|by)\s*(.+))$", re.I | re.M)


def ai_tools(body):
    """Return [(tool, label)] for AI names found in Co-Authored-By or generated-with trailers."""
    found = []
    for m in TRAILER_RE.finditer(body):
        who = (m.group(2) or m.group(3) or "").strip()
        for tool, pattern in AI_PATTERNS:
            if pattern.search(who):
                label = re.sub(r"<[^>]*>", "", who).strip(" []()*")
                found.append((tool, label or tool))
                break
    return found


# ------------------------------------------------------------------------ git
def git(flag, args):
    """Run a read-only git command in a repository; never raises on git errors."""
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(["git", "-c", "log.showSignature=false", *flag, *args],
                          capture_output=True, text=True, errors="replace", env=env)


def is_excluded(path, root, patterns):
    """True when a glob matches the folder's absolute path, root-relative path or name."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        rel = path.as_posix()
    candidates = (path.as_posix(), rel, path.name)
    return any(fnmatch.fnmatch(c, p) for p in patterns for c in candidates)


def walk_for_repos(root, patterns):
    """Yield (dir, is_git_file) for every repository directory below root."""
    base = len(root.parts)
    home = Path.home()
    for dirpath, dirnames, filenames in os.walk(root):
        cur = Path(dirpath)
        if ".git" in dirnames:
            yield cur, False
        elif ".git" in filenames:
            yield cur, True
        depth = len(cur.parts) - base
        keep = []
        for name in dirnames:
            child = cur / name
            if name == ".git" or name.lower() in DISCOVERY_SKIP:
                continue
            if name == "Library" and cur == home:
                continue
            if is_excluded(child, root, patterns):
                continue
            keep.append(name)
        dirnames[:] = [] if depth >= MAX_REPO_DEPTH else keep


def discover(roots, patterns):
    """Return repository descriptors deduplicated by git common dir, plus a failure count.

    Linked worktrees and submodules share or nest history; two directories with the same common
    git dir are one repository. Folders with a .git directory are preferred over .git files.
    """
    found = []
    for root in roots:
        if is_excluded(root, root, patterns):
            continue
        for path, is_file in walk_for_repos(root, patterns):
            found.append((is_file, str(path), path, root))
    found.sort(key=lambda t: t[:2])
    seen, repos, unreadable = set(), [], 0
    for _, _, path, root in found:
        flag = ["-C", str(path)]
        r = git(flag, ["rev-parse", "--git-common-dir"])
        if r.returncode != 0:
            unreadable += 1
            continue
        common = (path / r.stdout.strip()).resolve()
        if common in seen:
            continue
        seen.add(common)
        rel = path.relative_to(root).as_posix()
        parts = [] if rel == "." else rel.split("/")
        repos.append({"path": path, "flag": flag, "root": root, "rel": rel,
                      "lane": parts[0] if len(parts) > 1 else ""})
    assign_names(repos)
    return repos, unreadable


def assign_names(repos):
    """Name a repo by its folder name; when that collides use its root-relative path."""
    levels = [lambda r: r["path"].name,
              lambda r: r["rel"],
              lambda r: f'{r["root"].name}/{r["rel"]}']
    counts = [Counter(f(r) for r in repos) for f in levels]
    for r in repos:
        for f, c in zip(levels, counts):
            if c[f(r)] == 1:
                r["name"] = f(r)
                break
        else:
            r["name"] = levels[-1](r)


def rev_args(flag):
    """Revisions to walk: every ref (not stash or notes) plus detached worktree heads."""
    heads = []
    wt = git(flag, ["worktree", "list", "--porcelain"])
    if wt.returncode == 0:
        for line in wt.stdout.splitlines():
            if line.startswith("HEAD "):
                h = line.split()[1]
                if set(h) != {"0"}:
                    heads.append(h)
    return ["--exclude=refs/stash", "--exclude=refs/notes/*", "--all", *heads]


LOG_FMT = "%x01%H%x02%at%x02%P%x02%an%x02%ae%x02%s%x02%B%x03"


def stream_log(flag, revs, author_args, since, until):
    """Yield (hash, ts, n_parents, name, email, subject, body, files) from a streaming git log."""
    args = [*flag, "log", *revs, "--no-color", "-z", "--numstat", "-M", "--no-ext-diff",
            "-i", "-F", f"--format={LOG_FMT}", f"--since={since}", f"--until={until}", *author_args]
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    proc = subprocess.Popen(["git", "-c", "log.showSignature=false", *args], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    buf = b""
    while True:
        chunk = proc.stdout.read(1 << 20)
        if not chunk:
            break
        *done, buf = (buf + chunk).split(b"\x01")
        for piece in done:
            rec = parse_record(piece)
            if rec:
                yield rec
    rec = parse_record(buf)
    if rec:
        yield rec
    proc.wait()


def parse_record(piece):
    """Parse one commit record (text after the leading \\x01) into a tuple, or None."""
    head, sep, rest = piece.decode("utf-8", "replace").partition("\x03")
    f = head.split("\x02")
    if not sep or len(f) < 7:
        return None
    toks = rest.split("\0")
    files, i = [], 0
    while i < len(toks):
        tok = toks[i].lstrip("\n")
        i += 1
        m = re.match(r"^(\d+|-)\t(\d+|-)\t(.*)$", tok, re.S)
        if not m:
            continue
        a, d, p = m.groups()
        if p == "":  # rename: the next two tokens are the old and new path
            if i + 1 >= len(toks):
                continue
            p = toks[i + 1]
            i += 2
        files.append((None if a == "-" else int(a), None if d == "-" else int(d), p))
    return f[0], int(f[1]), len(f[2].split()), f[3], f[4], f[5], "\x02".join(f[6:]), files


# ---------------------------------------------------------------- identity, time
def default_emails(repos):
    """Global git user.email plus every distinct repo-local user.email."""
    found = set()
    g = subprocess.run(["git", "config", "--global", "--get", "user.email"],
                       capture_output=True, text=True)
    if g.returncode == 0 and g.stdout.strip():
        found.add(g.stdout.strip().lower())
    for repo in repos:
        r = git(repo["flag"], ["config", "--local", "--get", "user.email"])
        if r.returncode == 0 and r.stdout.strip():
            found.add(r.stdout.strip().lower())
    return found


def system_tz_name():
    """Best-effort IANA name of the system zone, or None."""
    names = []
    if os.environ.get("TZ"):
        names.append(os.environ["TZ"].lstrip(":"))
    target = os.path.realpath("/etc/localtime")
    if "zoneinfo/" in target:
        names.append(target.split("zoneinfo/", 1)[1])
    try:
        names.append(Path("/etc/timezone").read_text().strip())
    except OSError:
        pass
    for name in names:
        try:
            ZoneInfo(name)
            return name
        except Exception:
            continue
    return None


def resolve_tz(name):
    """Return (tzinfo, label). Falls back to the system's fixed offset when no IANA zone is known."""
    if name:
        return ZoneInfo(name), name
    detected = system_tz_name() if ZoneInfo else None
    if detected:
        return ZoneInfo(detected), detected
    local = datetime.now().astimezone().tzinfo
    return local, datetime.now().astimezone().tzname() or "local"


def iso(dt):
    return dt.isoformat(timespec="seconds")


# --------------------------------------------------------------------- tags
def tags_in_window(flag, emails, names, start, end, tz):
    """Tags created by the developer inside the window (annotated: tagger date, else commit date)."""
    fmt = "%00".join(["%(refname:short)", "%(creatordate:unix)", "%(objecttype)",
                      "%(taggeremail)", "%(taggername)", "%(authoremail)", "%(authorname)"])
    r = git(flag, ["for-each-ref", "refs/tags", f"--format={fmt}"])
    out = []
    for line in r.stdout.splitlines():
        f = line.split("\0")
        if len(f) < 7 or not f[1].isdigit():
            continue
        email = (f[3] or f[5]).strip("<> ").lower()
        name = (f[4] or f[6]).strip().lower()
        when = datetime.fromtimestamp(int(f[1]), tz)
        if (email in emails or name in names) and start <= when <= end:
            out.append({"tag": f[0], "date": iso(when),
                        "kind": "annotated" if f[2] == "tag" else "lightweight"})
    return sorted(out, key=lambda t: t["date"])


# ---------------------------------------------------------------- aggregation
class Agg:
    """Running totals for a set of commits (all, one lane, one repo)."""

    def __init__(self):
        self.commits = self.additions = self.deletions = self.files = self.merges = 0
        self.days, self.repos, self.langs = set(), set(), Counter()
        self.first = self.last = None

    def add(self, c):
        self.commits += 1
        self.additions += c["adds"]
        self.deletions += c["dels"]
        self.files += c["nfiles"]
        self.merges += 1 if c["merge"] else 0
        self.days.add(c["dt"].date())
        self.repos.add(c["repo"])
        self.langs.update(c["langs"])
        if self.first is None or c["ts"] < self.first["ts"]:
            self.first = c
        if self.last is None or c["ts"] > self.last["ts"]:
            self.last = c

    def totals(self):
        return {"commits": self.commits, "additions": self.additions, "deletions": self.deletions,
                "files_changed": self.files, "active_days": len(self.days),
                "repos_touched": len(self.repos), "merge_commits": self.merges}


def sorted_counter(counter):
    return dict(sorted(counter.items(), key=lambda kv: -kv[1]))


def top_programming(counter):
    for lang, n in sorted(counter.items(), key=lambda kv: -kv[1]):
        if lang not in NON_PROGRAMMING and n > 0:
            return lang
    return None


def longest_runs(active_days):
    """Longest streak of consecutive active days and longest gap between active days."""
    streak = {"days": 0, "start": None, "end": None}
    gap = {"days": 0, "start": None, "end": None}
    if not active_days:
        return streak, gap
    run_start = prev = active_days[0]
    for d in active_days[1:] + [None]:
        if d is not None and (d - prev).days == 1:
            prev = d
            continue
        length = (prev - run_start).days + 1
        if length > streak["days"]:
            streak = {"days": length, "start": run_start.isoformat(), "end": prev.isoformat()}
        if d is not None:
            gap_days = (d - prev).days - 1
            if gap_days > gap["days"]:
                gap = {"days": gap_days, "start": (prev + timedelta(days=1)).isoformat(),
                       "end": (d - timedelta(days=1)).isoformat()}
            run_start = prev = d
    return streak, gap


def collect_commits(repos, emails, names, start, end, tz):
    """Walk every repo's log and return deduplicated matching commits plus counters."""
    since = (start - timedelta(days=SINCE_BUFFER_DAYS)).date().isoformat()
    until = (end + timedelta(days=UNTIL_BUFFER_DAYS)).date().isoformat()
    author_args = [f"--author={e}" for e in sorted(emails)] + [f"--author={n}" for n in sorted(names)]
    seen, commits = set(), []
    stats = {"dup": 0, "unmapped": Counter(), "file_edits": Counter(),
             "matched_emails": set(), "matched_names": set(), "raw_adds": 0, "raw_dels": 0}
    for i, repo in enumerate(repos):
        repo["id"] = i
        r = git(repo["flag"], ["log", "--exclude=refs/stash", "--exclude=refs/notes/*", "--all",
                               "--max-parents=0", "--format=%at"])
        roots = [int(x) for x in r.stdout.split() if x.isdigit()]
        repo["root_ts"] = min(roots) if roots else None
        recs = stream_log(repo["flag"], rev_args(repo["flag"]), author_args, since, until)
        for h, ts, n_parents, an, ae, subject, body, files in recs:
            by_email = ae.lower() in emails
            if not by_email and an.lower() not in names:
                continue
            dt = datetime.fromtimestamp(ts, tz)
            if not start <= dt <= end:
                continue
            if h in seen:
                stats["dup"] += 1
                continue
            seen.add(h)
            (stats["matched_emails"] if by_email else stats["matched_names"]).add(
                ae.lower() if by_email else an.lower())
            commits.append(build_commit(repo, ts, dt, n_parents, subject, body, files, stats))
    return commits, stats


def build_commit(repo, ts, dt, n_parents, subject, body, files, stats):
    adds = dels = nfiles = 0
    langs = Counter()
    for a, d, path in files:
        if a is None:  # binary file
            continue
        stats["raw_adds"] += a
        stats["raw_dels"] += d
        counted, lang = classify(path)
        if not counted or a > MAX_FILE_ADDS:
            continue
        adds += a
        dels += d
        nfiles += 1
        if n_parents <= 1:
            stats["file_edits"][(repo["id"], path)] += 1
        if lang:
            langs[lang] += a
        elif a:
            base = path.rsplit("/", 1)[-1]
            stats["unmapped"][base.rsplit(".", 1)[-1].lower() if "." in base else "(none)"] += a
    return {"ts": ts, "dt": dt, "merge": n_parents > 1, "subject": subject.strip(),
            "adds": adds, "dels": dels, "nfiles": nfiles, "langs": langs,
            "repo": repo["id"], "ai": ai_tools(body)}


def build_output(repos, commits, stats, notes, tags, start, end, tz_label):
    by_id = {r["id"]: r for r in repos}

    def rname(c):
        return by_id[c["repo"]]["name"]

    def cinfo(c):
        return {"repo": rname(c), "datetime": iso(c["dt"]), "subject": c["subject"]}

    def bc(c):
        return {"repo": rname(c), "date": iso(c["dt"]), "subject": c["subject"],
                "additions": c["adds"], "deletions": c["dels"]}

    def prog_adds(c):
        return sum(v for k, v in c["langs"].items() if k not in NON_PROGRAMMING)

    total, lanes, per_repo = Agg(), defaultdict(Agg), defaultdict(Agg)
    monthly = defaultdict(lambda: {"commits": 0, "additions": 0, "deletions": 0, "repos": set()})
    daily, day_repos, day_adds = Counter(), defaultdict(set), Counter()
    hourly, weekday = [0] * 24, [0] * 7
    hour_slot, week_c, week_adds = Counter(), Counter(), Counter()
    prefix_c, word_c, subj_lens = Counter(), Counter(), []
    ai_total, ai_tool, ai_model, ai_by_repo = 0, Counter(), Counter(), Counter()
    night = weekend = 0
    all_langs, latest_night = Counter(), None

    for c in commits:
        dt, d = c["dt"], c["dt"].date()
        total.add(c)
        lanes[by_id[c["repo"]]["lane"]].add(c)
        per_repo[c["repo"]].add(c)
        all_langs.update(c["langs"])
        m = monthly[d.strftime("%Y-%m")]
        m["commits"] += 1
        m["additions"] += c["adds"]
        m["deletions"] += c["dels"]
        m["repos"].add(c["repo"])
        daily[d.isoformat()] += 1
        day_repos[d].add(c["repo"])
        day_adds[d] += c["adds"]
        hourly[dt.hour] += 1
        weekday[dt.weekday()] += 1
        hour_slot[dt.strftime("%Y-%m-%d %H:00")] += 1
        week = d.isocalendar()[:2]
        week_c[week] += 1
        week_adds[week] += c["adds"]
        night += dt.hour < NIGHT_COUNT_BEFORE_HOUR
        weekend += dt.weekday() >= 5
        if not c["merge"]:  # merge subjects are auto-generated text
            pm = PREFIX_RE.match(c["subject"])
            pre = pm.group(1).lower() if pm and pm.group(1).lower() in PREFIX_WORDS else None
            prefix_c[pre or "(none)"] += 1
            for w in WORD_RE.findall(c["subject"].lower()):
                w = w.strip("-'")
                if len(w) >= 3 and w not in STOP and w not in PREFIX_WORDS:
                    word_c[w] += 1
            subj_lens.append(len(c["subject"]))
        if c["ai"]:
            ai_total += 1
            ai_by_repo[rname(c)] += 1
            ai_tool.update({t for t, _ in c["ai"]})
            ai_model.update({label for _, label in c["ai"]})
        if dt.hour < LATEST_NIGHT_BEFORE_HOUR:
            key = dt.hour * 60 + dt.minute
            if latest_night is None or key > latest_night[0]:
                latest_night = (key, c)

    active_days = sorted(total.days)
    streak, gap = longest_runs(active_days)
    window_days = (end.date() - start.date()).days + 1
    nonmerge = [c for c in commits if not c["merge"]]
    big = sorted(nonmerge, key=lambda c: -c["adds"])[:5]

    repos_out = []
    for rid, agg in per_repo.items():
        repo = by_id[rid]
        root_dt = datetime.fromtimestamp(repo["root_ts"], start.tzinfo) if repo["root_ts"] else None
        repos_out.append({
            "name": repo["name"], "path": repo["rel"], "lane": repo["lane"],
            "commits": agg.commits, "additions": agg.additions, "deletions": agg.deletions,
            "files_changed": agg.files, "merge_commits": agg.merges,
            "first_commit": iso(agg.first["dt"]), "last_commit": iso(agg.last["dt"]),
            "active_days": len(agg.days),
            "first_commit_ever": iso(root_dt) if root_dt else None,
            "created_in_year": bool(root_dt and start <= root_dt <= end),
            "top_language": top_programming(agg.langs),
            "languages": sorted_counter(agg.langs),
        })
    repos_out.sort(key=lambda r: -r["commits"])

    lanes_out = {}
    for lane, agg in lanes.items():
        o = agg.totals()
        o["languages_top"] = dict(list(sorted_counter(agg.langs).items())[:8])
        o["top_language"] = top_programming(agg.langs)
        lanes_out[lane] = o

    biggest_day = most_repos = None
    if daily:
        day, n = max(daily.items(), key=lambda kv: (kv[1], day_adds[date.fromisoformat(kv[0])]))
        dd = date.fromisoformat(day)
        biggest_day = {
            "date": day, "commits": n, "repos": len(day_repos[dd]), "additions": day_adds[dd],
            "repo_names": sorted(by_id[i]["name"] for i in day_repos[dd]),
            "commits_by_repo": dict(Counter(rname(c) for c in commits if c["dt"].date() == dd).most_common())}
        md, ids = max(day_repos.items(), key=lambda kv: (len(kv[1]), daily[kv[0].isoformat()]))
        most_repos = {"date": md.isoformat(), "repos": len(ids), "commits": daily[md.isoformat()],
                      "repo_names": sorted(by_id[i]["name"] for i in ids)}

    daily_full, d = {}, start.date()
    while d <= end.date():
        daily_full[d.isoformat()] = daily.get(d.isoformat(), 0)
        d += timedelta(days=1)

    best_hour = hour_slot.most_common(1)[0] if hour_slot else None
    best_week = max(week_c.items(), key=lambda kv: (kv[1], week_adds[kv[0]])) if week_c else None
    top_file = stats["file_edits"].most_common(1)[0] if stats["file_edits"] else None
    churn = sorted(((a.additions + a.deletions, by_id[i]["name"], a.additions, a.deletions)
                    for i, a in per_repo.items()), reverse=True)
    titled = [c for c in nonmerge if c["subject"]]
    shortest = min(titled, key=lambda c: len(c["subject"])) if titled else None
    longest = max(titled, key=lambda c: len(c["subject"])) if titled else None
    created = [r["name"] for r in repos_out if r["created_in_year"]]
    suspects = sorted(
        ({"name": by_id[i]["name"], "commits": a.commits, "additions": a.additions}
         for i, a in per_repo.items()
         if a.commits <= IMPORT_MAX_COMMITS and a.additions > IMPORT_MIN_ADDS),
        key=lambda s: -s["additions"])
    first_nm = next((c for c in commits if not c["merge"]), None)
    last_nm = next((c for c in reversed(commits) if not c["merge"]), None)

    return {
        "id": SOURCE_ID,
        "available": True,
        "window": {"start": iso(start), "end": iso(end), "tz": tz_label, "days": window_days},
        "totals": total.totals(),
        "daily": daily_full,
        "hourly": hourly,
        "weekday": weekday,
        "repos": repos_out,
        "lanes": lanes_out,
        "languages": {
            "lines_added": sorted_counter(all_langs),
            "distinct_count": len(all_langs),
            "programming_lines_added": sorted_counter(
                {k: v for k, v in all_langs.items() if k not in NON_PROGRAMMING}),
            "distinct_programming_languages": len([k for k in all_langs if k not in NON_PROGRAMMING]),
            "top_language": top_programming(all_langs),
        },
        "first_commit": cinfo(commits[0]) if commits else None,
        "last_commit": cinfo(commits[-1]) if commits else None,
        "biggest_day": biggest_day,
        "biggest_commit": bc(big[0]) if big else None,
        "longest_streak": streak,
        "longest_gap": gap,
        "latest_night": cinfo(latest_night[1]) if latest_night else None,
        "night_commits": night,
        "weekend_commits": weekend,
        "subjects": {
            "prefixes": dict(prefix_c.most_common()),
            "top_words": [{"word": w, "count": n} for w, n in word_c.most_common(30)],
            "avg_length": round(sum(subj_lens) / len(subj_lens), 1) if subj_lens else None,
            "shortest": {"subject": shortest["subject"], "length": len(shortest["subject"]),
                         "repo": rname(shortest)} if shortest else None,
            "longest": {"subject": longest["subject"], "length": len(longest["subject"]),
                        "repo": rname(longest)} if longest else None,
        },
        "ai_coauthored": {
            "commits": ai_total,
            "share_of_commits": round(ai_total / len(commits), 4) if commits else None,
            "by_tool": dict(ai_tool.most_common()),
            "by_model_label": dict(ai_model.most_common()),
            "by_repo": dict(ai_by_repo.most_common()),
        },
        "monthly": {k: {"commits": v["commits"], "additions": v["additions"],
                        "deletions": v["deletions"], "repos": len(v["repos"])}
                    for k, v in sorted(monthly.items())},
        "tags": tags,
        "extras": {
            "most_commits_in_one_hour": {"hour": best_hour[0], "commits": best_hour[1]} if best_hour else None,
            "highest_churn_repo": {"repo": churn[0][1], "additions": churn[0][2],
                                   "deletions": churn[0][3], "churn": churn[0][0]} if churn else None,
            "busiest_week": {"iso_week": f"{best_week[0][0]}-W{best_week[0][1]:02d}",
                             "commits": best_week[1],
                             "additions": week_adds[best_week[0]]} if best_week else None,
            "most_edited_file": {"repo": by_id[top_file[0][0]]["name"], "path": top_file[0][1],
                                 "commits_touching": top_file[1]} if top_file else None,
            "most_repos_in_one_day": most_repos,
            "top_5_biggest_commits": [bc(c) for c in big],
            "first_non_merge_commit": cinfo(first_nm) if first_nm else None,
            "last_non_merge_commit": cinfo(last_nm) if last_nm else None,
            "non_merge_commits": len(nonmerge),
            "top_5_commit_days": [{"date": k, "commits": v} for k, v in daily.most_common(5)],
            "top_3_commits_by_programming_lines": [
                {**bc(c), "programming_additions": prog_adds(c)}
                for c in sorted(nonmerge, key=lambda c: -prog_adds(c))[:3]],
            "repos_created_in_year": created,
            "repos_created_in_year_count": len(created),
            "imported_code_suspects": suspects,
            "days_without_commits_in_window": window_days - len(active_days),
            "avg_commits_per_active_day": round(len(commits) / len(active_days), 2) if active_days else None,
            "raw_totals": {"additions": stats["raw_adds"], "deletions": stats["raw_dels"]},
            "unmapped_extensions_top": dict(stats["unmapped"].most_common(15)),
            "commits_by_lane_share": {k: round(v.commits / len(commits), 4)
                                      for k, v in lanes.items()} if commits else {},
        },
        "notes": notes,
    }


def make_notes(n_repos, unreadable, stats, n_emails, n_names, year):
    ident = f"{n_emails} author email{'s' if n_emails != 1 else ''} matched"
    if n_names:
        ident += f" and {n_names} author name{'s' if n_names != 1 else ''} matched"
    return [
        f"Scanned {n_repos} distinct git repositories (deduplicated by common git dir, so linked "
        f"worktrees add nothing extra); {unreadable} directories with a .git entry could not be read.",
        f"Identities: {ident}. Commits are matched on author email, or on author name when --name is "
        "given, and are counted once per commit hash across all repositories "
        f"({stats['dup']} repeats dropped).",
        f"Dates use the author date in the chosen time zone for {year}. All branches, remote-tracking "
        "refs, tags and detached worktree heads are walked; stashes and notes refs are not.",
        "additions, deletions, files_changed and language lines exclude lockfiles, minified and generated "
        "files, vendored or build directories, binary files and any file adding more than "
        f"{MAX_FILE_ADDS:,} lines in one commit. extras.raw_totals holds the unfiltered line counts. "
        "files_changed counts file touches per commit. Merge commits carry no line stats.",
        "languages include markup and config (Markdown, JSON, YAML, HTML, CSS and so on); top_language "
        "and the programming totals use programming languages only. Images, data dumps and unmapped "
        "extensions are not languages.",
        "ai_coauthored counts only commits whose message carries a Co-Authored-By or generated-with "
        "trailer naming an AI tool; AI-assisted commits without a trailer are not detected. Subject "
        "stats skip merge commits.",
        f"extras.imported_code_suspects lists repos with {IMPORT_MAX_COMMITS} or fewer commits but more than "
        f"{IMPORT_MIN_ADDS:,} added lines, likely code brought in wholesale; leave them out of language totals.",
        "tags are tags created in the window by a matching identity (tagger date for annotated tags, commit "
        "date for lightweight ones). GitHub Releases are not checked.",
    ]


# ------------------------------------------------------------------------ main
def parse_args():
    p = argparse.ArgumentParser(
        description="Count one developer's git commits across local repositories for a year and "
                    "write aggregates (no file contents, no absolute paths, no email addresses) "
                    "to a JSON file. Read-only: nothing is fetched, committed or pushed.")
    p.add_argument("--root", action="append", metavar="PATH",
                   help="folder to search for repositories (.git folders and worktrees), up to "
                        f"{MAX_REPO_DEPTH} levels deep. Repeatable. Default: the current directory.")
    p.add_argument("--email", action="append", metavar="ADDR",
                   help="author email that counts as you. Repeatable. Default when none is given: "
                        "your global git user.email plus every distinct repo-local user.email.")
    p.add_argument("--name", action="append", metavar="NAME",
                   help="optional exact author name that also counts as you. Repeatable.")
    p.add_argument("--exclude", action="append", metavar="GLOB", default=[],
                   help="skip folders matching this glob (against the folder's full path, its path "
                        "below the root, or its name), for example '*/backups/*' or 'forks'. Repeatable.")
    p.add_argument("--year", type=int, default=datetime.now().year,
                   help="calendar year to count (default: the current year). The window runs from "
                        "1 January to 31 December, or to today if the year is not over.")
    p.add_argument("--tz", metavar="IANA", default=None,
                   help="IANA time zone for day and hour buckets, e.g. Europe/Berlin "
                        "(default: the system's local zone).")
    p.add_argument("--out", default="data/git.json", metavar="PATH",
                   help="output JSON path (default: data/git.json); parent folders are created.")
    return p.parse_args()


def write(path, data):
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def unavailable(out, reason):
    write(out, {"id": SOURCE_ID, "available": False, "reason": reason})
    print(f"git: unavailable ({reason})")
    sys.exit(0)


def main():
    args = parse_args()
    if shutil.which("git") is None:
        unavailable(args.out, "git is not installed or not on PATH")
    try:
        tz, tz_label = resolve_tz(args.tz)
    except Exception:
        sys.exit(f"git: unknown time zone {args.tz!r}")
    now = datetime.now(tz)
    if args.year > now.year:
        sys.exit("git: --year is in the future")
    start = datetime(args.year, 1, 1, tzinfo=tz)
    end = min(datetime(args.year, 12, 31, 23, 59, 59, tzinfo=tz),
              now.replace(hour=23, minute=59, second=59, microsecond=0))

    roots = [Path(r).expanduser().resolve() for r in (args.root or ["."])]
    roots = [r for r in roots if r.is_dir()]
    patterns = [os.path.expanduser(p).rstrip("/") for p in args.exclude]
    repos, unreadable = discover(roots, patterns)
    if not repos:
        unavailable(args.out, "no git repositories found under the given roots")

    emails = {e.strip().lower() for e in args.email or [] if e.strip()}
    if not emails:
        emails = default_emails(repos)
    names = {n.strip().lower() for n in args.name or [] if n.strip()}
    if not emails and not names:
        unavailable(args.out, "no author identity: pass --email or set git config user.email")

    commits, stats = collect_commits(repos, emails, names, start, end, tz)
    commits.sort(key=lambda c: c["ts"])
    tags = {}
    for repo in repos:
        found = tags_in_window(repo["flag"], emails, names, start, end, tz)
        if found:
            tags[repo["name"]] = found
    notes = make_notes(len(repos), unreadable, stats, len(stats["matched_emails"]),
                       len(stats["matched_names"]), args.year)
    write(args.out, build_output(repos, commits, stats, notes, tags, start, end, tz_label))
    print(f"git: wrote {args.out} ({len(commits)} commits in {len(repos)} repositories)")


if __name__ == "__main__":
    main()
