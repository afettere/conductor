"""Shared helpers for the rules/skills tests (sub-issue B): paths, frontmatter, settings keys."""
import json
import re
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
RULES = KIT / "rules"
SKILLS = KIT / "skills"

# The settings keys a rule or skill may name: those of the example settings file (and the schema, once it exists).
def known_keys():
    keys = set(json.loads((KIT / "config" / "conductor.example.json").read_text(encoding="utf-8")))
    schema = KIT / "config" / "conductor.schema.json"
    if schema.exists():
        keys |= set(json.loads(schema.read_text(encoding="utf-8")).get("properties", {}))
    return keys


def parse_frontmatter(text):
    """Return (dict, error). A deliberately small parser: `key: value` lines between two `---` lines."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, "first line is not ---"
    try:
        end = lines[1:].index("---") + 1
    except ValueError:
        return None, "no closing ---"
    out = {}
    for n, line in enumerate(lines[1:end], start=2):
        if not line.strip():
            continue
        m = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if not m:
            return None, f"line {n} is not `key: value`: {line!r}"
        value = m.group(2).strip()
        if value[:1] in "\"'":
            if len(value) < 2 or value[-1] != value[0]:
                return None, f"line {n}: unterminated quote"
            value = value[1:-1]
        elif re.search(r":(\s|$)", value):
            return None, f"line {n}: unquoted value contains ': ' (quote it)"
        out[m.group(1)] = value
    return out, None


def kit_text_files(*folders):
    for folder in folders:
        if not folder.exists():
            continue
        for p in sorted(folder.rglob("*")):
            if p.is_file() and p.suffix not in {".pyc", ".png", ".jpg", ".gif"} and "__pycache__" not in p.parts:
                yield p
