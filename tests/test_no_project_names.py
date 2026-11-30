"""This repository is public and generic: nothing in it may name a project that uses it, its people or its private
infrastructure, and nothing may carry a real session, trigger, page or decision id. A project supplies all of that
through its settings file, `.claude/conductor.json`. CI runs this on every push, with a secret scan.

Two kinds of entry:
- PATTERNS: shapes of private data (ids, links, email addresses), kept as regular expressions.
- PRIVATE_NAMES: names that must not appear, kept only as SHA-256 hashes so the list itself names nobody. The text is
  lowercased and split into runs of letters and digits; every run of 1 to 3 adjacent words, joined with nothing between
  them, is hashed and compared ("The Ages", "the-ages" and "theages" all give "theages"). To add a name, add
  `sha(name)` printed by `python3 -c "import hashlib;print(hashlib.sha256(b'<name, lowercase, no spaces>').hexdigest())"`.
"""
import hashlib
import re
import unittest

from _kit import KIT

SELF = "tests/test_no_project_names.py"

PATTERNS = [
    ("email address", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")),
    ("claude.ai page link", re.compile(r"claude\.ai/(?:artifact|code/artifact)/(?!REPLACE_ME)[A-Za-z0-9-]{6,}")),
    ("claude.ai session link", re.compile(r"claude\.ai/code/(?:session|cse)_(?!\{)[A-Za-z0-9]{6,}")),
    ("scheduled task id", re.compile(r"\btrig_[A-Za-z0-9]{8,}")),
    ("environment id", re.compile(r"\benv_[A-Za-z0-9]{8,}")),
    ("decision id", re.compile(r"\bD[0-9]{2,}[a-z]?\b")),
    ("hosting name", re.compile(r"\b(?:fly\.dev|fly\.io|flyctl|hetzner|supabase\.co)\b", re.I)),
]

# A long id-shaped token (as in session_01..., cse_01...) is real unless it is an obvious fixture: few distinct
# characters (01AAAA..., 01Cccc...) or a run of the alphabet (01Abcdefgh...).
LONG_ID = re.compile(r"\b(?:session_|cse_|session_local_)?01([A-Za-z0-9]{20,})\b")
ALPHABET = "abcdefghijklmnopqrstuvwxyz"

def sha(name):
    return hashlib.sha256(name.encode("utf-8")).hexdigest()


# Names that must not appear, as hashes; each comment says only what kind of name it is.
PRIVATE_NAMES = {
    "9c2a51da2a75ecadf464dc104e4b6e324f168eb9bd3c30acefe785c35862e26e",  # project
    "ac6f1f4127470abd2f7b614d650a128f030bce2a7dcb03fa1acc99e156d04d05",  # project
    "fd4aaf9b8dc0cf9f29c36ec9415e05ab3690e7ed5b2a897b29fd90925da427fc",  # project
    "cbb41f2c1d3c47684716c65ce9d79c5e7c5c14e7fd4768c8439d692b62fedd41",  # project
    "5deb9b22d6d8291e870b5c88e5b00539cd334ca1b59c3602937e7e8c40a07370",  # project
    "dcbefc30a2e9e27ba1d52a57eff83a2c58500a032bf2b72a2da3db1c4f01508b",  # project
    "d979885447a413abb6d606a5d0f45c3b7809e6fde2c83f0df3426f1fc9bfed97",  # person
    "40903c59d19feef1d67c455499304c194ebdec82df78790c3ceaac92bd1d84be",  # person
    "ddc442e33c77d77a7082d9e5f3e35d159f63610cb02955f0ee254fa6835145a9",  # person
    "8bdb247a2a76e166450e193f185f0deeceedee6550589de2cd964e7ce36c9de6",  # game term
    "28c9483d0805aa42d0bfe2feab26d4fb95dd995b6412faecb40267182415d271",  # engine
    "1f638585a31a1b1a08f5f671a81bce446e48a7648b34d467f4461692fc0aad49",  # machine
    "514061214461fe12b031e0dbc4e2723ac31a41a05e70512fda49a5d4e39d9084",  # server
    "4d7594e57f7d03f35ede2d316cda4cdb7df66b28963738e836a2f16d9fc9eb4d",  # database
    "294aa8d75483b8331e3ba6a7f24aea15202747f36de65197e7bc6194880b2558",  # host
}


def is_fixture(tail):
    low = tail.lower()
    return len(set(low)) <= 3 or low[:20] in ALPHABET


def private_name_hits(line):
    words = re.findall(r"[a-z0-9]+", line.lower())
    hits = set()
    for i in range(len(words)):
        for n in (1, 2, 3):
            if i + n <= len(words):
                joined = "".join(words[i:i + n])
                if sha(joined) in PRIVATE_NAMES:
                    hits.add(joined)
    return hits


def violations(text):
    found = []
    for n, line in enumerate(text.split("\n"), start=1):
        for label, pat in PATTERNS:
            if pat.search(line):
                found.append((n, label, line.strip()[:100]))
        for m in LONG_ID.finditer(line):
            if not is_fixture(m.group(1)):
                found.append((n, "session-like id", line.strip()[:100]))
        for hit in private_name_hits(line):
            found.append((n, "private name (hash " + sha(hit)[:8] + ")", line.strip()[:100]))
    return found


def repo_text_files():
    for p in sorted(KIT.rglob("*")):
        rel = p.relative_to(KIT).as_posix()
        if not p.is_file() or rel == SELF or rel.startswith(".git/") or "__pycache__" in p.parts:
            continue
        if p.suffix in {".pyc", ".png", ".jpg", ".gif", ".ico"}:
            continue
        yield p, rel


class TheMatcherWorks(unittest.TestCase):
    def test_shapes_are_caught(self):
        for line in ["write to someone@example.org", "https://claude.ai/artifact/AbCdEf123456",
                     "https://claude.ai/code/session_01Kq4zR8mWp2Tn6Xv9Bj3Ld7", "trig_01Zx8Pq3Rm7Tk2Wv5Ny",
                     "env_01Hb6Qs9Tw2Mx4Pk7Rz", "as decided in D4217c", "deploy with flyctl",
                     "session_01Q7rT2mXk9LpZb4WcNv8Hs3"]:
            with self.subTest(line):
                self.assertNotEqual(violations(line), [])

    def test_fixtures_and_placeholders_pass(self):
        for line in ["session_01AAAAAAAAAAAAAAAAAAAAAAAA", "cse_01Abcdefghijklmnopqrstuv", "01Ccccccccccccccccccccccc",
                     "https://claude.ai/artifact/REPLACE_ME", "claude.ai/code/session_{A}", "records are D<issue>.md",
                     "fly the flag", "issue #401 and pull request #420", "the owner's decision"]:
            with self.subTest(line):
                self.assertEqual(violations(line), [])

    def test_private_names_match_across_spacing_and_case(self):
        global PRIVATE_NAMES
        saved = PRIVATE_NAMES
        PRIVATE_NAMES = {sha("acmewidgets")}
        try:
            for line in ["Acme Widgets", "acme-widgets", "the acmewidgets repo", "ACME_WIDGETS"]:
                self.assertTrue(private_name_hits(line), line)
            self.assertFalse(private_name_hits("acme and widgets"))
        finally:
            PRIVATE_NAMES = saved


class TheRepositoryIsGeneric(unittest.TestCase):
    def test_no_private_or_project_specific_text(self):
        bad = []
        for path, rel in repo_text_files():
            for n, label, line in violations(path.read_text(encoding="utf-8", errors="replace")):
                bad.append(f"{rel}:{n} [{label}] {line}")
        self.assertEqual(bad, [], "private or project-specific text in the plugin:\n" + "\n".join(bad))

    def test_the_hash_list_is_not_empty(self):
        self.assertGreaterEqual(len(PRIVATE_NAMES), 5)


if __name__ == "__main__":
    unittest.main()
