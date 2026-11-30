"""Draw an epic as a tree of GitHub issues, with each issue's state and what it waits on.

Run:  python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/epic-tree/tree.py 12            (any epic or tracking issue number)
      python3 -I .../tree.py 12 --wake-check   (a paused epic: has anything changed since it paused?)
      python3 -I .../tree.py --self-test       (checks the drawing on a fixed example, offline)
Options: --repo owner/name   the repository; default is settings key `repo` in .claude/conductor.json
         --implied FILE      implied dependencies; default .claude/epic-tree-implied.json (optional file)

Settings: the repository comes from the project's settings file `.claude/conductor.json`, key `repo`, found by
walking up from the current directory (or from $CLAUDE_PROJECT_DIR); `--repo` overrides it. With neither, it stops
and says so.

It reads live GitHub state with `gh api`: the issue's sub-issues, theirs in turn, each issue's labels and state,
open pull requests that will close an issue, and each issue's dependencies. A dependency is any of:
  - "Needs #a, #b" in the issue's text,
  - GitHub's own "blocked by" links on the issue,
  - an entry in the implied file, shown with "(implied)": a dependency nobody has written down yet.
It also prints who orchestrates the epic (the newest "<!-- epic-orchestrator session=... -->" comment on the epic, or
"paused" when a newer "<!-- epic-paused issues=N -->" resume note says its orchestrator stopped with nothing in flight)
and open issues that look like they belong in the epic but are not in its tree. It writes nothing to GitHub; the
epic-tree skill says what the orchestrating session does with what it prints.
"""
import json, os, re, subprocess, sys

REPO = None          # set by main() from --repo or settings key `repo`
IMPLIED_PATH = None  # set by main(): --implied or .claude/epic-tree-implied.json in the project


def project_root():
    """The project's root: $CLAUDE_PROJECT_DIR, else the nearest folder above here that holds .claude/."""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return env
    d = os.getcwd()
    while True:
        if os.path.isdir(os.path.join(d, ".claude")) or os.path.isdir(os.path.join(d, ".git")):
            return d
        if os.path.dirname(d) == d:
            return os.getcwd()
        d = os.path.dirname(d)


def settings_repo():
    """Settings key `repo` from .claude/conductor.json, or None."""
    path = os.path.join(project_root(), ".claude", "conductor.json")
    try:
        return json.load(open(path, encoding="utf-8")).get("repo")
    except (OSError, ValueError):
        return None

# One mark per issue, first match wins. Phases are `phase: <name>` labels.
ICONS = [
    ("closed", "✅"),          # done
    ("in-progress", "🔄"),     # an open pull request will close it
    ("needs-decision", "❓"),  # waits on the owner's decision
    ("on-hold", "⏸"),          # the owner said not to start it yet
    ("needs-spec", "📝"),      # its goal and examples are still to write
    ("needs-mock", "👀"),      # waits on a person (a mock-up or more information)
    ("needs-info", "👀"),
    ("ready", "🟢"),           # can be built now
]
LEGEND = ("✅ done · 🔄 in progress · 🟢 ready to build · ⏸ on hold until the owner says go · "
          "❓ waits on an owner decision · 📝 needs its spec · 👀 waits on a person · · not triaged")


def gh(path):
    return json.loads(subprocess.check_output(["gh", "api", path], text=True))


def gh_all(path):
    out, page = [], 1
    while True:
        sep = "&" if "?" in path else "?"
        batch = gh(f"{path}{sep}per_page=100&page={page}")
        items = batch.get("items", batch) if isinstance(batch, dict) else batch
        out += items
        if len(items) < 100:
            return out
        page += 1


def phase(issue):
    for l in issue.get("labels", []):
        name = l["name"] if isinstance(l, dict) else l
        if name.startswith("phase: "):
            return name[len("phase: "):]
    return ""


def icon(issue):
    if issue["state"] == "closed":
        return "✅"
    if issue.get("in_progress"):
        return "🔄"
    p = phase(issue)
    for key, mark in ICONS:
        if key == p:
            return mark
    return "·"


def short_title(title, width=72):
    """The title without the epic's repeated prefix ("Billing Stage 2: ", "Billing: "), capped at a word."""
    t = re.sub(r"^\S+( \S+)?( Stage \d+)?(, [A-Za-z]+)?:\s*", "", title)
    t = re.sub(r"\s*\((tracking|epic)\)\s*$", "", t)
    if len(t) > width:
        t = t[:width].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return t[:1].upper() + t[1:]


def needs_from_body(body, own):
    """Issue numbers named after "Needs" / "Waits on" / "Blocked by" in the issue's text."""
    found = []
    # The issue numbers must follow the word within a few words, with no stop or semicolon between, so a sentence
    # like "needs a rule at build time; once #52 prices..." isn't read as a dependency on #52.
    for m in re.finditer(r"\b(?:Needs?|Waits? (?:on|for)|Blocked by)\b[^.;:\n#]{0,30}((?:#\d+[\s,]*(?:and\s+|or\s+)?)+)",
                         body or "", re.I):
        found += [int(n) for n in re.findall(r"#(\d+)", m.group(1))]
    return [n for n in dict.fromkeys(found) if n != own]


CLAIM = "<!-- epic-orchestrator"


PAUSE = "<!-- epic-paused"


def orchestrator(comments):
    """Who orchestrates the epic, from the newest claim or resume note among its comments (oldest first):
    ("claim", session id, time, url), ("paused", issue count when it paused, time, url), or None."""
    found = None
    for c in comments:
        body = c.get("body") or ""
        if body.startswith(CLAIM):
            m = re.search(r"session=(session_[\w-]+)", body)
            if m:
                found = ("claim", same_form(m.group(1)), c["created_at"], c["html_url"])
        elif body.startswith(PAUSE):
            m = re.search(r"issues=(\d+)", body.split("\n", 1)[0])
            found = ("paused", int(m.group(1)) if m else None, c["created_at"], c["html_url"])
    return found


def changes_since(nodes, root, comments, loose, paused):
    """Reasons to wake a paused epic's orchestrator: what changed after its resume note. Empty means nothing did.
    An issue updated (an owner's answer, a label, a close by a merged pull request), an issue added to or taken out of
    the tree, a pull request opened for one, a new comment on the epic, or a new issue that looks as if it belongs."""
    _, count, since, _ = paused
    why = []
    # The same count the tree's summary line prints ("39 issues: ..."), the number a resume note copies; counting the
    # epic and its tracking issues too woke every paused epic each day for nothing.
    size = len(leaves_of(nodes, root))
    if count is not None and size != count:
        why.append(f"the tree has {size} issues; it had {count} when the epic paused")
    for n in sorted(nodes):
        i = nodes[n]
        if n != root and (i.get("updated_at") or "") > since:
            why.append(f"#{n} changed at {i['updated_at'][:16]}Z: {short_title(i['title'])}")
        elif i.get("in_progress"):
            why.append(f"#{n} has an open pull request: {short_title(i['title'])}")
    for c in comments:
        if c["created_at"] > since and not (c.get("body") or "").startswith(PAUSE):
            why.append(f"a new comment on #{root}: {c['html_url']}")
    for n in sorted(loose):
        if (loose[n].get("created_at") or "") > since:
            why.append(f"#{n} was filed after the pause and may belong in #{root}: {short_title(loose[n]['title'])}")
    return why


def same_form(session):
    """A local session's id without hyphens, the form a claim uses (`session_local_<uuid without hyphens>`)."""
    return session.replace("-", "") if session.startswith("session_local_") else session


def this_session():
    """This session's id in the form a claim uses: `session_<id>` in Claude Code on the web (from its URL),
    `session_local_<uuid without hyphens>` on a person's own computer (from CLAUDE_CODE_SESSION_ID); None if neither."""
    url = os.environ.get("CLAUDE_CODE_REMOTE_SDK_URL", "")
    m = re.search(r"/sessions/cse_(\w+)", url)
    if m:
        return f"session_{m.group(1)}"
    local = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    return f"session_local_{local.replace('-', '')}" if local else None


def orchestrator_line(claim, me, root):
    """The `ORCHESTRATOR:` line the skill acts on first."""
    who = f"This session: {me or 'unknown (no session id in the environment)'}."
    if claim is None:
        return f"ORCHESTRATOR: none claimed for #{root}. {who}"
    if claim[0] == "paused":
        return (f"ORCHESTRATOR: paused since {claim[2][:10]} ({claim[3]}): no session holds #{root}; the session its "
                f"scheduled task starts, or one the owner names, takes it over. {who}")
    if claim[1] == me:
        return f"ORCHESTRATOR: this session ({me}), claimed {claim[2][:10]}."
    return f"ORCHESTRATOR: another session, {claim[1]} (claimed {claim[2][:10]}, {claim[3]}). {who}"


def title_prefixes(nodes, root, least=3):
    """The words most of the epic's issues start with ("Billing", "Search"), used to find strays."""
    counts = {}
    for n, i in nodes.items():
        if n == root or i.get("outside"):
            continue
        m = re.match(r"^(\S+ \S+?)[,: ]", i.get("title", ""))
        if m:
            counts[m.group(1)] = counts.get(m.group(1), 0) + 1
    return [p for p, c in sorted(counts.items(), key=lambda x: -x[1]) if c >= least]


def strays(nodes, root):
    """Open issues that look like part of the epic but are not in its tree: they name the epic or one of its
    tracking issues in their text, or their title starts the way the epic's issues do. Each with its reasons."""
    tracking = [root] + [n for n, i in nodes.items() if i.get("children") and n != root and not i.get("outside")]
    found = {}
    def search(q, why):
        for i in gh_all("search/issues?q=" + (f"repo:{REPO} is:issue is:open " + q).replace(" ", "+").replace('"', "%22").replace("#", "%23")):
            n = i["number"]
            if n in nodes and not nodes[n].get("outside"):
                continue
            found.setdefault(n, {"title": i["title"], "labels": i.get("labels", []), "state": "open", "why": [],
                                 "created_at": i.get("created_at", "")})
            if why not in found[n]["why"]:
                found[n]["why"].append(why)
    for t in tracking:
        search(f'"#{t}" in:body', f"names #{t}")
    for p in title_prefixes(nodes, root):
        search(f'"{p}" in:title', f'title starts "{p}"')
    return found


def load_leave_out(root):
    """Strays the orchestrator has already sorted as not part of this epic (the implied file, "_leave_out")."""
    path = IMPLIED_PATH
    if not path or not os.path.exists(path):
        return set()
    raw = json.load(open(path, encoding="utf-8")).get("_leave_out", {})
    return set(raw.get(str(root), []))


def load_implied():
    path = IMPLIED_PATH
    if not path or not os.path.exists(path):
        return {}
    raw = json.load(open(path, encoding="utf-8"))
    return {int(k): v for k, v in raw.items() if not k.startswith("_")}


def fetch(root):
    """Every issue under root (any depth), keyed by number, with children and dependencies."""
    nodes = {}
    top = gh(f"repos/{REPO}/issues/{root}")
    nodes[root] = top
    queue = [root]
    while queue:
        n = queue.pop(0)
        kids = gh_all(f"repos/{REPO}/issues/{n}/sub_issues")
        nodes[n]["children"] = [k["number"] for k in kids]
        for k in kids:
            nodes[k["number"]] = k
            if (k.get("sub_issues_summary") or {}).get("total"):
                queue.append(k["number"])
            else:
                k["children"] = []
    # A list, not the live dict: a blocker from outside the tree is added to nodes below .
    for n, i in list(nodes.items()):
        deps = [(d, "") for d in needs_from_body(i.get("body"), n)]
        if (i.get("issue_dependencies_summary") or {}).get("blocked_by"):
            for b in gh_all(f"repos/{REPO}/issues/{n}/dependencies/blocked_by"):
                deps.append((b["number"], ""))
                nodes.setdefault(b["number"], dict(b, children=[], deps=[], outside=True))
        i["deps"] = deps
    # Open pull requests that will close an issue mark it in progress.
    for pr in gh_all(f"search/issues?q=" + f"repo:{REPO}+is:pr+is:open".replace(" ", "+")):
        body = (gh(f"repos/{REPO}/pulls/{pr['number']}").get("body") or "")
        for m in re.finditer(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)", body, re.I):
            if int(m.group(1)) in nodes:
                nodes[int(m.group(1))]["in_progress"] = True
    return nodes


def attach_implied(nodes, implied):
    for n, ds in implied.items():
        if n in nodes:
            have = {d for d, _ in nodes[n]["deps"]}
            nodes[n]["deps"] += [(d, "implied") for d in ds if d not in have]


def outside_state(nodes, n):
    """A dependency outside the tree is fetched once so its state can be shown beside it."""
    if n not in nodes:
        try:
            nodes[n] = dict(gh(f"repos/{REPO}/issues/{n}"), children=[], outside=True)
        except Exception:
            nodes[n] = {"number": n, "state": "unknown", "title": "", "children": [], "outside": True}
    return nodes[n]


def order(nodes, kids):
    """Siblings in dependency order (what others wait on comes first), then by number."""
    ks, done, out = sorted(kids), set(), []
    while ks:
        ready = [k for k in ks if not any(d in ks and d not in done for d, _ in nodes[k].get("deps", []))]
        pick = ready[0] if ready else ks[0]
        out.append(pick); done.add(pick); ks.remove(pick)
    return out


def render(nodes, root, stage_names=None, fetch_outside=True):
    stage_names = stage_names or {}
    for k in nodes[root].get("children", []):
        m = re.search(r"\bStage (\d+)\b", nodes[k].get("title", ""))
        if m and nodes[k].get("children"):  # a stage is a tracking issue with issues under it
            stage_names[k] = f"Stage {m.group(1)}"

    def dep_text(i):
        parts = []
        for d, kind in i.get("deps", []):
            if d in stage_names:
                label = stage_names[d]
            elif d in nodes and not nodes[d].get("outside"):
                label = f"#{d}"
            else:
                o = outside_state(nodes, d) if fetch_outside else nodes.get(d, {"state": "unknown"})
                label = f"#{d} {icon(o)}" if o.get("state") != "unknown" else f"#{d}"
            parts.append(label + (" (implied)" if kind else ""))
        return ("   ← " + ", ".join(parts)) if parts else ""

    def line(n):
        i = nodes[n]
        name = stage_names.get(n, "")
        head = f"{name}  #{n}" if name else f"{icon(i)} #{n}"
        kids = i.get("children", [])
        if kids:
            done = sum(1 for k in kids if nodes[k]["state"] == "closed")
            head = f"{head}  [{done}/{len(kids)} done]"
        return f"{head}  {short_title(i.get('title', ''))}{dep_text(i)}"

    # The epic's own waits: work it needs that sits under another parent (GitHub allows one parent per issue).
    out = [f"#{root}  {short_title(nodes[root].get('title', ''))}{dep_text(nodes[root])}", "│"]

    def walk(n, prefix):
        kids = order(nodes, nodes[n].get("children", []))
        for idx, k in enumerate(kids):
            last = idx == len(kids) - 1
            out.append(prefix + ("└─ " if last else "├─ ") + line(k))
            if nodes[k].get("children"):
                walk(k, prefix + ("    " if last else "│   "))
                if not last and n == root:
                    out.append(prefix + "│")

    walk(root, "")
    return "\n".join(out)


def parents_of(nodes):
    out = {}
    for n, i in nodes.items():
        for k in i.get("children", []):
            out[k] = n
    return out


def blockers(nodes, n, parents):
    """Open issues that n waits on: its own dependencies and those of every tracking issue above it."""
    waits, cur = [], n
    while cur is not None:
        for d, _ in nodes.get(cur, {}).get("deps", []):
            if nodes.get(d, {}).get("state") != "closed":
                waits.append(d)
        cur = parents.get(cur)
    return list(dict.fromkeys(waits))


def startable(nodes, root):
    """Ready issues (🟢) with no pull request open and nothing open that they or their stage wait on."""
    parents = parents_of(nodes)
    out = []
    for n, i in nodes.items():
        if n == root or i.get("outside") or i.get("children") or i["state"] == "closed":
            continue
        if icon(i) == "🟢" and not blockers(nodes, n, parents):
            out.append(n)
    return sorted(out)


def awaiting_owner(nodes, root):
    """Open issues that wait on an owner decision (❓), with what they block, nearest stage first."""
    parents = parents_of(nodes)
    return [n for n, i in nodes.items()
            if n != root and not i.get("outside") and i["state"] != "closed" and icon(i) == "❓"]


def leaves_of(nodes, root):
    """The issues the summary line counts: those in the tree with no sub-issues of their own, the epic left out."""
    return [i for n, i in nodes.items() if not i.get("children") and not i.get("outside") and n != root]


def summary(nodes, root):
    leaves = leaves_of(nodes, root)
    counts = {}
    for i in leaves:
        counts[icon(i)] = counts.get(icon(i), 0) + 1
    order_ = ["✅", "🔄", "🟢", "⏸", "❓", "📝", "👀", "·"]
    return f"{len(leaves)} issues: " + " · ".join(f"{m} {counts[m]}" for m in order_ if m in counts)


def self_test():
    """The drawing on a fixed example: no network."""
    global REPO
    REPO = "example-org/example-repo"
    def iss(n, title, state="open", ph="", children=(), deps=()):
        return {"number": n, "title": title, "state": state,
                "labels": [{"name": f"phase: {ph}"}] if ph else [], "children": list(children),
                "deps": [(d, "") for d in deps]}
    nodes = {
        1: iss(1, "Billing launch (epic)", children=[2, 3]),
        2: iss(2, "Billing Stage 0: the machine (tracking)", children=[10, 11]),
        3: iss(3, "Billing Stage 1: walking (tracking)", ph="on-hold", children=[12]),
        10: iss(10, "Billing Stage 0: set up the machine", state="closed"),
        11: iss(11, "Billing Stage 0: pictures", ph="ready", deps=[10]),
        12: iss(12, "Billing Stage 1: the land", ph="on-hold"),
    }
    attach_implied(nodes, {3: [2], 12: [11]})
    got = render(nodes, 1, fetch_outside=False)
    want = "\n".join([
        "#1  Billing launch",
        "│",
        "├─ Stage 0  #2  [1/2 done]  The machine",
        "│   ├─ ✅ #10  Set up the machine",
        "│   └─ 🟢 #11  Pictures   ← #10",
        "│",
        "└─ Stage 1  #3  [0/1 done]  Walking   ← Stage 0 (implied)",
        "    └─ ⏸ #12  The land   ← #11 (implied)",
    ])
    assert got == want, "drawing changed:\n" + got
    assert summary(nodes, 1) == "3 issues: ✅ 1 · 🟢 1 · ⏸ 1", summary(nodes, 1)
    assert needs_from_body("Notes: Needs #5 and #6. Part of #1.", 9) == [5, 6]
    assert needs_from_body("Needs the designs #79 and #80.", 9) == [79, 80]
    assert needs_from_body("It needs a rule at build time; once #52 prices it.", 9) == [], "not a dependency"
    assert short_title("Billing Stage 1, MVP: a character walks") == "A character walks"
    assert short_title("Billing: invoices (tracking)") == "Invoices"
    assert title_prefixes({1: {"title": "x"}, 2: {"title": "Billing Stage 0: a"}, 3: {"title": "Billing Stage 1: b"},
                           4: {"title": "Billing Stage 2: c"}, 5: {"title": "Search ui: d"}}, 1) == ["Billing Stage"]
    # An epic blocked by an issue outside its tree: fetch adds that issue while it walks the tree.
    global gh, gh_all
    real = gh, gh_all
    fake = {
        f"repos/{REPO}/issues/1": {"number": 1, "title": "Epic one", "state": "open", "labels": [],
                                   "issue_dependencies_summary": {"blocked_by": 1}},
        f"repos/{REPO}/issues/1/sub_issues": [{"number": 2, "title": "Epic one: a", "state": "open", "labels": []}],
        f"repos/{REPO}/issues/1/dependencies/blocked_by": [{"number": 7, "title": "Elsewhere", "state": "open",
                                                            "labels": []}],
    }
    gh = lambda path: fake.get(path, {})
    gh_all = lambda path: fake.get(path, [])
    try:
        got = fetch(1)
    finally:
        gh, gh_all = real
    assert sorted(got) == [1, 2, 7] and got[7]["outside"] and got[7]["deps"] == [], got
    assert got[1]["deps"] == [(7, "")], got[1]["deps"]
    assert render(got, 1, fetch_outside=False).splitlines()[0].startswith("#1  Epic one   ← #7"), render(got, 1, False)
    os.environ["CLAUDE_CODE_REMOTE_SDK_URL"] = "https://api.anthropic.com/v1/code/sessions/cse_01Abc"
    assert this_session() == "session_01Abc"
    say = lambda body, at: {"body": body, "created_at": at, "html_url": f"u{at}"}
    # A local (desktop or CLI) session has no cloud URL but a session id.
    local = "session_local_21edfe7a0a2b448784eaa759317bb251"   # the UUID below without hyphens
    claim_note = [say("<!-- epic-orchestrator session=" + local + " -->", "2026-01-02T10:00:00Z")]
    saved = {k: os.environ.pop(k, None) for k in ("CLAUDE_CODE_REMOTE_SDK_URL", "CLAUDE_CODE_SESSION_ID")}
    try:
        os.environ["CLAUDE_CODE_SESSION_ID"] = "21edfe7a-0a2b-4487-84ea-a759317bb251"
        assert this_session() == local, this_session()
        assert orchestrator_line(orchestrator(claim_note), this_session(), 1).startswith("ORCHESTRATOR: this session"), \
            "a local session recognises its own claim"
        hyphened = [say("<!-- epic-orchestrator session=session_local_21edfe7a-0a2b-4487-84ea-a759317bb251 -->",
                        "2026-01-02T10:00:00Z")]
        assert orchestrator_line(orchestrator(hyphened), this_session(), 1).startswith("ORCHESTRATOR: this session"), \
            "a claim written with hyphens is the same session"
        os.environ["CLAUDE_CODE_SESSION_ID"] = "99999999-aaaa-bbbb-cccc-dddddddddddd"
        line = orchestrator_line(orchestrator(claim_note), this_session(), 1)
        assert line.startswith(f"ORCHESTRATOR: another session, {local} "), line
        line = orchestrator_line(None, this_session(), 1)
        assert line.startswith("ORCHESTRATOR: none claimed") and "session_local_99999999aaaabbbbccccdddddddddddd" in line, line
        os.environ["CLAUDE_CODE_REMOTE_SDK_URL"] = "https://api.anthropic.com/v1/code/sessions/cse_ABC"
        assert this_session() == "session_ABC", "the cloud URL wins"
        del os.environ["CLAUDE_CODE_SESSION_ID"], os.environ["CLAUDE_CODE_REMOTE_SDK_URL"]
        assert this_session() is None, "no id at all"
    finally:
        for k in ("CLAUDE_CODE_REMOTE_SDK_URL", "CLAUDE_CODE_SESSION_ID"):
            os.environ.pop(k, None)
            if saved[k] is not None:
                os.environ[k] = saved[k]
    # What can start: #11 is ready but waits on nothing open (#10 is done); #12 is on hold.
    assert startable(nodes, 1) == [11], startable(nodes, 1)
    nodes[10]["state"] = "open"
    assert startable(nodes, 1) == [], "a ready issue whose dependency is open can't start"
    nodes[10]["state"] = "closed"
    # Pausing: the newest of claim and resume note wins, and a wake check finds what changed since.
    notes = [say("<!-- epic-orchestrator session=session_01A -->\nThis session orchestrates", "2026-11-20T10:00:00Z"),
             say("<!-- epic-paused issues=3 -->\nPaused: nothing in flight", "2026-11-24T10:00:00Z")]
    # A resume note copies the summary line's count (#10, #11, #12: the epic and its stages aren't counted).
    assert summary(nodes, 1).startswith("3 issues:"), summary(nodes, 1)
    assert orchestrator(notes) == ("paused", 3, "2026-11-24T10:00:00Z", "u2026-11-24T10:00:00Z"), orchestrator(notes)
    assert orchestrator(notes + [say("<!-- epic-orchestrator session=session_01B -->", "2026-11-25T08:00:00Z")])[:2] \
        == ("claim", "session_01B"), "a claim after the pause takes the epic back"
    for i in nodes.values():
        i["updated_at"] = "2026-11-23T09:00:00Z"
    paused = orchestrator(notes)
    assert changes_since(nodes, 1, notes, {}, paused) == [], "nothing changed: the epic stays asleep"
    nodes[11]["updated_at"] = "2026-11-24T15:00:00Z"   # the owner answered on #11
    assert changes_since(nodes, 1, notes, {}, paused) == ["#11 changed at 2026-11-24T15:00Z: Pictures"]
    nodes[11]["updated_at"] = "2026-11-23T09:00:00Z"
    nodes[13] = iss(13, "Billing Stage 1: water")    # an issue added to the tree
    got = changes_since(nodes, 1, notes + [say("Owner: go ahead", "2026-11-24T16:00:00Z")],
                        {40: {"title": "Billing: sky", "created_at": "2026-11-24T17:00:00Z"}}, paused)
    assert got[0] == "the tree has 4 issues; it had 3 when the epic paused" and len(got) == 3, got
    del nodes[13]
    print("self-test passed")


def main(argv):
    global REPO, IMPLIED_PATH
    args = list(argv[1:])
    if args == ["--self-test"]:
        return self_test()
    flags = {}
    for name in ("--repo", "--implied"):
        if name in args:
            k = args.index(name)
            if k + 1 >= len(args):
                sys.exit(f"{name} needs a value")
            flags[name] = args[k + 1]
            del args[k:k + 2]
    wake = "--wake-check" in args
    if wake:
        args.remove("--wake-check")
    if len(args) != 1 or not args[0].lstrip("#").isdigit():
        sys.exit("usage: tree.py <epic issue number> [--wake-check] [--repo owner/name] [--implied FILE] | --self-test")
    REPO = flags.get("--repo") or settings_repo()
    if not REPO:
        sys.exit("no repository: pass --repo owner/name or set key `repo` in .claude/conductor.json")
    IMPLIED_PATH = flags.get("--implied") or os.path.join(project_root(), ".claude", "epic-tree-implied.json")
    root = int(args[0].lstrip("#"))
    comments = gh_all(f"repos/{REPO}/issues/{root}/comments")
    # Who orchestrates this epic, and is it this session? (The skill acts on this before anything else.)
    claim, me = orchestrator(comments), this_session()
    if wake:
        # A paused epic's scheduled task runs this first: one line decides whether a fresh orchestrator starts.
        if not claim or claim[0] != "paused":
            print(f"WAKE: no. #{root} is not paused (no resume note newer than its claim).")
            return
        nodes = fetch(root)
        loose = {n: i for n, i in strays(nodes, root).items() if n not in load_leave_out(root)}
        why = changes_since(nodes, root, comments, loose, claim)
        print(f"WAKE: {'yes' if why else 'no'}. #{root} paused at {claim[2][:16]}Z ({claim[3]}).")
        print("\n".join(f"  - {w}" for w in why) if why else "  nothing has changed since; stop.")
        return
    print(orchestrator_line(claim, me, root))
    print()
    nodes = fetch(root)
    attach_implied(nodes, load_implied())
    print(render(nodes, root))
    print()
    print(summary(nodes, root))
    print(LEGEND)
    go = startable(nodes, root)
    print()
    print("READY TO START (ready, no pull request, nothing open in the way):")
    print("\n".join(f"  🟢 #{n}  {short_title(nodes[n]['title'])}" for n in go) if go else "  none")
    asks = awaiting_owner(nodes, root)
    print()
    print("WAITING ON THE OWNER (❓):")
    print("\n".join(f"  ❓ #{n}  {short_title(nodes[n]['title'])}" for n in asks) if asks else "  none")
    left_out = load_leave_out(root)
    loose = {n: i for n, i in strays(nodes, root).items() if n not in left_out}
    print()
    if loose:
        print(f"MAY BELONG IN #{root} (open, not in the tree):")
        for n in sorted(loose):
            i = loose[n]
            print(f"  {icon(i)} #{n}  {short_title(i['title'])}   ({'; '.join(i['why'])})")
    else:
        print(f"MAY BELONG IN #{root}: nothing found.")


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)  # each line shows at once, also through a pipe 
    main(sys.argv)
