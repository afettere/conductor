"""Shared helpers: drive a hook the way Claude Code does (JSON on stdin, exit code and output read back), offline."""
import json, os, re, stat, subprocess, sys, tempfile, unittest

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS = os.path.join(KIT, "hooks")
A, B = "01AaaaaaaaaaaaaaaaaaaaaaaA", "01BbbbbbbbbbbbbbbbbbbbbbbB"

FAKE_GH = """#!/usr/bin/env python3
import os, re, sys
a = sys.argv[1:]
if a[:1] == ["api"]:
    p = [x for x in a[1:] if not x.startswith("-")][0]
    base, _, q = p.partition("?")
    q = "&".join(x for x in q.split("&") if x and not x.startswith(("per_page=", "page=")))
    f = os.path.join(os.environ["FAKE_GH_DIR"], re.sub(r"\\W", "_", base + ("?" + q if q else "")) + ".json")
    if os.path.exists(f):
        sys.stdout.write(open(f).read()); sys.exit(0)
sys.exit(1)
"""


class HookCase(unittest.TestCase):
    """A temp project directory with an optional settings file, and a fake `gh` that serves fixtures."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.project = os.path.join(self.dir.name, "proj")
        os.makedirs(os.path.join(self.project, ".claude"))
        self.bin = os.path.join(self.dir.name, "bin")
        self.fixtures = os.path.join(self.dir.name, "gh")
        os.makedirs(self.bin), os.makedirs(self.fixtures)
        gh = os.path.join(self.bin, "gh")
        with open(gh, "w") as f:
            f.write(FAKE_GH)
        os.chmod(gh, os.stat(gh).st_mode | stat.S_IXUSR)

    def settings(self, **kw):
        with open(os.path.join(self.project, ".claude", "conductor.json"), "w") as f:
            json.dump(kw, f)

    def gh_fixture(self, path, data):
        with open(os.path.join(self.fixtures, re.sub(r"\W", "_", path) + ".json"), "w") as f:
            json.dump(data, f)

    def run_hook(self, script, event, session=None, extra_env=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE_", "KIT_"))}
        env.update(CLAUDE_PROJECT_DIR=self.project, FAKE_GH_DIR=self.fixtures,
                   PATH=self.bin + os.pathsep + os.environ["PATH"], TMPDIR=self.dir.name)
        if session:
            env["CLAUDE_CODE_REMOTE_SESSION_ID"] = session
        env.update(extra_env or {})
        p = subprocess.run([sys.executable, "-B", os.path.join(HOOKS, script)], input=json.dumps(event),
                           capture_output=True, text=True, env=env, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def run_raw(self, script, stdin):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=self.project)
        p = subprocess.run([sys.executable, "-B", os.path.join(HOOKS, script)], input=stdin, capture_output=True,
                           text=True, env=env, timeout=60)
        return p.returncode, p.stdout, p.stderr


def denied(stdout):
    try:
        return json.loads(stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"
    except (ValueError, KeyError):
        return False
