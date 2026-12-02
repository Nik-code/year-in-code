#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["zstandard>=0.22", "tzdata"]
# ///
"""Aggregate a year of OpenAI Codex usage into one JSON file of statistics.

Reads (read-only): the Codex data folder, `~/.codex` by default.
  - sessions/**/rollout-*.jsonl[.zst] and archived_sessions/rollout-*.jsonl[.zst]
    (one JSON event per line, newer files are zstd-compressed)
  - external_agent_session_imports.json (only the ids of transcripts imported from other tools)
Nothing else is opened: credentials, databases and attachments are never touched.

Writes: one JSON file (default `data/codex.json`) with aggregates only: counts, tokens,
per-day / per-hour / per-weekday activity, projects, tool and shell usage, prompt-length
statistics. No prompt text, file contents or diffs are stored.

zstd support: uses Python's built-in module (3.14+), the `zstandard` package (installed
automatically by `uv run`), or the `zstd` command-line tool, in that order. If none is
available, compressed files are skipped and the count is reported in `notes`.

If Codex data is not found, writes {"id": "codex", "available": false, ...} and exits 0.
"""
import argparse
import collections
import contextlib
import datetime as dt
import io
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    from compression import zstd as stdlib_zstd
except ImportError:
    stdlib_zstd = None
try:
    import zstandard
except ImportError:
    zstandard = None

HOME = str(Path.home())
GAP_MIN = 10  # gaps longer than this many minutes are not counted as active time
CHAT_DIR = os.path.join(HOME, "Documents", "Codex")  # Codex app "no project" chats live here
CHAT_PROJECT = os.path.join(HOME, "Documents", "Codex (no-project chats)")


# ---------------------------------------------------------------- command line and time
def system_tz_name():
    """Best-effort IANA name of the system time zone (TZ variable, then /etc/localtime)."""
    name = os.environ.get("TZ", "").lstrip(":")
    if not name:
        try:
            target = os.path.realpath("/etc/localtime")
            name = target.split("zoneinfo/", 1)[1] if "zoneinfo/" in target else ""
        except OSError:
            name = ""
    return name or "UTC"


def parse_args():
    p = argparse.ArgumentParser(
        description="Aggregate a year of OpenAI Codex session history into statistics (no prompt text).")
    p.add_argument("--year", type=int, default=dt.date.today().year,
                   help="calendar year to report (default: the current year)")
    p.add_argument("--tz", default=system_tz_name(),
                   help="IANA time zone for day and hour buckets, e.g. Europe/Berlin (default: system zone)")
    p.add_argument("--out", default=os.path.join("data", "codex.json"),
                   help="output JSON path (default: data/codex.json)")
    p.add_argument("--codex-dir", default=os.path.join(HOME, ".codex"),
                   help="Codex data folder (default: ~/.codex)")
    p.add_argument("--redact-projects", action="store_true",
                   help="replace project paths with project-1, project-2, ... ordered by prompts")
    return p.parse_args()


class Clock:
    """Turns UTC 'YYYY-MM-DDTHH:MM' prefixes into (epoch_minute, local_day, local_hour, weekday)."""

    def __init__(self, tz):
        self.tz = tz
        self.cache = {}

    def minute(self, prefix):
        r = self.cache.get(prefix)
        if r is None:
            t = dt.datetime.strptime(prefix, "%Y-%m-%dT%H:%M").replace(tzinfo=dt.timezone.utc)
            loc = t.astimezone(self.tz)
            r = (int(t.timestamp() // 60), loc.strftime("%Y-%m-%d"), loc.hour, loc.weekday())
            self.cache[prefix] = r
        return r


def parse_iso(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def active_minutes(minutes):
    """Sum of gaps <= GAP_MIN between consecutive active minutes."""
    prev, tot = None, 0
    for m in sorted(minutes):
        if prev is not None and m - prev <= GAP_MIN:
            tot += m - prev
        prev = m
    return tot


# ---------------------------------------------------------------- prompt text helpers
STOP = set("""a about above after again against all also am an and any are as at be because been before being below
between both but by can could did do does doing don down during each few for from further had has have having he her
here hers him his how i if in into is it its just me more most my no nor not now of off on once only or other our
out over own same she should so some such than that the their them then there these they this those through to too
under until up us very was we were what when where which while who whom why will with would you your yours yourself
please also thanks thank okay ok yeah yes like get got make want need let lets can't cant won't wont isn't doesn't
dont didn't dont im ive ill id thats theres whats one two see look going go use using used still really actually
maybe something anything everything think thing things way well right now new""".split())
OPENERS_OK = {"hey", "hi", "hello", "ok", "okay", "yes", "no", "yeah", "please", "can", "could", "also", "and", "so",
              "now", "lets", "let", "what", "why", "how", "when", "where", "who", "i", "we", "the", "this", "that",
              "it", "if", "but", "just", "continue", "go", "do", "make", "fix", "add", "check", "run", "build",
              "create", "write", "update", "implement", "read", "use", "show", "test", "deploy", "start", "yo"}
TECH_OK = set("""repo repos config app apps api apis ui ux bug bugs deploy deployed deployment frontend backend database
website login setup codebase docs prod dev json css html url urls mac git commit commits build test tests script
scripts agent agents prompt prompts dashboard endpoint plugin workflow workflows server servers pipeline cli
refactor debug logs log schema migration migrations redesign homepage landing mobile desktop browser""".split())
WORD_RE = re.compile(r"[A-Za-z']+")
DROP_PREFIXES = ("The following is the Codex agent", "Request interrupted", "external unsupported block",
                 "This session is being continued", "<")


def load_dictionary():
    """Lowercase entries of the system word list (drops proper nouns). Empty if there is none."""
    for p in ("/usr/share/dict/words", "/usr/share/dict/web2"):
        if os.path.exists(p):
            with open(p, errors="ignore") as f:
                return {w for w in (x.strip() for x in f) if w.isalpha() and w.islower()}
    return set()


DICT = load_dictionary()


def dictlike(w):
    """True for dictionary words and simple inflections; keeps names and identifiers out of word counts."""
    known = DICT | TECH_OK
    if w in known or (w.endswith("s") and w[:-1] in known):
        return True
    if w.endswith("es") and w[:-2] in DICT:
        return True
    if w.endswith("ed") and (w[:-2] in DICT or w[:-1] in DICT):
        return True
    if w.endswith("ing") and (w[:-3] in DICT or w[:-3] + "e" in DICT):
        return True
    return w.endswith("ly") and w[:-2] in DICT


def clean_prompt(t):
    """Strip IDE-context wrappers and drop injected or system-looking messages. Returns '' to drop."""
    t = t.strip()
    if t.startswith("# Files mentioned by the user") or t.startswith("# Context from my IDE"):
        i = t.find("## My request for Codex:")
        if i < 0:
            return ""
        t = t[i + len("## My request for Codex:"):].strip()
    if t.startswith("# AGENTS.md") or t.startswith(DROP_PREFIXES):
        return ""
    return t


def user_text(content):
    return "\n".join(c["text"] for c in content or [] if isinstance(c, dict) and isinstance(c.get("text"), str))


# ---------------------------------------------------------------- shell and patch parsing
BASH_WRAP = re.compile(r"^(?:\S*/)?(?:bash|zsh|sh)\s+-\w*c\s+(['\"])(.*)\1\s*$", re.S)
ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=\S*$")
PROG_OK = re.compile(r"^[A-Za-z0-9_.+-]{1,30}$")
CMD_RE = re.compile(r"""\bcmd\s*:\s*("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|`[^`]*`)""")
TOOLCALL_RE = re.compile(r"\btools\.(\w+)\s*\(")
PATCH_FILE_RE = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$|^\*\*\* Move to: (.+)$", re.M)
PATCH_FILE_ESC = re.compile(r"\*\*\* (?:Add|Update|Delete) File: ([^\\\n\"]+)")


def program(cmd):
    """First word of a shell command, after peeling bash -c wrappers, `cd x &&` prefixes and env assignments."""
    s = cmd.strip()
    m = BASH_WRAP.match(s)
    if m:
        s = m.group(2).strip()
    for _ in range(3):
        toks = s.split(None, 1)
        if not toks or toks[0] != "cd":
            break
        m = re.search(r"(?:&&|;|\|\|)\s*(.*)$", s, re.S)
        if not m:
            return "cd"
        s = m.group(1).strip()
    toks = s.split()
    while toks and (ENV_ASSIGN.match(toks[0]) or toks[0] in ("env", "time", "command", "exec")):
        toks = toks[1:]
    if not toks:
        return "(other)"
    first = toks[0].lstrip("({!").rstrip(");")
    first = os.path.basename(first) if "/" in first else first
    return first if PROG_OK.match(first) else "(other)"


def decode_js_str(tok):
    if tok[0] == '"':
        try:
            return json.loads(tok)
        except ValueError:
            return tok[1:-1]
    return tok[1:-1]


def ext_of(path):
    b = os.path.basename(path.strip())
    if b.startswith(".") and b.count(".") == 1:
        return b.lower()
    e = os.path.splitext(b)[1].lower()
    return e if e and len(e) <= 10 else "(none)"


# ---------------------------------------------------------------- reading rollout files
@contextlib.contextmanager
def open_rollout(path):
    """Yield an iterator of raw lines for a rollout file, or None when zstd cannot be decoded."""
    if not path.endswith(".zst"):
        with open(path, "rb") as f:
            yield f
    elif stdlib_zstd:
        with stdlib_zstd.open(path, "rb") as f:
            yield f
    elif zstandard:
        with open(path, "rb") as raw:
            reader = zstandard.ZstdDecompressor().stream_reader(raw, read_across_frames=True)
            yield io.BufferedReader(reader, 1 << 20)
    elif shutil.which("zstd"):
        proc = subprocess.Popen(["zstd", "-dc", os.path.realpath(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                bufsize=1 << 20)
        try:
            yield proc.stdout
        finally:
            proc.kill()
            proc.stdout.close()
            proc.wait()
    else:
        yield None


class Stats:
    """Additive counters for one session, merged into the year total when the session is in the window."""
    FIELDS = ("n", "tools", "progs", "patch_ext", "models_turns", "assist_month", "tokens_month")

    def __init__(self):
        self.n = collections.Counter()  # assistant, shell_unknown, patch_calls, patch_files, web_searches
        self.tools = collections.Counter()  # shell / patch / other
        self.progs = collections.Counter()
        self.patch_ext = collections.Counter()
        self.models_turns = collections.Counter()
        self.assist_month = collections.Counter()
        self.tokens_month = collections.Counter()
        self.tokens = collections.defaultdict(collections.Counter)  # model -> token kind -> count

    def add(self, other):
        for f in self.FIELDS:
            getattr(self, f).update(getattr(other, f))
        for model, c in other.tokens.items():
            self.tokens[model].update(c)


HEAD_RE = re.compile(rb'"type":"(\w+)","payload":\{(?:"type":"(\w+)")?')
ITEM_RE = re.compile(rb'"item":\{"type":"(\w+)"')
NAME_RE = re.compile(rb'"name":"(\w+)"')
ROLE_RE = re.compile(rb'"role":"(\w+)"')
MODEL_RE = re.compile(rb'"model":"([^"]+)"')
DURATION_RE = re.compile(rb'"duration_ms":(\d+)')
ID_RE = re.compile(r"-([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\.jsonl")
TOKEN_KEYS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")
TOKEN_NAMES = ("input", "cached_input", "output", "reasoning_output")


def count_tool_call(name, line, st):
    """Classify one function/custom tool call line into shell / patch / other and tally details."""
    if name == "exec_command":
        st.tools["shell"] += 1
        try:
            args = json.loads(json.loads(line)["payload"]["arguments"])
            st.progs[program(args.get("cmd", ""))] += 1
        except (ValueError, KeyError, TypeError):
            st.n["shell_unknown"] += 1
    elif name == "apply_patch":
        st.tools["patch"] += 1
        st.n["patch_calls"] += 1
        try:
            for a, b in PATCH_FILE_RE.findall(json.loads(line)["payload"]["input"]):
                st.patch_ext[ext_of(a or b)] += 1
                st.n["patch_files"] += 1
        except (ValueError, KeyError, TypeError):
            pass
    elif name == "exec":  # a JS wrapper that calls several tools in one go
        try:
            inp = json.loads(line)["payload"]["input"]
        except (ValueError, KeyError, TypeError):
            st.tools["other"] += 1
            return
        inner = TOOLCALL_RE.findall(inp)
        n_shell = inner.count("exec_command")
        cmds = CMD_RE.findall(inp)
        for c in cmds[:n_shell]:
            st.progs[program(decode_js_str(c))] += 1
        st.n["shell_unknown"] += max(0, n_shell - len(cmds))
        st.tools["shell"] += n_shell
        n_patch = inner.count("apply_patch")
        if n_patch:
            st.tools["patch"] += n_patch
            st.n["patch_calls"] += n_patch
            for a in PATCH_FILE_ESC.findall(inp):
                st.patch_ext[ext_of(a)] += 1
                st.n["patch_files"] += 1
        others = [x for x in inner if x not in ("exec_command", "apply_patch")]
        st.tools["other"] += len(others) if inner else 1
    else:
        st.tools["other"] += 1


def token_delta(session, info):
    """Per-event token increase from the cumulative total_token_usage counter."""
    tt = info.get("total_token_usage") or {}
    cur = tuple(tt.get(k, 0) for k in TOKEN_KEYS)
    prev = session["prev_total"]
    session["prev_total"] = cur
    if prev is None:
        return cur
    d = tuple(c - p for c, p in zip(cur, prev))
    return cur if any(x < 0 for x in d) else d


def scan_file(path, sid, clock):
    """Stream one rollout. Returns (status, session dict). Status: ok, skipped_zstd or other_tool."""
    s = {"sid": sid, "cwd": None, "start": None, "subagent": False, "originator": None, "source": None,
         "thread_source": None, "model": "unknown", "prev_total": None, "minutes": set(), "models": set(),
         "tools": 0, "stats": Stats(), "longest_turn": None,
         "cand": {"item": [], "event": [], "response": []}}
    st = s["stats"]
    meta_seen = False
    with open_rollout(path) as lines:
        if lines is None:
            return "skipped_zstd", s
        for l in lines:
            if l[:14] != b'{"timestamp":"':
                if not meta_seen:  # legacy first line carries the session header without a wrapper
                    try:
                        o = json.loads(l)
                    except ValueError:
                        continue
                    s["start"] = o.get("timestamp")
                    meta_seen = True
                continue
            try:
                mi = clock.minute(l[14:30].decode("ascii", "ignore"))
            except ValueError:
                continue
            head = l[:420]
            m = HEAD_RE.search(head)
            if not m:
                continue
            top, pt = m.group(1), m.group(2)
            if top == b"session_meta":
                try:
                    p = json.loads(l)["payload"]
                except (ValueError, KeyError):
                    continue
                meta_seen = True
                s["cwd"] = p.get("cwd")
                s["start"] = p.get("timestamp") or l[14:38].decode("ascii", "ignore")
                s["originator"] = p.get("originator")
                src = p.get("source")
                s["source"] = src if isinstance(src, str) else "subagent:" + ",".join((src or {}).keys())
                s["thread_source"] = p.get("thread_source")
                s["subagent"] = isinstance(src, dict) and "subagent" in src or p.get("thread_source") == "subagent"
                if p.get("originator") == "Claude Cowork":
                    return "other_tool", s
                continue
            s["minutes"].add(mi[0])
            if top == b"turn_context":
                mm = MODEL_RE.search(l[:6000])
                if mm:
                    s["model"] = mm.group(1).decode()
                    if not s["subagent"]:
                        st.models_turns[s["model"]] += 1
                        s["models"].add(s["model"])
            elif top == b"event_msg":
                scan_event(l, head, pt, mi, s)
            elif top == b"response_item":
                scan_response(l, head, pt, mi, s)
    return "ok", s


def scan_event(l, head, pt, mi, s):
    st, day = s["stats"], mi[1]
    if pt == b"token_count":
        try:
            info = json.loads(l)["payload"].get("info")
        except (ValueError, KeyError):
            return
        if not info:
            return
        d = token_delta(s, info)
        if any(d):
            bucket = st.tokens["__subagent__" if s["subagent"] else s["model"]]
            for name, v in zip(TOKEN_NAMES, d):
                bucket[name] += v
            if not s["subagent"]:
                st.tokens_month[day[:7]] += d[0] + d[2]
    elif pt == b"item_completed":
        im = ITEM_RE.search(head)
        kind = im.group(1) if im else None
        if kind == b"UserMessage":
            try:
                s["cand"]["item"].append((mi, user_text(json.loads(l)["payload"]["item"].get("content"))))
            except (ValueError, KeyError):
                pass
        elif kind == b"McpToolCall":
            st.tools["other"] += 1
            s["tools"] += 1
    elif pt == b"user_message":
        try:
            s["cand"]["event"].append((mi, str(json.loads(l)["payload"].get("message") or "")))
        except (ValueError, KeyError):
            pass
    elif pt == b"task_complete":
        mm = DURATION_RE.search(l[-400:])
        if mm and not s["subagent"]:
            dur = int(mm.group(1))
            if s["longest_turn"] is None or dur > s["longest_turn"][0]:
                s["longest_turn"] = (dur, day)
    elif pt == b"thread_settings_applied":
        mm = MODEL_RE.search(l[:1500])
        if mm:
            s["model"] = mm.group(1).decode()


def scan_response(l, head, pt, mi, s):
    st = s["stats"]
    if pt == b"message":
        rm = ROLE_RE.search(head)
        role = rm.group(1) if rm else None
        if role == b"assistant":
            st.n["assistant"] += 1
            st.assist_month[mi[1][:7]] += 1
        elif role == b"user" and len(l) < 200000:
            try:
                s["cand"]["response"].append((mi, user_text(json.loads(l)["payload"].get("content"))))
            except (ValueError, KeyError):
                pass
    elif pt in (b"function_call", b"custom_tool_call"):
        nm = NAME_RE.search(head)
        s["tools"] += 1
        count_tool_call(nm.group(1).decode() if nm else "?", l, st)
    elif pt == b"web_search_call":
        st.n["web_searches"] += 1
        st.tools["other"] += 1


def session_prompts(s):
    """Human prompts of a session as [(minute_info, text)], from the richest event format present."""
    for name in ("item", "event", "response"):
        cands = [(mi, c) for mi, t in s["cand"][name] for c in [clean_prompt(t)] if c]
        if cands:
            return cands
    return []


# ---------------------------------------------------------------- output pieces
def longest_streak(days):
    best, run, start, prev = (0, None, None), 0, None, None
    for d in days:
        dd = dt.date.fromisoformat(d)
        if prev is not None and (dd - prev).days == 1:
            run += 1
        else:
            start, run = dd, 1
        prev = dd
        if run > best[0]:
            best = (run, start.isoformat(), dd.isoformat())
    return {"days": best[0], "start": best[1], "end": best[2]}


def home_relative(path):
    if path == HOME:
        return "~"
    return "~" + path[len(HOME):] if path.startswith(HOME + os.sep) else path


def build_projects(per_session):
    proj = {}
    for p in per_session:
        pr = proj.setdefault(p["cwd"], {"sessions": 0, "sessions_with_prompts": 0, "prompts": 0,
                                        "first": None, "last": None, "active_hours": 0.0})
        pr["sessions"] += 1
        if p["prompts"]:
            pr["sessions_with_prompts"] += 1
            pr["prompts"] += p["prompts"]
            d0, d1 = min(p["prompt_days"]), max(p["prompt_days"])
            pr["first"] = d0 if pr["first"] is None or d0 < pr["first"] else pr["first"]
            pr["last"] = d1 if pr["last"] is None or d1 > pr["last"] else pr["last"]
        pr["active_hours"] += p["active_min"] / 60
    return sorted(proj.items(), key=lambda kv: (-kv[1]["prompts"], -kv[1]["sessions"]))


def main():
    args = parse_args()
    with contextlib.suppress(AttributeError, OSError):
        os.nice(10)  # long scans should not compete with interactive work
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    def finish(doc, message):
        out_path.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
        print(message)

    root = Path(args.codex_dir).expanduser()
    files = sorted(root.glob("sessions/**/rollout-*")) + sorted(root.glob("archived_sessions/rollout-*"))
    if not files:
        finish({"id": "codex", "available": False, "reason": f"no Codex session files found in {args.codex_dir}"},
               "codex: no session files found, wrote available=false")
        return
    try:
        tz = ZoneInfo(args.tz)
    except (ZoneInfoNotFoundError, ValueError):
        sys.exit(f"unknown time zone: {args.tz}")
    clock = Clock(tz)
    win_start = f"{args.year}-01-01"
    today = dt.datetime.now(tz).strftime("%Y-%m-%d")
    win_end = min(f"{args.year}-12-31", today)

    imported_ids = set()
    try:
        records = json.loads((root / "external_agent_session_imports.json").read_text()).get("records", [])
        imported_ids = {r["imported_thread_id"] for r in records if "imported_thread_id" in r}
    except (OSError, ValueError, AttributeError):
        pass

    total, sub_tokens = Stats(), collections.Counter()
    skipped = collections.Counter()  # imported / other_tool / skipped_zstd
    scanned = sub_sessions = chat_sessions = before_window = 0
    seen, per_session, models_sessions = set(), [], collections.defaultdict(set)
    prompt_day, prompt_hour, prompt_wd = collections.Counter(), [0] * 24, [0] * 7
    day_sessions, month_prompts, month_sessions = collections.defaultdict(set), collections.Counter(), collections.Counter()
    surfaces, global_minutes = collections.Counter(), set()
    word_counts, opening, words = [], collections.Counter(), collections.Counter()
    longest_turn = None
    all_time_first = None
    all_time_total = 0

    for f in files:
        m = ID_RE.search(f.name)
        sid = m.group(1) if m else str(f)
        if sid in seen:
            continue
        seen.add(sid)
        if sid in imported_ids:
            skipped["imported"] += 1
            continue
        status, s = scan_file(str(f), sid, clock)
        if status != "ok":
            skipped[status] += 1
            continue
        scanned += 1
        if not s["start"] or "T" not in s["start"]:
            continue
        start = parse_iso(s["start"]).astimezone(tz)
        day = start.strftime("%Y-%m-%d")
        if not s["subagent"]:
            all_time_total += 1
            if all_time_first is None or start < all_time_first[0]:
                all_time_first = (start, s["cwd"])
            if day < win_start:
                before_window += 1
        if not (win_start <= day <= win_end):
            continue
        if s["subagent"]:
            sub_sessions += 1
            sub_tokens.update(s["stats"].tokens.get("__subagent__", {}))
            continue
        total.add(s["stats"])
        for model in s["models"]:
            models_sessions[model].add(sid)
        surfaces[(s["originator"], s["source"], s["thread_source"] or "user")] += 1
        if s["longest_turn"] and (longest_turn is None or s["longest_turn"][0] > longest_turn[0][0]):
            longest_turn = (s["longest_turn"], s["cwd"])

        in_window = [(mi, t) for mi, t in session_prompts(s) if win_start <= mi[1] <= win_end]
        prompt_days = collections.Counter()
        for mi, t in in_window:
            _, d, hr, wd = mi
            prompt_day[d] += 1
            prompt_hour[hr] += 1
            prompt_wd[wd] += 1
            day_sessions[d].add(sid)
            month_prompts[d[:7]] += 1
            prompt_days[d] += 1
            toks = t.split()
            word_counts.append(len(toks))
            ws = [w.lower().strip("'") for w in WORD_RE.findall(t)]
            if ws and ws[0].isalpha() and (ws[0] in STOP or ws[0] in OPENERS_OK or dictlike(ws[0])):
                opening[ws[0]] += 1
            for w in (ws if len(toks) <= 200 else ()):  # long prompts are mostly pasted logs
                if 3 <= len(w) <= 15 and w.isalpha() and w not in STOP and dictlike(w):
                    words[w] += 1
        mins = s["minutes"]
        global_minutes |= mins
        month_sessions[day[:7]] += 1
        cwd = s["cwd"] or "(unknown)"
        if cwd.startswith(CHAT_DIR + os.sep):
            cwd = CHAT_PROJECT
            chat_sessions += 1
        per_session.append({
            "cwd": cwd, "start": start, "prompts": len(in_window), "tools": s["tools"],
            "active_min": active_minutes(mins), "wall_min": (max(mins) - min(mins) + 1) if mins else 0,
            "prompt_days": prompt_days, "has_prompts": bool(in_window)})

    if scanned == 0 and skipped["skipped_zstd"]:
        finish({"id": "codex", "available": False,
                "reason": "session files are zstd-compressed and no zstd decoder is available "
                          "(use `uv run`, Python 3.14+, or install the zstd command-line tool)"},
               "codex: compressed sessions but no zstd decoder, wrote available=false")
        return

    # ---------------------------------------------------------- derive
    ranked = build_projects(per_session)
    labels = {cwd: f"project-{i}" for i, (cwd, _) in enumerate(ranked, 1)} if args.redact_projects else {}

    def shown(cwd):
        return labels.get(cwd) or home_relative(cwd or "(unknown)")

    projects = [{"project": shown(cwd), "name": labels.get(cwd) or os.path.basename(cwd.rstrip("/")) or cwd,
                 **dict(v, active_hours=round(v["active_hours"], 2))} for cwd, v in ranked]

    with_prompts = [p for p in per_session if p["has_prompts"]]
    prompt_days = sorted(prompt_day)
    wc = word_counts
    busiest = max(prompt_day.items(), key=lambda kv: kv[1]) if prompt_day else None
    longest = max(per_session, key=lambda p: p["active_min"]) if per_session else None
    most_prompts = max(per_session, key=lambda p: p["prompts"]) if per_session else None

    def session_ref(p):
        return {"datetime": p["start"].isoformat(), "project": shown(p["cwd"])}

    tok_total = collections.Counter()
    by_model = {}
    for model, c in sorted(total.tokens.items(), key=lambda kv: -(kv[1]["input"] + kv[1]["output"])):
        by_model[model] = {**{k: c[k] for k in TOKEN_NAMES}, "uncached_input": c["input"] - c["cached_input"]}
        tok_total.update({k: c[k] for k in TOKEN_NAMES})
    tokens = {
        "total": {k: tok_total[k] for k in TOKEN_NAMES},
        "by_model": by_model,
        "subagent_review_sessions": {k: sub_tokens[k] for k in TOKEN_NAMES},
        "note": "From per-session deltas of cumulative token_count events. cached_input is a subset of input; "
                "reasoning_output is a subset of output. Attributed to the model active at the time.",
    } if total.tokens else None

    months = sorted(set(month_prompts) | set(month_sessions))
    monthly = {m: {"prompts": month_prompts[m], "sessions": month_sessions[m],
                   "assistant_messages": total.assist_month[m], "tokens_in_plus_out": total.tokens_month[m]}
               for m in months}

    out = {
        "id": "codex",
        "available": True,
        "window": {"start": win_start, "end": win_end, "tz": args.tz},
        "totals": {
            "sessions": len(per_session),
            "sessions_with_prompts": len(with_prompts),
            "prompts": sum(prompt_day.values()),
            "assistant_messages": total.n["assistant"],
            "tool_calls": {"total": sum(total.tools.values()), "shell": total.tools["shell"],
                           "patch": total.tools["patch"], "other": total.tools["other"]},
            "projects": len(ranked),
            "active_days": len(prompt_day),
            "hours_active": round(active_minutes(global_minutes) / 60, 1),
        },
        "tokens": tokens,
        "models": {
            "turns": dict(total.models_turns.most_common()),
            "sessions": {m: len(v) for m, v in sorted(models_sessions.items(), key=lambda kv: -len(kv[1]))},
        },
        "daily": {d: prompt_day[d] for d in prompt_days},
        "hourly": prompt_hour,
        "weekday": prompt_wd,
        "projects": projects,
        "first_session": session_ref(min(with_prompts, key=lambda p: p["start"])) if with_prompts else None,
        "last_session": session_ref(max(with_prompts, key=lambda p: p["start"])) if with_prompts else None,
        "busiest_day": {"date": busiest[0], "prompts": busiest[1],
                        "sessions": len(day_sessions[busiest[0]])} if busiest else None,
        "longest_session": ({"active_hours": round(longest["active_min"] / 60, 2),
                             "wall_hours": round(longest["wall_min"] / 60, 2),
                             "started": longest["start"].isoformat(), "project": shown(longest["cwd"]),
                             "prompts": longest["prompts"], "tool_calls": longest["tools"]} if longest else None),
        "longest_streak": longest_streak(prompt_days),
        "shell": {"calls": total.tools["shell"],
                  "top_programs": [{"program": k, "count": v} for k, v in total.progs.most_common(25)],
                  "calls_with_unparsed_command": total.n["shell_unknown"]},
        "patches": {"count": total.n["patch_calls"], "files_touched": total.n["patch_files"],
                    "files_by_extension": dict(total.patch_ext.most_common(30))},
        "prompt_style": {
            "avg_words": round(sum(wc) / len(wc), 1) if wc else None,
            "median_words": statistics.median(wc) if wc else None,
            "under_5_words": sum(1 for x in wc if x < 5),
            "over_100_words": sum(1 for x in wc if x > 100),
            "total_words": sum(wc),
            "longest_prompt_words": max(wc) if wc else None,
            "top_opening_words": [{"word": k, "count": v} for k, v in opening.most_common(20)],
            "top_words": [{"word": k, "count": v} for k, v in words.most_common(30)],
        },
        "surfaces": {
            "by_originator_source": {f"{k[0]} / {k[1]} / {k[2]}": v for k, v in surfaces.most_common()},
            "note": "originator / source / thread_source exactly as Codex records them. The Codex desktop app "
                    "labels its source 'vscode'.",
        },
        "monthly": monthly,
        "activity_stops": {"first_prompt_day": prompt_days[0] if prompt_days else None,
                           "last_prompt_day": prompt_days[-1] if prompt_days else None,
                           "last_active_month": prompt_days[-1][:7] if prompt_days else None},
        "all_time": {
            "first_session": all_time_first[0].isoformat() if all_time_first else None,
            "first_session_project": shown(all_time_first[1]) if all_time_first and all_time_first[1] else None,
            "total_sessions": all_time_total,
            "sessions_before_window": before_window,
            "sessions_in_window": len(per_session),
        },
        "extras": {
            "busiest_hour": {"hour": max(range(24), key=lambda i: prompt_hour[i]), "prompts": max(prompt_hour)},
            "most_prompts_in_one_session": ({"prompts": most_prompts["prompts"],
                                             "started": most_prompts["start"].isoformat(),
                                             "project": shown(most_prompts["cwd"])} if most_prompts else None),
            "longest_turn": ({"minutes": round(longest_turn[0][0] / 60000, 1), "day": longest_turn[0][1],
                              "project": shown(longest_turn[1] or "(unknown)")} if longest_turn else None),
            "web_searches": total.n["web_searches"],
        },
        "notes": [
            f"Source: {scanned} Codex session files scanned under sessions/ and archived_sessions/.",
            f"Excluded: {skipped['imported']} sessions imported from other tools (matched by id against "
            f"external_agent_session_imports.json) and {skipped['other_tool']} sessions started by another "
            "tool's integration. They are not Codex activity.",
            f"Excluded: {sub_sessions} automatic review subagent sessions in the window from sessions and "
            "prompts; their tokens are reported separately under tokens.subagent_review_sessions.",
            f"Skipped {skipped['skipped_zstd']} zstd-compressed session files because no zstd decoder was "
            "available." if skipped["skipped_zstd"] else "All compressed session files were decoded.",
            f"{chat_sessions} sessions came from the Codex app's no-project chat mode (working folder "
            "~/Documents/Codex/<date>/<slug>); they are folded into one project entry so prompt-derived "
            "folder names are not exposed.",
            "A prompt is a human-typed user message (or the older event formats), with empty and tag-only "
            "injected messages dropped. Mid-turn steering messages count as prompts.",
            "assistant_messages counts every assistant message item, including short commentary between tool calls.",
            "tool_calls: shell = exec_command calls (direct or via the exec JS wrapper); patch = apply_patch "
            "calls; other = everything else (stdin writes, plans, MCP, web search, wrapper calls to other tools).",
            f"hours_active is the union over sessions of minutes with any logged event, ignoring gaps over "
            f"{GAP_MIN} minutes; it measures presence in a session, not typing time.",
            "Top shell programs are the first word of each command only (after peeling cd prefixes, env "
            "assignments and bash -c wrappers); commands built dynamically in a wrapper are counted but not named.",
            "Words (from prompts of 200 words or fewer) and opening words are filtered to lowercase "
            "dictionary-looking words (system word list plus a small tech allowlist) with stop words removed; "
            "no text is stored. Without a system word list these lists are mostly empty.",
            "Sessions are placed in the window by the local date of their start; prompts by their own local date. "
            "Sessions before the window feed only the all_time block.",
            "Tokens come from cumulative token_count events; a few events may be missing in very old formats, "
            "so token totals are a floor.",
        ],
    }
    if args.redact_projects:
        out["notes"].append("Project paths were replaced by project-N labels ordered by prompts.")
    finish(out, f"codex: wrote {out_path} ({out['totals']['sessions']} sessions, {out['totals']['prompts']} prompts)")


if __name__ == "__main__":
    main()
