# Optional Scanners and Runtime Checks

Load a subsection only when it can resolve a named material question or the user requested that measurement.
These recipes are not mandatory phases. Missing optional tools or metrics are not defects by themselves.
Higher-priority rules and existing approvals constrain every action; this reference grants no permission.

## Runtime and Overhead Measurement

Before execution, finish the static checks for identity, acquisition integrity, install behavior, and the code paths
that the proposed pilot will expose. List remaining runtime questions, controls, and any blocker. A positive final
installation verdict is not a prerequisite for an explicitly approved diagnostic pilot; however, a pilot must not
bypass an unresolved execution-safety blocker. Stop if a bounded safe execution path cannot be established.

`pi -e` loads executable code; it is temporary package use, not a security sandbox. A temporary `HOME` and disposable
project reduce accidental state coupling but do not prevent absolute-path access, network egress, or process
execution. For potentially hostile behavior require a separately approved, verified OS/container/VM isolation
boundary with appropriate filesystem, network, credentials, and process controls, or remain static-only. Never
install isolation tooling or start services automatically.

Use a temporary `HOME`, disposable project, and clean environment without personal Pi settings or credentials for
an approved pilot. Match baseline/candidate Pi version, environment, command, workload, and bounded timeout. A
factory/startup probe may compare the documented local equivalent of
`pi --no-extensions --no-skills --no-prompt-templates --no-context-files --list-models` with the same command plus
`-e <exact-pinned-source>`; first verify that the installed Pi executes the intended lifecycle on that command.
Do not treat model listing as a per-turn benchmark.

Record only decision-relevant metrics: exit status, wall time/peak RSS when available, remaining child processes
or listeners, sandbox file changes, provider/model changes, or registered/active tool changes. Per-turn comparisons
need the same prompt/provider and separate approval for credentials/provider egress. Prompt caching, model, and
workload affect token costs: distinguish character counts and estimates from measured billed tokens. Report
unavailable metrics as unknown; block only when a specified requirement or material resource-risk path depends
on them. One successful run does not establish benign behavior. Do not perform unapproved cleanup mutations.

## Automated Scanners

Scanners supplement static review; they do not prove package safety. An already-installed scanner verified to run
locally without network/external verification may write solely under the audit root without a new approval unless
host rules require it. Network access, rule/database downloads, remote-model submissions, credentials, or writes
outside that root require explicit approval. Verify binary path, `--version`/`--help`, egress, and timeout. Store
large outputs in the audit root and read a bounded redacted summary.

For npm advisories, reject unapproved private registries, git/URL/file dependencies, and workspace escapes first.
`npm install --package-lock-only` is still an install operation: require approval and skip it when all installs
are forbidden. Resolve `audit_dir`, `registry_url`, and the clean `npm_clean` wrapper from the acquisition reference
in the same shell call; do not silently inherit personal settings.

```bash
extract_dir="$audit_dir/extracted/package"
if ! test -d "$extract_dir"; then
  echo 'Refusing npm dependency resolution without an extracted package directory' >&2
  exit 2
fi
if test -e "$extract_dir/.npmrc"; then
  echo 'Refusing npm dependency resolution with package-controlled .npmrc' >&2
  exit 2
fi
(
  cd "$extract_dir" || exit 2
  npm_clean npm install --package-lock-only --ignore-scripts --audit=false --fund=false \
    --registry "$registry_url" || exit 2
  npm_clean npm audit --package-lock-only --registry "$registry_url" \
    --json > "$audit_dir/npm-audit.json"
)
```

Inspect the lockfile for unexpected hosts, git/URL/file/workspace sources, native packages, and transitive
`hasInstallScript` indicators. Missing markers do not prove absence of lifecycle behavior. `npm audit` can exit
nonzero because of findings: interpret the result, not as a reason to retry the same command.

Use OSV only with locally verified syntax and approved egress:

```bash
osv_bin='RESOLVED_OSV_SCANNER'
"$osv_bin" scan source --recursive --format json \
  --output-file "$audit_dir/osv.json" "$extract_dir"
```

`--offline --offline-vulnerabilities` requires an existing offline database; downloading it needs approval.
For Gitleaks, redact output and bound execution:

```bash
gitleaks_bin='RESOLVED_GITLEAKS'
"$gitleaks_bin" dir "$extract_dir" --redact=100 --timeout 60 \
  --report-format json --report-path "$audit_dir/gitleaks.json"
```

Do not submit package content to TruffleHog/Semgrep unless installed help confirms an approved local-only,
no-verification mode or the user approved verification/rule-fetch/telemetry egress. External LLM security tools
also require explicit consent for transmitted code/context; do not launch another model as a routine audit phase.

Advisory scanners find known dependency issues, not arbitrary malicious extension behavior. Secret scanners have
false positives, including public OAuth client identifiers and fixtures. SAST may miss Pi-specific tool/provider
overrides and request rewriting. Record command, scope, egress, exit semantics, and only material findings. Skipped
optional scans remain limitations, not automatic `needs-review` reasons.
