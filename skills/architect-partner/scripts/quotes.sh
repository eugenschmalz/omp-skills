#!/usr/bin/env bash
# quotes.sh - serialized operations on a project QUOTES.md (architect-partner).
# WHY: 2-3 parallel sessions appending to one quote book collide on numbers.
# ALL QUOTES.md writes MUST go through this script: flock-serialized, atomic,
# numbering taken as max+1 over entries and retired-ID markers (gaps stay stable).
# After a successful add, run guard.sh approve for the project dir.
# Usage:
#   quotes.sh DIR add 'SECTION TITLE' 'quote text' ['annotation']
#   quotes.sh DIR next    # next free quote number (max + 1)
#   quotes.sh DIR check   # report: entry count, max number, duplicate numbers
#   quotes.sh DIR remove ID APPROVAL_REF  # remove one unreferenced single-line entry
# Exit codes: 0 ok, 1 usage error, 2 lock/verify failure.
set -uo pipefail

DIR="${1:-}"; OP="${2:-}"
if [ -z "$DIR" ] || [ -z "$OP" ] || [ ! -f "$DIR/QUOTES.md" ]; then
  echo "usage: quotes.sh DIR add|next|check|remove [args]; DIR must contain QUOTES.md" >&2
  exit 1
fi
Q="$DIR/QUOTES.md"; LOCK="$DIR/.quotes.lock"

next_number() {
  { grep -oE '^[0-9]+\.' "$Q" | tr -d '.'
    sed -nE 's/^<!-- retired quote id: ([0-9]+) -->$/\1/p' "$Q"
  } | sort -n | tail -1
}

case "$OP" in
next)
  exec 200>"$LOCK" || exit 2; flock -x 200 || exit 2
  echo $(( $(next_number) + 1 ))
  ;;
add)
  SECTION="${3:-}"; TEXT="${4:-}"; ANNO="${5:-}"
  if [ -z "$SECTION" ] || [ -z "$TEXT" ]; then
    echo "usage: quotes.sh DIR add 'SECTION TITLE' 'quote text' ['annotation']" >&2
    exit 1
  fi
  exec 200>"$LOCK" || exit 2; flock -x 200 || { echo "lock failed" >&2; exit 2; }
  N=$(( $(next_number) + 1 ))
  [ -n "$ANNO" ] && ENTRY="$N. ($ANNO) ${TEXT}" || ENTRY="$N. ${TEXT}"
  TMP="$(mktemp "$DIR/.quotes.XXXXXX")" || exit 2
  if grep -qxF "## $SECTION" "$Q"; then
    # insert the entry as the LAST entry of the existing section
    awk -v sec="## $SECTION" -v entry="$ENTRY" '
      { lines[NR] = $0 }
      END {
        n = NR
        while (n > 0 && lines[n] == "") n--
        insec = 0
        for (i = 1; i <= n; i++) {
          if (insec && lines[i] ~ /^## /) { print entry; print ""; insec = 0 }
          print lines[i]
          if (lines[i] == sec) insec = 1
        }
        if (insec) { print ""; print entry }
      }' "$Q" > "$TMP"
  else
    # new section at EOF (trailing blanks normalized to exactly one)
    awk '{ lines[NR] = $0 } END {
        n = NR
        while (n > 0 && lines[n] == "") n--
        for (i = 1; i <= n; i++) print lines[i]
      }' "$Q" > "$TMP"
    printf '\n## %s\n\n%s\n' "$SECTION" "$ENTRY" >> "$TMP"
  fi
  if [ "$(grep -cE "^${N}\. " "$TMP")" -ne 1 ]; then
    echo "verify failed (number ${N} not unique), nothing written" >&2; rm -f "$TMP"; exit 2
  fi
  if ! mv "$TMP" "$Q"; then echo "write failed" >&2; rm -f "$TMP"; exit 2; fi
  echo "added ${N} under '## ${SECTION}' - now run: guard.sh approve ${DIR} QUOTES.md \"ref\""
  ;;
remove)
  ID="${3:-}"; REF="${4:-}"
  if [ "$#" -ne 4 ] || [[ ! "$ID" =~ ^[1-9][0-9]*$ ]] || [[ ! "$REF" =~ [^[:space:]] ]]; then
    echo "usage: quotes.sh DIR remove positive-ID approval-ref" >&2; exit 1
  fi
  exec 200>"$LOCK" || exit 2; flock -x 200 || exit 2
  ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)" || exit 2
  MAN="$DIR/.arch-guard/manifest"
  for file in QUOTES.md REF.md; do
    if [ ! -f "$MAN" ] || [ "$(awk -v f="$file" '$2 == f {n++} END {print n+0}' "$MAN")" -ne 1 ]; then
      echo "remove: guard must protect $file exactly once" >&2; exit 2
    fi
  done
  "$ROOT/guard.sh" check "$DIR" || { echo "remove: guard check failed" >&2; exit 2; }
  [ -f "$DIR/REF.md" ] || { echo "remove: REF.md missing" >&2; exit 2; }
  if [ "$(grep -cE "^${ID}\\." "$Q")" -ne 1 ] || ! grep -qE "^${ID}\\. " "$Q"; then
    echo "remove: ID missing, malformed, or ambiguous" >&2; exit 2
  fi
  if grep -Fqx "<!-- retired quote id: $ID -->" "$Q"; then
    echo "remove: ID already retired" >&2; exit 2
  fi
  if grep -Eq "\\[(U|Q):(${ID}|user-${ID})\\]" "$DIR/REF.md"; then
    echo "remove: ID remains referenced in REF.md" >&2; exit 2
  fi
  if [ "$(tail -c 1 "$Q" | od -An -tx1 | tr -d '[:space:]')" != 0a ]; then
    echo "remove: QUOTES.md must end with newline" >&2; exit 2
  fi
  TMPDIR_REMOVE="$(mktemp -d "$DIR/.quotes-remove.XXXXXX")" || exit 2
  cleanup_remove() {
    local f
    for f in QUOTES.md REF.md TZ.md SCENARIO.org; do
      [ ! -e "$TMPDIR_REMOVE/$f" ] || unlink -- "$TMPDIR_REMOVE/$f"
    done
    rmdir -- "$TMPDIR_REMOVE"
  }
  trap cleanup_remove EXIT
  cp -p -- "$Q" "$TMPDIR_REMOVE/QUOTES.md" || exit 2
  awk -v id="$ID" '$0 ~ ("^" id "\\. ") {print "<!-- retired quote id: " id " -->"; next} {print}' \
    "$Q" > "$TMPDIR_REMOVE/QUOTES.md" || exit 2
  cp -- "$DIR/REF.md" "$TMPDIR_REMOVE/REF.md" || exit 2
  for file in TZ.md SCENARIO.org; do
    if [ -f "$DIR/$file" ]; then cp -- "$DIR/$file" "$TMPDIR_REMOVE/$file" || exit 2; fi
  done
  "$ROOT/check-links.sh" "$TMPDIR_REMOVE" || { echo "remove: candidate link check failed" >&2; exit 2; }
  cmp -s -- "$DIR/REF.md" "$TMPDIR_REMOVE/REF.md" || { echo "remove: REF changed during check" >&2; exit 2; }
  "$ROOT/guard.sh" check "$DIR" || { echo "remove: guard changed during check" >&2; exit 2; }
  mv -- "$TMPDIR_REMOVE/QUOTES.md" "$Q" || exit 2
  echo "removed $ID; PENDING guard approval and final checks for ref: $REF"
  ;;
check)
  N=$(grep -oE '^[0-9]+\.' "$Q" | tr -d '.')
  echo "entries: $(printf '%s\n' "$N" | grep -c .), max: $(printf '%s\n' "$N" | sort -n | tail -1)"
  printf '%s\n' "$N" | sort -n | uniq -d | sed 's/^/DUPLICATE: /'
  ;;
*)
  echo "unknown op: $OP" >&2; exit 1
  ;;
esac
