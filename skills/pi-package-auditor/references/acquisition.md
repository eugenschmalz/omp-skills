# Source-Specific Acquisition

Read only the subsection needed for the selected source. Acquisition is not installation or code execution.
Use this recipe after the host rules permit the requested public retrieval. Private/custom hosts, authentication,
proxy/custom-CA inputs, and credential use require approval for the exact boundary.

Resolve only required tools (`python3` and `npm` for npm; `git` for Git), record their versions, and do not install
missing tooling. If Pi's `npmCommand` wrapper is already known, record its parity with the audit toolchain; do not
read personal settings to discover it. Unknown parity is a limitation, blocking only when material to the decision.

Resolve the skill root and every quoted sentinel before use. Create one temporary audit root, not one per phase.
Use separate bounded tool calls for metadata, packing, and verification; stop on a failed required command.
Shell variables/functions do not persist across tool calls: re-supply the recorded root, exact inputs, and clean
wrapper definition in each call without recreating the root. Set a tool timeout for every network call.

## npm Registry Source

```bash
audit_dir="$(mktemp -d)"
skill_root='RESOLVED_SKILL_ROOT'
spec='NAME@EXACT.VERSION'
registry_url='APPROVED_PUBLIC_REGISTRY_URL'
mkdir -p "$audit_dir/home" "$audit_dir/tmp" "$audit_dir/npm-cache"
: > "$audit_dir/npm-userconfig"
: > "$audit_dir/npm-globalconfig"

npm_clean() {
  env -i \
    HOME="$audit_dir/home" \
    PATH="$PATH" \
    TMPDIR="$audit_dir/tmp" \
    NPM_CONFIG_CACHE="$audit_dir/npm-cache" \
    NPM_CONFIG_USERCONFIG="$audit_dir/npm-userconfig" \
    NPM_CONFIG_GLOBALCONFIG="$audit_dir/npm-globalconfig" \
    NPM_CONFIG_AUDIT=false \
    NPM_CONFIG_FUND=false \
    NPM_CONFIG_UPDATE_NOTIFIER=false \
    "$@"
}

(
  cd "$audit_dir" || exit 2
  npm_clean npm view "$spec" name version description license author maintainers time repository homepage bugs \
    deprecated dist files bin exports type engines os cpu libc packageManager scripts dependencies \
    devDependencies peerDependencies peerDependenciesMeta optionalDependencies bundledDependencies pi \
    --registry "$registry_url" --json > "$audit_dir/npm-view.json"
)

(
  cd "$audit_dir" || exit 2
  npm_clean npm pack "$spec" --registry "$registry_url" --ignore-scripts \
    --pack-destination "$audit_dir" --json > "$audit_dir/npm-pack.json"
)

python3 "$skill_root/scripts/verify_and_extract_npm_pack.py" \
  --view-json "$audit_dir/npm-view.json" \
  --pack-json "$audit_dir/npm-pack.json" \
  --extract-dir "$audit_dir/extracted"
```

Triage may stop after metadata; do not pack solely to complete a comparison template. For an audit, inspect the
extracted manifest as well as registry metadata. Run public npm commands from the audit root through `npm_clean`:
it isolates home/cache/config and drops inherited npm, proxy, authentication, and custom-CA variables. If these
inputs are required, ask rather than restoring the ambient environment silently.

The bundled guard checks view/pack identity and integrity metadata, canonical `package/` layout, member/file/size
limits, duplicate and parent-file collisions, and rejects traversal, links, devices, FIFOs, and other non-regular
entries. Extraction uses a new destination without restoring archive permissions. Registry SRI establishes a byte
match, not publisher identity or source correspondence. A guard refusal blocks this acquisition path, not proof
of malware; do not bypass its default limits without explicit approval. Do not run `npm install` or package scripts
during initial inspection. Report the temporary path rather than deleting it unprompted.

## Git Source

For a branch/tag require an exact full ref such as `refs/tags/v1.2.3`. The default unauthenticated flow accepts only
a validated public `https://` URL without embedded user information. Reject `ext::`, `file://`, `git://`, scp-style,
option-looking, and unknown remote-helper inputs; use the local flow for local paths. SSH, private repositories,
authentication, and required proxy/custom-CA state need explicit approval.

```bash
audit_dir="$(mktemp -d)"
repo_url='EXACT_REPOSITORY_URL'
ref='EXACT_FULL_REF'
mkdir -p "$audit_dir/home" "$audit_dir/tmp"

git_clean() {
  env -i \
    HOME="$audit_dir/home" \
    PATH="$PATH" \
    TMPDIR="$audit_dir/tmp" \
    GIT_TERMINAL_PROMPT=0 \
    GCM_INTERACTIVE=never \
    GIT_ASKPASS=/bin/false \
    SSH_ASKPASS=/bin/false \
    GIT_CONFIG_GLOBAL=/dev/null \
    GIT_CONFIG_SYSTEM=/dev/null \
    GIT_CONFIG_NOSYSTEM=true \
    GIT_SSH_COMMAND='ssh -F /dev/null -o BatchMode=yes -o IdentitiesOnly=yes -o IdentityAgent=none -o ConnectTimeout=5' \
    "$@"
}

git_clean git -C "$audit_dir" ls-remote --exit-code "$repo_url" "$ref" "${ref}^{}" > "$audit_dir/ls-remote.txt"
git_clean git -C "$audit_dir" init --quiet repo
git_clean git -C "$audit_dir/repo" remote add origin "$repo_url"
git_clean git -C "$audit_dir/repo" fetch --quiet --depth 1 origin "$ref"
```

Inspect bounded `ls-remote` output: use the peeled `^{}` object for annotated tags, otherwise the unique exact-ref
object. If given a full commit SHA, skip `ls-remote` and fetch that SHA directly; a server refusal is `needs-review`.
Before checkout, compare the fetched commit with the recorded object; a mismatch stops this path.

```bash
remote_object='RECORDED_REMOTE_OBJECT_SHA'
expected_commit="$(git_clean git -C "$audit_dir/repo" rev-parse --verify "${remote_object}^{commit}")" || exit 2
fetched_commit="$(git_clean git -C "$audit_dir/repo" rev-parse --verify 'FETCH_HEAD^{commit}')" || exit 2
test "$fetched_commit" = "$expected_commit" || exit 2
git_clean git -C "$audit_dir/repo" checkout --detach --quiet "$expected_commit" || exit 2
test "$(git_clean git -C "$audit_dir/repo" rev-parse HEAD)" = "$expected_commit" || exit 2
git_clean git -C "$audit_dir/repo" ls-files -s > "$audit_dir/git-index.txt"
```

Inspect the bounded Git index before content reads. Mode `120000` is a symlink and `160000` a gitlink/submodule;
do not follow links or initialize submodules. Record uninspected boundaries and resolve only those material to the
selected exposure with explicit approval. An ambiguous/moving ref, absent object, or required unapproved
credentials keeps this acquisition path at `needs-review`. Do not run setup scripts.

## URL, Single-File, and Local Sources

Record redirect/final hosts for repository URLs and route accepted repositories through the Git rules above;
HTTP-only transport is not the default approved Git flow. Reject URL-embedded credentials. Arbitrary file/tarball
URLs require a user-approved exact URL and expected checksum, plus safe extraction; otherwise `needs-review`.

Single-file/no-manifest sources can be inspected directly; report the missing manifest without inventing one.
For local packages, resolve the real path, inventory symlinks before content reads, reject scope escapes or ask
before each resolved external boundary. Inspect in place without mutation unless a temporary copy was requested.
Record `HEAD` and targeted `git status` when Git-backed, plus fingerprints of inspected files including dirty or
untracked reachable files; otherwise hash the manifest and inspected closure. Compare before/after evidence.
Source changes invalidate affected claims and dependent reachability, not automatically every unrelated finding.
