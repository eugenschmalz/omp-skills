# Security Policy

## Scope and Security Posture

All skills in this repository are designed to be portable, self-contained, and safe to inspect:

- **Minimal Python footprint:** Bundled scripts target Python 3.12+; `scout_audit.py` and `scout_spine.py` use stdlib only, and `quick_validate.py` requires only `PyYAML` for YAML frontmatter parsing.
- **Read-only scouts:** Discovery and audit scripts (`scout_audit.py`, `scout_spine.py`, `quick_validate.py`) inspect target paths read-only and do not make network requests.
- **Zero-secret posture:** This repository contains no credentials, tokens, `.env` files, personal workstation paths, or private session data.

## Reporting a Vulnerability

If you discover a security issue (such as path traversal, unsafe subprocess handling, or accidental secret/PII exposure):

1. **Do not** post sensitive details or exploit payloads in a public issue.
2. Use GitHub's private vulnerability reporting (**Security -> Advisories -> Report a vulnerability**) on this repository.
3. Include the affected skill path, reproduction steps, and expected vs. observed behavior.
