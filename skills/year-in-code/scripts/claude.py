#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["orjson"]
# ///
"""Aggregate Claude Code session logs into one year of statistics.

Reads (read-only): <claude-dir>/projects/**/*.jsonl, the per-session logs, including subagent logs.
Writes: one JSON file (default data/claude.json) with counts only: sessions, prompts, tokens, tools,
projects (as paths relative to the home directory), time-of-day patterns and prompt-style aggregates.
No prompt text, file contents, diffs or file paths are stored; only file extensions and program names.

Streaming and single process: each line is classified with cheap byte checks, and only the lines that
matter are parsed as JSON. orjson is used when installed (faster), otherwise the standard json module.

How record kinds are told apart:
  * assistant: one record per content block; blocks of one API message share message.id and repeat the
    usage, so tokens are taken once per message id (the record with the most output tokens). tool_use
    blocks are de-duplicated by tool id.
  * user with a tool_result block: a tool result, never a prompt.
  * user in a sidechain or subagent file: subagent traffic, never a typed prompt.
  * user marked isMeta or isCompactSummary, or with origin.kind other than "human": injected by the
    harness, not typed.
  * user whose text starts with an XML-like wrapper tag (slash command, hook, system or task text): not a
    prompt. <command-name> wrappers count as slash commands.
  * "[Request interrupted by user" counts as an interruption.
  * everything else with origin.kind "human" (newer logs), or no origin and a non-sdk entrypoint (older
    logs), is a typed prompt. Prompts typed while the assistant was busy are logged as queued commands
    and also count, unless the same text appears as a normal user record in that file.
"""
import argparse
import array
import calendar
import collections
import json
import os
import re
import statistics
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    import orjson

    loads = orjson.loads
except ImportError:
    loads = json.loads

HOME = Path.home()
GAP = 600  # seconds; a longer pause between records is not counted as active time
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DICT_PATHS = ["/usr/share/dict/words", "/usr/share/dict/american-english", "/usr/dict/words"]

STOP = set(
    """the and for that this with you have are but not from they his her she him was were been being
    had has did does doing can could would should will shall may might must our your their its out
    off too very just also than then them these those there here what when where which who whom why how
    all any each few more most other some such nor own same into over under again further once about
    above below between through during before after while until because only now let get got make made
    want need like one two use used using yes yeah okay sure still even much many able across around
    onto upon per via ours yours theirs myself yourself itself themselves ourselves whose
    something anything everything nothing someone anyone everyone really actually basically maybe
    thing things way lot lots bit etc new old right going gonna wanna take look see know think
    say said says come came goes went done doesn dont didn isn aren wasn weren hasn haven won
    couldn shouldn wouldn ain hadn""".split()
)
SHORT_OPENERS = {"i", "ok", "hi", "so", "no", "do", "is", "if", "it", "we", "my", "go", "am", "on", "as", "at", "to"}

WORD_RE = re.compile(r"[A-Za-z]+")
PLEASE_RE = re.compile(r"\bplease\b", re.I)
THANKS_RE = re.compile(r"\bthanks?\b", re.I)
THANKYOU_RE = re.compile(r"\bthank you\b", re.I)
CMD_RE = re.compile(r"<command-name>\s*/?([^<\s]{1,60})\s*</command-name>")
PASTE_RE = re.compile(r"<pasted_content\b[^>]*>.*?(?:</pasted_content>|\Z)", re.S)
TAG_RE = re.compile(r"\s*<([A-Za-z][\w:-]*)")
ENV_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
PROG_RE = re.compile(r"^[A-Za-z0-9_.+-]{1,24}$")
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
HEXID_RE = re.compile(r"[0-9a-f]{8,}", re.I)
EXT_RE = re.compile(r"^\.[a-z0-9_+-]{1,10}$")

SKIP_SEGMENT = {"cd", "export", "set", "unset", "pushd", "popd", "true", "source", ".", "exit", "wait", "local", "return", "trap", "break", "continue", "alias", "read", "declare", "for", "select", "case", "function"}
SKIP_TOKEN = {"do", "then", "if", "while", "until", "done", "fi", "}", "{", "else", "!", "elif", "[", "[[", "((", "builtin"}
WRAPPERS = {"sudo", "time", "nohup", "env", "command", "exec", "caffeinate", "nice", "stdbuf"}


# ---------------------------------------------------------------- time zone and clock
def detect_system_tz():
    """IANA name of the system time zone, or None when it cannot be told."""
    candidates = [os.environ.get("TZ", "").lstrip(":")]
    try:
        target = os.readlink("/etc/localtime")
        if "zoneinfo/" in target:
            candidates.append(target.split("zoneinfo/", 1)[1])
    except OSError:
        pass
    try:
        candidates.append(Path("/etc/timezone").read_text().strip())
    except OSError:
        pass
    for name in candidates:
        if name:
            try:
                ZoneInfo(name)
                return name
            except (ZoneInfoNotFoundError, ValueError, OSError):
                continue
    return None


class Clock:
    """Converts log timestamps to local day, hour and weekday in one time zone (cached per minute)."""

    def __init__(self, tz_name):
        self.tz_name = tz_name
        self.tz = ZoneInfo(tz_name) if tz_name else None
        self._cache = {}

    def local(self, epoch):
        return datetime.fromtimestamp(epoch, self.tz)

    def today(self):
        return datetime.now(self.tz).strftime("%Y-%m-%d")

    def label(self):
        return self.tz_name or datetime.now().astimezone().tzname() or "local"

    def info(self, ts):
        """'YYYY-MM-DDTHH:MM:SS.mmmZ' -> (epoch, day, hour, weekday Mon=0, minute_of_day, month) or None."""
        key = ts[:16]
        v = self._cache.get(key)
        if v is None:
            try:
                base = calendar.timegm((int(ts[0:4]), int(ts[5:7]), int(ts[8:10]), int(ts[11:13]), int(ts[14:16]), 0))
                dt = self.local(base)
                v = (base, dt.strftime("%Y-%m-%d"), dt.hour, dt.weekday(), dt.hour * 60 + dt.minute, dt.strftime("%Y-%m"))
            except (ValueError, OverflowError, OSError):
                v = False
            self._cache[key] = v
        if v is False:
            return None
        try:
            sec = float(ts[17:23])
        except ValueError:
            sec = 0.0
        return (v[0] + sec,) + v[1:]


# ---------------------------------------------------------------- small helpers
def load_dictionary():
    """Lowercase 3 to 15 letter words of the system dictionary; empty when none is installed."""
    words = set()
    for path in DICT_PATHS:
        try:
            with open(path, encoding="utf-8", errors="ignore") as fh:
                for w in fh:
                    w = w.strip()
                    if 3 <= len(w) <= 15 and w.isalpha() and w.islower():
                        words.add(w)
            break
        except OSError:
            continue
    return words


def looks_like_name(s):
    """True when s is safe to report as a skill or command name: no path, no identifier."""
    return bool(s) and len(s) < 80 and "/" not in s and "\\" not in s and not UUID_RE.match(s) and not HEXID_RE.fullmatch(s)


def program_of(cmd, other_shapes):
    """Program name of the first real command in a shell line, never its arguments."""
    for seg in re.split(r"&&|\|\||;|\n|\|", cmd):
        toks = seg.strip().split()
        while toks:
            t = toks[0]
            if ENV_RE.match(t) or t in WRAPPERS or t in SKIP_TOKEN:
                toks = toks[1:]
            elif t in SKIP_SEGMENT:
                toks = []
            elif t == "timeout":
                toks = toks[1:]
                while toks and (toks[0].startswith("-") or re.match(r"^[0-9.]+[smhd]?$", toks[0])):
                    toks = toks[1:]
            else:
                break
        if not toks:
            continue
        w = os.path.basename(toks[0].strip("'\"()`{}\\"))
        if PROG_RE.match(w):
            return w
        other_shapes[re.sub(r"[0-9]+", "9", re.sub(r"[A-Za-z_]+", "a", toks[0]))[:12]] += 1
        return "(other)"
    return "(empty)"


def normalise_tool(name):
    """-> (tool name, mcp server or None). Opaque connector ids (UUIDs) are reported as 'connector'."""
    if not name.startswith("mcp__"):
        return name, None
    parts = name.split("__", 2)
    server = parts[1] if len(parts) > 1 and parts[1] else "(unknown)"
    if UUID_RE.match(server):
        server = "connector"
    return ("mcp__%s__%s" % (server, parts[2]) if len(parts) > 2 else "mcp__" + server), server


def short_path(path):
    """Absolute path -> '~/relative/to/home'; paths outside home keep only their last component."""
    try:
        rel = Path(path).relative_to(HOME)
    except ValueError:
        return "<outside home>/" + (Path(path).name or "root")
    return "~/" + rel.as_posix() if rel.parts else "~"


def project_name(path):
    """Friendly project name from a launch directory (the last component, or the worktree's repository)."""
    p = Path(path)
    if p == HOME:
        return "~"
    if "scratch-workspaces" in p.parts:
        m = re.search(r"scratch-(\d{4}-\d{2}-\d{2})", path)
        return "claude-desktop scratch " + (m.group(1) if m else "")
    parts = [x for x in p.parts if x not in ("/", p.anchor)]
    if len(parts) >= 3 and parts[-2] == "worktrees":
        return "%s (worktree %s)" % (parts[-3], parts[-1])
    return parts[-1] if parts else str(p)


def folder_to_path(folder):
    """Lossy fallback: Claude Code names a log folder after the launch path with separators as dashes."""
    home_enc = re.sub(r"[^A-Za-z0-9]", "-", str(HOME))
    if folder == home_enc:
        return str(HOME)
    if folder.startswith(home_enc + "-"):
        return str(HOME / folder[len(home_enc) + 1 :].replace("-", "/"))
    return None


def split_content(c):
    """Message content -> (list of text blocks, number of image blocks)."""
    if isinstance(c, str):
        return [c], 0
    texts, nimg = [], 0
    if isinstance(c, list):
        for b in c:
            if isinstance(b, dict):
                if b.get("type") == "text":
                    texts.append(b.get("text") or "")
                elif b.get("type") == "image":
                    nimg += 1
    return texts, nimg


# ---------------------------------------------------------------- state
class Session:
    __slots__ = ("proj", "first", "first_local", "first_month", "prompts", "tools", "times")

    def __init__(self, proj):
        self.proj = proj
        self.first = None
        self.first_local = None
        self.first_month = None
        self.prompts = 0
        self.tools = 0
        self.times = array.array("d")


class Project:
    __slots__ = ("prompts", "tools", "out", "first", "last", "cwds")

    def __init__(self):
        self.prompts = self.tools = self.out = 0
        self.first = self.last = None
        self.cwds = collections.Counter()


class Scanner:
    """Accumulates every counter while the log files are streamed once."""

    def __init__(self, clock, start, end, dictionary):
        self.clock, self.start, self.end, self.dict = clock, start, end, dictionary
        self.sessions, self.projects = {}, {}
        self.messages = {}  # message id -> [out, in, cache_read, cache_creation, model, day, month, proj, is_sub]
        self.seen_uuid, self.seen_tool = set(), set()
        self.sessions_by_day = collections.defaultdict(set)
        # prompts
        self.prompts_daily = collections.Counter()
        self.prompts_monthly = collections.Counter()
        self.hourly, self.weekday = [0] * 24, [0] * 7
        self.week_grid = [[0] * 24 for _ in range(7)]
        self.night = self.weekend = 0
        self.latest_night = None  # (minute_of_day, "date hh:mm", project folder)
        self.first_prompt = None  # (epoch, "date hh:mm", project folder)
        # prompt style
        self.word_counts, self.under5 = [], 0
        self.please = self.thanks = self.thank_you = self.multi_line = self.long_single = 0
        self.opening, self.common = collections.Counter(), collections.Counter()
        self.interrupts = collections.Counter()
        self.slash, self.skills = collections.Counter(), collections.Counter()
        # tools
        self.tools = collections.Counter()
        self.tools_main = self.tools_sub = 0
        self.mcp_servers = collections.defaultdict(collections.Counter)  # server -> tool -> calls
        self.agents_by_day, self.agent_types = collections.Counter(), collections.Counter()
        self.agent_calls = 0
        self.edit_calls, self.ext_calls = collections.Counter(), collections.Counter()
        self.ext_files = collections.defaultdict(set)
        self.lines_written = 0
        self.bash_calls, self.bash_programs, self.other_shapes = 0, collections.Counter(), collections.Counter()
        self.bad_lines = 0

    # ---- bookkeeping
    def session(self, proj, sid):
        key = proj + "/" + sid
        s = self.sessions.get(key)
        if s is None:
            s = self.sessions[key] = Session(proj)
        if proj not in self.projects:
            self.projects[proj] = Project()
        return s

    def in_window(self, day):
        return self.start <= day <= self.end

    def first_seen(self, uid):
        """True the first time a record uuid is seen (resumed or forked copies repeat records)."""
        h = hash(uid)
        if h in self.seen_uuid:
            return False
        self.seen_uuid.add(h)
        return True

    def note_time(self, s, ti):
        ep, day, hour, _wd, mod, month = ti
        s.times.append(ep)
        if s.first is None or ep < s.first:
            s.first, s.first_local, s.first_month = ep, "%s %02d:%02d" % (day, hour, mod % 60), month
        self.sessions_by_day[day].add(id(s))
        p = self.projects[s.proj]
        if p.first is None or day < p.first:
            p.first = day
        if p.last is None or day > p.last:
            p.last = day

    # ---- prompts
    def register_prompt(self, ti, typed, s):
        ep, day, hour, wd, mod, month = ti
        self.prompts_daily[day] += 1
        self.prompts_monthly[month] += 1
        self.hourly[hour] += 1
        self.weekday[wd] += 1
        self.week_grid[wd][hour] += 1
        stamp = "%s %02d:%02d" % (day, hour, mod % 60)
        if hour < 5:
            self.night += 1
            if self.latest_night is None or mod > self.latest_night[0]:
                self.latest_night = (mod, stamp, s.proj)
        if wd >= 5:
            self.weekend += 1
        if self.first_prompt is None or ep < self.first_prompt[0]:
            self.first_prompt = (ep, stamp, s.proj)
        s.prompts += 1
        self.projects[s.proj].prompts += 1
        self.register_words(typed)

    def register_words(self, typed):
        n = len(typed.split())
        if n == 0:  # a pure paste or image: counted as a prompt, not in word statistics
            return
        self.word_counts.append(n)
        self.under5 += n < 5
        self.please += bool(PLEASE_RE.search(typed))
        self.thanks += bool(THANKS_RE.search(typed))
        self.thank_you += bool(THANKYOU_RE.search(typed))
        if "\n" in typed.strip():
            self.multi_line += 1
        elif n >= 40:
            self.long_single += 1
        first = WORD_RE.match(typed.lstrip())
        if first:
            w = first.group(0).lower()
            if w in self.dict or w in SHORT_OPENERS:
                self.opening[w] += 1
        for w in WORD_RE.findall(typed):
            w = w.lower()
            if w in self.dict and w not in STOP:
                self.common[w] += 1

    # ---- record handlers
    def handle_assistant(self, d, s, is_sub, ti):
        msg = d.get("message") or {}
        model = msg.get("model")
        if model == "<synthetic>":
            return
        side = is_sub or bool(d.get("isSidechain"))
        uid = d.get("uuid")
        new_record = uid is None or self.first_seen(uid)
        if new_record:
            self.note_time(s, ti)
        self.fold_usage(msg.get("id") or uid, msg.get("usage") or {}, model, ti, s.proj, side)
        content = msg.get("content")
        if new_record and isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    self.handle_tool_use(block, s, side, ti[1])

    def fold_usage(self, mid, usage, model, ti, proj, side):
        """Tokens are kept once per message id: the record with the highest output_tokens wins."""
        if mid is None:
            return
        out = usage.get("output_tokens") or 0
        row = [out, usage.get("input_tokens") or 0, usage.get("cache_read_input_tokens") or 0, usage.get("cache_creation_input_tokens") or 0, model, ti[1], ti[5], proj, side]
        old = self.messages.get(mid)
        if old is None or out > old[0]:
            self.messages[mid] = row

    def handle_tool_use(self, block, s, side, day):
        tid = block.get("id")
        if tid is not None:
            h = hash(tid)
            if h in self.seen_tool:
                return
            self.seen_tool.add(h)
        raw_name = block.get("name") or "(unknown)"
        inp = block.get("input")
        inp = inp if isinstance(inp, dict) else {}
        name, server = normalise_tool(raw_name)
        self.tools[name] += 1
        if side:
            self.tools_sub += 1
        else:
            self.tools_main += 1
        s.tools += 1
        self.projects[s.proj].tools += 1
        if server is not None:
            self.mcp_servers[server][name.split("__", 2)[2] if name.count("__") >= 2 else "(unknown)"] += 1
        if raw_name in ("Agent", "Task"):
            self.agent_calls += 1
            self.agents_by_day[day] += 1
            kind = inp.get("subagent_type")
            self.agent_types[kind if isinstance(kind, str) and PROG_RE.match(kind) else "(default)"] += 1
        elif raw_name == "Skill":
            skill = inp.get("skill")
            if isinstance(skill, str) and looks_like_name(skill.lstrip("/")):
                self.skills[skill.lstrip("/")] += 1
        elif raw_name == "Bash":
            self.bash_calls += 1
            cmd = inp.get("command")
            if isinstance(cmd, str):
                self.bash_programs[program_of(cmd, self.other_shapes)] += 1
        elif raw_name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            self.handle_edit(raw_name, inp)

    def handle_edit(self, name, inp):
        self.edit_calls[name] += 1
        fp = inp.get("file_path") or inp.get("notebook_path")
        if isinstance(fp, str) and fp:
            ext = os.path.splitext(fp)[1].lower()
            ext = "(none)" if not ext else ext if EXT_RE.match(ext) else "(other)"
            self.ext_files[ext].add(hash(fp))
            self.ext_calls[ext] += 1
        if name == "Write":
            texts = [inp.get("content")]
        elif name == "Edit":
            texts = [inp.get("new_string")]
        elif name == "MultiEdit":
            texts = [e.get("new_string") for e in inp.get("edits") or [] if isinstance(e, dict)]
        else:
            texts = []
        self.lines_written += sum(len(t.splitlines()) for t in texts if isinstance(t, str))

    def handle_user(self, d, s, is_sub, ti, user_texts):
        """Typed prompts, slash commands and interruptions. user_texts collects typed text for de-duplication."""
        uid = d.get("uuid")
        if uid is not None and not self.first_seen(uid):
            return
        side = is_sub or bool(d.get("isSidechain"))
        self.note_time(s, ti)
        if side or d.get("isMeta") or d.get("isCompactSummary") or d.get("isVisibleInTranscriptOnly"):
            return
        origin = d.get("origin")
        kind = origin.get("kind") if isinstance(origin, dict) else None
        if kind is not None and kind != "human":
            return
        texts, nimg = split_content((d.get("message") or {}).get("content"))
        typed_parts, pasted = [], False
        for t in texts:
            ls = t.lstrip()
            m = TAG_RE.match(ls)
            if m:
                tag = m.group(1)
                if tag == "system-reminder":
                    continue
                if tag == "pasted_content":
                    pasted = True
                    rest = PASTE_RE.sub("", t).strip()
                    if rest:
                        typed_parts.append(rest)
                    continue
                if tag == "command-name":
                    mc = CMD_RE.search(t)
                    name = mc.group(1) if mc else "(unparsed)"
                    if looks_like_name(name) or name == "(unparsed)":
                        self.slash[name] += 1
                return
            if ls.startswith("[Request interrupted by user"):
                self.interrupts["for_tool_use" if "for tool use" in ls[:50] else "plain"] += 1
                return
            if ls.startswith("This session is being continued from a previous conversation"):
                return
            if "<pasted_content" in t:
                pasted = True
                rest = PASTE_RE.sub("", t).strip()
                if rest:
                    typed_parts.append(rest)
                continue
            typed_parts.append(t)
        typed = "\n".join(typed_parts).strip()
        if not typed and not pasted and not nimg:
            return
        entry = d.get("entrypoint")
        if kind is None and isinstance(entry, str) and entry.startswith("sdk"):
            return  # programmatic use of the SDK, not a person typing
        if typed:
            user_texts.add(hash(typed))
        self.register_prompt(ti, typed, s)

    def queued_prompt(self, d, ti, is_sub):
        """A prompt typed while the assistant was busy -> (ti, text) or None."""
        a = d.get("attachment") or {}
        if is_sub or d.get("isSidechain") or a.get("commandMode") != "prompt" or a.get("isMeta"):
            return None
        origin = a.get("origin")
        kind = origin.get("kind") if isinstance(origin, dict) else None
        if kind is not None and kind != "human":
            return None
        p = a.get("prompt")
        if isinstance(p, list):
            texts, _ = split_content(p)
            p = "\n".join(t for t in texts if not t.lstrip().startswith("<system-reminder"))
        if not isinstance(p, str):
            return None
        ls = p.lstrip()
        if not ls or ls.startswith("<") or ls.startswith("[Request interrupted"):
            return None
        entry = d.get("entrypoint")
        if kind is None and isinstance(entry, str) and entry.startswith("sdk"):
            return None
        return ti, p.strip()

    def handle_tool_result_line(self, raw, s, ti):
        """Tool results carry no content we need, only a timestamp for active time (and a uuid)."""
        j = raw.find(b'"uuid":"')
        if j >= 0 and not self.first_seen(raw[j + 8 : j + 44].decode("ascii", "ignore")):
            return
        self.note_time(s, ti)

    # ---- file pass
    def scan_file(self, path, proj, sid, is_sub):
        s = self.session(proj, sid)
        user_texts, queued, first_cwd = set(), [], None
        with open(path, "rb") as fh:
            for raw in fh:
                if len(raw) < 20 or raw.startswith(b'{"type":"'):
                    continue  # bookkeeping records (summaries, snapshots, ...)
                if b'"role":"assistant"' in raw[:2000]:
                    kind = "assistant"
                elif b'"type":"user"' in raw[:700]:
                    kind = "result" if b'"type":"tool_result"' in raw[:1200] else "user"
                elif raw.startswith(b'{"parentUuid"') and b'"type":"queued_command"' in raw[:1500]:
                    kind = "queued"
                else:
                    continue
                i = raw.find(b'"timestamp":"')
                if i < 0:
                    continue
                ti = self.clock.info(raw[i + 13 : i + 37].decode("ascii", "ignore"))
                if ti is None or not self.in_window(ti[1]):
                    continue
                try:
                    if kind == "result":
                        self.handle_tool_result_line(raw, s, ti)
                        continue
                    d = loads(raw)
                    if kind != "queued" and first_cwd is None and not is_sub:
                        first_cwd = d.get("cwd")
                    if kind == "assistant":
                        self.handle_assistant(d, s, is_sub, ti)
                    elif kind == "user":
                        self.handle_user(d, s, is_sub, ti, user_texts)
                    else:
                        q = self.queued_prompt(d, ti, is_sub)
                        if q:
                            queued.append(q)
                except Exception:  # malformed or unexpected line: skip it
                    self.bad_lines += 1
        self.register_queued(queued, user_texts, s)
        if first_cwd and not is_sub and isinstance(first_cwd, str):
            self.projects[proj].cwds[first_cwd] += 1

    def register_queued(self, queued, user_texts, s):
        seen = set()
        for ti, text in queued:
            h = hash(text)
            if h in user_texts or h in seen:
                continue
            seen.add(h)
            self.register_prompt(ti, text, s)


# ---------------------------------------------------------------- file discovery
def first_timestamp(path):
    try:
        with open(path, "rb") as fh:
            for _ in range(60):
                line = fh.readline()
                if not line:
                    break
                i = line.find(b'"timestamp":"')
                if i >= 0:
                    return line[i + 13 : i + 37].decode("ascii", "ignore")
    except OSError:
        pass
    return "9999"


def discover(projects_dir, not_before):
    """Session logs, main logs first (by start time) then subagent logs; skips files untouched since not_before."""
    items = []

    def add(path, is_sub, proj, sid):
        try:
            if os.stat(path).st_mtime < not_before:
                return
        except OSError:
            return
        items.append((int(is_sub), first_timestamp(path), path, proj, sid, is_sub))

    for proj in sorted(os.listdir(projects_dir)):
        pd = os.path.join(projects_dir, proj)
        if not os.path.isdir(pd):
            continue
        for ent in os.scandir(pd):
            if ent.is_file() and ent.name.endswith(".jsonl"):
                add(ent.path, False, proj, ent.name[:-6])
            elif ent.is_dir():
                for root, _dirs, files in os.walk(ent.path):
                    if "subagents" in root.split(os.sep):
                        for fn in files:
                            if fn.endswith(".jsonl"):
                                add(os.path.join(root, fn), True, proj, ent.name)
    items.sort(key=lambda x: (x[0], x[1], x[2]))
    return [(path, proj, sid, is_sub) for _k, _t, path, proj, sid, is_sub in items]


# ---------------------------------------------------------------- output
def active_seconds(session):
    """Sum of gaps of at most GAP seconds between consecutive records of a session."""
    arr = sorted(session.times)
    total = 0.0
    for a, b in zip(arr, arr[1:]):
        if 0 < b - a <= GAP:
            total += b - a
    return total


def longest_streak(days):
    best_len, best_start, best_end = 0, None, None
    run_start, run_len, prev = None, 0, None
    for d in sorted(date.fromisoformat(x) for x in days):
        if prev is not None and (d - prev).days == 1:
            run_len += 1
        else:
            run_start, run_len = d, 1
        if run_len > best_len:
            best_len, best_start, best_end = run_len, run_start, d
        prev = d
    return {"days": best_len, "start": str(best_start) if best_start else None, "end": str(best_end) if best_end else None}


def token_totals(sc):
    """Fold per-message usage into totals, per model, per day and per month; also adds output per project."""
    zero = lambda: {"input": 0, "output": 0, "cache_read": 0, "cache_creation": 0}  # noqa: E731
    main, sub = zero(), zero()
    by_model = collections.defaultdict(lambda: {**zero(), "messages": 0})
    daily_out, monthly_out, models = collections.Counter(), collections.Counter(), collections.Counter()
    for out, inp, cr, cc, model, day, month, proj, side in sc.messages.values():
        if not sc.in_window(day):
            continue
        name = model or "(unknown)"
        for tgt in (sub if side else main, by_model[name]):
            tgt["input"] += inp
            tgt["output"] += out
            tgt["cache_read"] += cr
            tgt["cache_creation"] += cc
        by_model[name]["messages"] += 1
        models[name] += 1
        daily_out[day] += out
        monthly_out[month] += out
        sc.projects[proj].out += out
    total = {k: main[k] + sub[k] for k in main}
    ordered = dict(sorted(((k, dict(v)) for k, v in by_model.items()), key=lambda kv: -kv[1]["messages"]))
    tokens = {**total, "main_thread": main, "subagents": sub, "by_model": ordered}
    return tokens, dict(models.most_common()), dict(sorted(daily_out.items())), monthly_out


def project_table(sc, live, redact):
    """-> (rows sorted by prompts, folder -> label used wherever a project is mentioned)."""
    session_counts = collections.Counter(s.proj for s in live.values())
    rows = []
    for folder, p in sc.projects.items():
        if p.first is None and p.prompts == 0:
            continue
        abs_path = p.cwds.most_common(1)[0][0] if p.cwds else folder_to_path(folder)
        rows.append(
            {
                "folder": folder,
                "name": project_name(abs_path) if abs_path else folder.split("-")[-1] or folder,
                "path": short_path(abs_path) if abs_path else "(unknown)",
                "sessions": session_counts[folder],
                "prompts": p.prompts,
                "tool_calls": p.tools,
                "output_tokens": p.out,
                "first": p.first,
                "last": p.last,
            }
        )
    rows.sort(key=lambda r: (-r["prompts"], -r["tool_calls"]))
    if redact:
        for n, r in enumerate(rows, 1):
            r["name"] = r["path"] = "project-%d" % n
    labels = {r.pop("folder"): r["path"] for r in rows}
    return rows, labels


def prompt_style(sc):
    pw = sc.word_counts
    buckets = {"1-4": 0, "5-19": 0, "20-49": 0, "50-199": 0, "200+": 0}
    for x in pw:
        buckets["1-4" if x < 5 else "5-19" if x < 20 else "20-49" if x < 50 else "50-199" if x < 200 else "200+"] += 1
    return {
        "typed_prompts_with_text": len(pw),
        "avg_words": round(sum(pw) / len(pw), 2) if pw else None,
        "median_words": statistics.median(pw) if pw else None,
        "longest_words": max(pw) if pw else None,
        "under_5_words": sc.under5,
        "under_5_words_share": round(sc.under5 / len(pw), 4) if pw else None,
        "contains_please": sc.please,
        "contains_thanks": sc.thanks,
        "contains_thank_you": sc.thank_you,
        "interruptions": sum(sc.interrupts.values()),
        "interruptions_detail": dict(sc.interrupts),
        "opening_words_top20": [[w, c] for w, c in sc.opening.most_common(20)],
        "common_words_top30": [[w, c] for w, c in sc.common.most_common(30)],
        "multi_line_prompts": sc.multi_line,
        "long_single_paragraph_prompts_40plus_words": sc.long_single,
        "word_buckets": buckets,
        "total_typed_words": sum(pw),
    }


def tool_summary(sc):
    by_server = []
    for server, tools in sorted(sc.mcp_servers.items(), key=lambda kv: -sum(kv[1].values())):
        by_server.append({"server": server, "calls": sum(tools.values()), "top_tools": [[t, c] for t, c in tools.most_common(5)]})
    return {
        "top40": [[k, v] for k, v in sc.tools.most_common(40)],
        "distinct_tools": len(sc.tools),
        "mcp_calls": sum(c for s in sc.mcp_servers.values() for c in s.values()),
        "mcp_by_server": by_server,
        "main_thread_calls": sc.tools_main,
        "subagent_calls": sc.tools_sub,
    }


def edit_summary(sc):
    ranked = sorted(sc.ext_files.items(), key=lambda kv: -len(kv[1]))[:20]
    return {
        "edit_and_write_calls": sc.edit_calls["Edit"] + sc.edit_calls["Write"],
        "by_tool": dict(sc.edit_calls),
        "files_touched_by_extension": [[e, len(f), sc.ext_calls[e]] for e, f in ranked],
        "files_touched_by_extension_columns": ["extension", "unique_files", "edit_calls"],
        "unique_files_touched": sum(len(f) for f in sc.ext_files.values()),
        "lines_written": sc.lines_written,
    }


def busiest_hour_of_week(grid):
    best = max(((grid[wd][h], wd, h) for wd in range(7) for h in range(24)))
    return {"weekday": WEEKDAYS[best[1]], "hour": best[2], "prompts": best[0]} if best[0] else None


def build_output(sc, args, clock, n_files, total_bytes):
    live = {k: s for k, s in sc.sessions.items() if s.first is not None}
    tokens, models, daily_out, monthly_out = token_totals(sc)
    rows, label = project_table(sc, live, args.redact_projects)
    where = lambda folder: label.get(folder, "(unknown)")  # noqa: E731
    active = {k: active_seconds(s) for k, s in live.items()}
    daily = dict(sorted(sc.prompts_daily.items()))
    total_prompts = sum(daily.values())
    session_month = collections.Counter(s.first_month for s in live.values())
    busiest = max(daily.items(), key=lambda kv: kv[1]) if daily else None
    longest = max(live.items(), key=lambda kv: active[kv[0]]) if live else None
    first_session = min(live.values(), key=lambda s: s.first) if live else None
    most_tools = max(live.values(), key=lambda s: s.tools) if live else None
    most_prompts = max(live.values(), key=lambda s: s.prompts) if live else None
    busiest_agents = max(sc.agents_by_day.items(), key=lambda kv: kv[1]) if sc.agents_by_day else None

    def at(stamp_row):
        return {"datetime": stamp_row[1], "project": where(stamp_row[2])} if stamp_row else None

    extras = {
        "most_tool_calls_in_one_session": {"tool_calls": most_tools.tools, "date": most_tools.first_local.split()[0], "project": where(most_tools.proj)} if most_tools else None,
        "most_prompts_in_one_session": {"prompts": most_prompts.prompts, "date": most_prompts.first_local.split()[0], "project": where(most_prompts.proj)} if most_prompts else None,
        "most_subagents_in_one_day": {"date": busiest_agents[0], "subagents": busiest_agents[1]} if busiest_agents else None,
        "subagents_by_type_top10": [[k, v] for k, v in sc.agent_types.most_common(10)],
        "hour_of_week_with_most_prompts": busiest_hour_of_week(sc.week_grid),
        "week_grid_prompts": sc.week_grid,
        "days_with_any_activity": len({d for d in sc.sessions_by_day if sc.in_window(d)}),
    }
    notes = [
        "Source: Claude Code session logs under <claude-dir>/projects (%d jsonl files, %.1f GB, including subagent logs)." % (n_files, total_bytes / 1e9),
        "All day, hour and weekday buckets use the time zone in window.tz. Project paths are relative to the home directory.",
        "prompts counts typed human prompts only: user records with origin.kind human (newer logs) or no origin and a non-sdk entrypoint (older logs), not meta, not sidechain, not tool results, not wrapper-tag text (slash commands, hook and system injections, task notifications), not interruption markers. Prompts typed while the assistant was busy (queued commands) are added unless the same text is also a user record in the same file.",
        "Slash commands are counted in slash_commands, not in prompts. Text typed after a slash command is not counted as a prompt or in word statistics.",
        "Prompt word statistics use the typed text only: pasted blocks, images and system reminders are stripped. Prompts that were purely a paste or image count as prompts but are excluded from word statistics.",
        "Word lists keep only lowercase words found in the system dictionary, 3 to 15 letters, minus stop words, so identifiers, names and paths cannot appear. Without a system dictionary they stay empty.",
        "Assistant tokens are taken once per API message id (the record with the most output tokens), including subagent traffic; tokens.main_thread and tokens.subagents split them. Synthetic messages are ignored. Resumed or forked copies of a session are de-duplicated by record uuid and message id.",
        "tool_calls and subagents_spawned include subagent traffic; tools.main_thread_calls and subagent_calls split them. MCP servers whose name is an opaque id are reported as connector.",
        "hours_active sums gaps of 10 minutes or less between consecutive records of a session, merging the main log and its subagent logs; longer waits are ignored, and concurrent sessions overlap.",
        "active_days is days with at least one typed prompt; extras.days_with_any_activity also counts days with only assistant or subagent activity. longest_streak uses days with typed prompts.",
        "Claude Code deletes old session logs after its retention period, so totals are a lower bound when the window reaches back further than the logs on disk.",
        "Files with no in-window user or assistant record do not count as sessions. Lines that failed to parse: %d." % sc.bad_lines,
    ]
    return {
        "id": "claude",
        "available": True,
        "window": {"start": sc.start, "end": sc.end, "tz": clock.label()},
        "totals": {
            "sessions": len(live),
            "prompts": total_prompts,
            "assistant_messages": sum(models.values()),
            "tool_calls": sum(sc.tools.values()),
            "subagents_spawned": sc.agent_calls,
            "projects": len(rows),
            "active_days": len(daily),
            "hours_active": round(sum(active.values()) / 3600.0, 1),
        },
        "tokens": tokens,
        "models": models,
        "daily": daily,
        "hourly": sc.hourly,
        "weekday": sc.weekday,
        "daily_tokens_output": daily_out,
        "tools": tool_summary(sc),
        "projects": rows,
        "first_session": {"datetime": first_session.first_local, "project": where(first_session.proj)} if first_session else None,
        "first_prompt": at(sc.first_prompt),
        "busiest_day": {"date": busiest[0], "prompts": busiest[1], "sessions": len(sc.sessions_by_day[busiest[0]])} if busiest else None,
        "longest_session": {
            "date": longest[1].first_local.split()[0],
            "start": longest[1].first_local,
            "project": where(longest[1].proj),
            "minutes_active": round(active[longest[0]] / 60, 1),
            "prompts": longest[1].prompts,
            "tool_calls": longest[1].tools,
        }
        if longest
        else None,
        "longest_streak": longest_streak(daily),
        "night_prompts": sc.night,
        "weekend_prompts": sc.weekend,
        "latest_night": at(sc.latest_night),
        "edits": edit_summary(sc),
        "bash": {"calls": sc.bash_calls, "top_programs": [[k, v] for k, v in sc.bash_programs.most_common(25)]},
        "prompt_style": prompt_style(sc),
        "slash_commands": dict(sc.slash.most_common()),
        "skills": dict(sc.skills.most_common()),
        "monthly": {
            m: {"prompts": sc.prompts_monthly.get(m, 0), "sessions": session_month.get(m, 0), "output_tokens": monthly_out.get(m, 0)}
            for m in sorted(set(sc.prompts_monthly) | set(session_month) | set(monthly_out))
        },
        "extras": extras,
        "notes": notes,
    }


# ---------------------------------------------------------------- command line
def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def unavailable(out, reason):
    write_json(out, {"id": "claude", "available": False, "reason": reason})
    print("claude: unavailable (%s)" % reason)


def parse_args():
    ap = argparse.ArgumentParser(
        description="Aggregate Claude Code session logs into one year of statistics (counts only: no prompt text, no file contents). "
        "Reads <claude-dir>/projects read-only and writes a JSON file."
    )
    ap.add_argument("--year", type=int, default=None, help="calendar year to cover, 1 Jan to 31 Dec or to today (default: the current year)")
    ap.add_argument("--tz", default=None, help="IANA time zone for day and hour buckets, e.g. Europe/Berlin (default: the system time zone)")
    ap.add_argument("--out", default="data/claude.json", help="output JSON path; parent folders are created (default: data/claude.json)")
    ap.add_argument("--claude-dir", default=os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude", help="Claude Code data folder (default: $CLAUDE_CONFIG_DIR or ~/.claude)")
    ap.add_argument("--redact-projects", action="store_true", help="replace project names and paths in the output with project-1, project-2, ... ordered by prompts")
    return ap.parse_args()


def main():
    args = parse_args()
    projects_dir = Path(args.claude_dir).expanduser() / "projects"
    if not projects_dir.is_dir():
        return unavailable(args.out, "no Claude Code session logs found (looked for a projects folder in %s)" % args.claude_dir)
    try:
        clock = Clock(args.tz or detect_system_tz())
    except Exception as e:
        sys.exit("claude: cannot use time zone %r (%s)" % (args.tz, e))
    today = clock.today()
    year = args.year or int(today[:4])
    start, end = "%04d-01-01" % year, min("%04d-12-31" % year, today)
    sc = Scanner(clock, start, end, load_dictionary())
    not_before = datetime(year, 1, 1, tzinfo=clock.tz).timestamp() - 3 * 86400
    items = discover(str(projects_dir), not_before)
    total_bytes = 0
    for path, proj, sid, is_sub in items:
        try:
            total_bytes += os.path.getsize(path)
            sc.scan_file(path, proj, sid, is_sub)
        except OSError:
            continue
    if not any(s.first is not None for s in sc.sessions.values()):
        return unavailable(args.out, "no Claude Code activity found for %d" % year)
    write_json(args.out, build_output(sc, args, clock, len(items), total_bytes))
    print("claude: wrote %s (%d sessions, %d prompts)" % (args.out, sum(1 for s in sc.sessions.values() if s.first is not None), sum(sc.prompts_daily.values())))


if __name__ == "__main__":
    main()
