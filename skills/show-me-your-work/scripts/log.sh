#!/usr/bin/env bash
# Add one row to a show-me-your-work decision log (tab-separated).
# Usage: log.sh <logfile> <phase> <decision> <why> <evidence> <result>
# Adapted from pstack by Lauren Tan (poteto), MIT licence: see skills/PSTACK_NOTICE.md in the plugin.
set -euo pipefail

if [ "$#" -ne 6 ]; then
	printf 'usage: log.sh <logfile> <phase> <decision> <why> <evidence> <result>\n' >&2
	exit 1
fi

logfile="$1"
shift

logdir="$(dirname "$logfile")"
if [ -n "$logdir" ] && [ "$logdir" != "." ] && [ ! -d "$logdir" ]; then
	mkdir -p "$logdir"
fi

# Append with >>, never >: if the size test is wrong for a log that exists, the cost is one stray header line.
if [ ! -s "$logfile" ]; then
	printf 'ts\tphase\tdecision\twhy\tevidence\tresult\n' >> "$logfile"
fi

# The owner reads times in the time zone of the project's settings key `time_zone` (.claude/conductor.json).
# Without that file or key the machine's own clock and zone are used; the time is read, never estimated.
zone=""
settings="${CLAUDE_PROJECT_DIR:-.}/.claude/conductor.json"
if [ -f "$settings" ] && command -v python3 >/dev/null 2>&1; then
	zone="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("time_zone") or "")' "$settings" 2>/dev/null || true)"
fi
if [ -n "$zone" ]; then
	ts="$(TZ="$zone" date +%Y-%m-%dT%H:%M%:z)"
else
	ts="$(date +%Y-%m-%dT%H:%M%:z)"
fi
# Keep each cell on one line, and quote a cell a spreadsheet would read as a formula (=, +, -, @), so text taken from
# pull request titles or file names can't run when the log is opened in a spreadsheet.
clean() {
	local v
	v=$(printf '%s' "$1" | tr '\t\n\r' '   ')
	case "$v" in
		=*|+*|-*|@*) printf "'%s" "$v" ;;
		*) printf '%s' "$v" ;;
	esac
}
printf '%s\t%s\t%s\t%s\t%s\t%s\n' \
	"$ts" "$(clean "$1")" "$(clean "$2")" "$(clean "$3")" "$(clean "$4")" "$(clean "$5")" \
	>> "$logfile"
