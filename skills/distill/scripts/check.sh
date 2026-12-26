#!/usr/bin/env bash
# distill hard gate - facts-only discipline for distillate artifacts.
# usage: check.sh <distillate-file>
# Anchored verbatim quote (opinion-rule exemption only): a numbered FINDINGS
# item whose provenance label is QUOTE as the first token after the item
# number - the "..." / «...» spans on that item line, plus
# immediately following blockquote (>) continuation lines of that item. Opinion
# words inside those spans are reported as anchored notes, not failures; all
# other opinion wording fails. The exemption never applies to other gates
# (sections, provenance labels, session URIs), and shape/label validation
# never proves quote authenticity or factual truth.
set -uo pipefail

file="${1:-}"
if [[ -z "$file" || ! -f "$file" ]]; then
  echo "usage: check.sh <distillate-file>" >&2
  exit 2
fi

status=0
header='^[[:space:]]*(#+[[:space:]]*)?([0-9]+[.)][[:space:]]*)?'

# 1. required sections
require() {
  local label="$1"
  if ! grep -qiE "${header}($label)([[:space:]]|$)" "$file"; then
    echo "FAIL: missing section $label"
    status=1
  fi
}
require "REGISTRATION"
require "FLOW"
require "FINDINGS"
require "THREATS"
require "VERDICT"
require "REPRODUCTION"

# 1b. FINDINGS/THREATS structure must exist and be in order - fail closed so
# the provenance-label check (section 4) can never be silently skipped.
fs="$(grep -niE "${header}(FINDINGS)([[:space:]]|$)" "$file" | head -1 | cut -d: -f1)"
ts="$(grep -niE "${header}(THREATS)([[:space:]]|$)" "$file" | head -1 | cut -d: -f1)"
structure_ok=1
if [[ -z "$fs" || -z "$ts" || "$ts" -le "$fs" ]]; then
  echo "FAIL: FINDINGS/THREATS structure missing or misordered - provenance label check cannot run (fail closed)"
  status=1
  structure_ok=0
fi

# 2. session-internal URIs - die with the session, not reproduction
if grep -Eq '(agent:|artifact:|history:)//' "$file"; then
  echo "FAIL: session-internal URI - not reproduction:"
  grep -En '(agent:|artifact:|history:)//' "$file" | sed 's/^/  /'
  status=1
fi

# 3. hard opinion markers (unambiguous), scoped to non-quote text. Lines are
# scrubbed only inside anchored QUOTE spans (see header); line count is
# preserved so grep -n numbers still match the original file.
banned='\b(best|ideal|recommended|optimal|perfect|superior)'
all_hits="$(grep -EniE "$banned" "$file" || true)"
if command -v awk >/dev/null 2>&1; then
  if scrubbed="$(awk -v fs="${fs:-0}" -v ts="${ts:-0}" '
    function scrub(line, opener, closer,   out, i, rest, j) {
      out = ""
      while ((i = index(line, opener)) > 0) {
        rest = substr(line, i + length(opener))
        j = index(rest, closer)
        if (j == 0) { out = out line; return out }
        out = out substr(line, 1, i - 1) opener closer
        line = substr(rest, j + length(closer))
      }
      return out line
    }
    NR == fs { in_f = 1; print; next }
    NR == ts { in_f = 0; qblock = 0; print; next }
    {
      line = $0
      if (line ~ /^[[:space:]]*[0-9]+[.)]/) {
        qblock = (in_f && line ~ /^[[:space:]]*[0-9]+[.)][[:space:]]+QUOTE([^A-Za-z]|$)/)
        if (qblock) {
          line = scrub(line, "\"", "\"")
          line = scrub(line, "«", "»")
        }
        print line
        next
      }
      if (in_f && qblock && line ~ /^[[:space:]]*>/) { print ""; next }
      if (line !~ /^[[:space:]]*$/) qblock = 0
      print line
    }' "$file" 2>/dev/null)"; then
    plain_hits="$(printf '%s\n' "$scrubbed" | grep -EniE "$banned" || true)"
  else
    # If awk fails, fall back to the strict whole-file check (never fail open).
    plain_hits="$all_hits"
  fi
else
  plain_hits="$all_hits"
fi
anchored_hits=""
while IFS= read -r hit; do
  [[ -z "$hit" ]] && continue
  num="${hit%%:*}"
  if ! printf '%s\n' "$plain_hits" | grep -qE "^${num}:"; then
    anchored_hits+="$hit"$'\n'
  fi
done <<< "$all_hits"
if [[ -n "$anchored_hits" ]]; then
  echo "NOTE: opinion wording inside anchored QUOTE spans (opinion rule only; authenticity not proven):"
  printf '%s' "$anchored_hits" | sed 's/^/  /'
fi
if [[ -n "$plain_hits" ]]; then
  echo "FAIL: opinion wording (rewrite neutrally or anchor to a quote):"
  while IFS= read -r hit; do
    [[ -z "$hit" ]] && continue
    num="${hit%%:*}"
    if printf '%s\n' "$plain_hits" | grep -qE "^${num}:"; then
      printf '  %s\n' "$hit"
    fi
  done <<< "$all_hits"
  status=1
fi

# 4. every numbered FINDINGS item carries a provenance label
labels='QUOTE|OBSERVED|MEASURED|DERIVED|NOT FOUND'
if [[ $structure_ok -eq 1 ]]; then
  body="$(sed -n "$((fs+1)),$((ts-1))p" "$file")"
  unlabeled="$(echo "$body" | grep -E '^[[:space:]]*[0-9]+[.)]' | grep -EvE "$labels" | head -20 || true)"
  if [[ -n "$unlabeled" ]]; then
    echo "FAIL: FINDINGS items without provenance label (QUOTE/OBSERVED/MEASURED/DERIVED/NOT FOUND):"
    echo "$unlabeled" | sed 's/^/  /'
    status=1
  fi
fi

if [[ $status -eq 0 ]]; then echo "PASS"; fi
exit "$status"
