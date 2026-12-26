# Contributing

Contributions that improve skill clarity, portability, or test coverage are welcome.

## Guidelines

1. **Keep skills portable:** Never include personal names, emails, absolute user-home workstation paths, private vault references, or secrets.
2. **Use Python stdlib only:** Bundled helper scripts and tests must run on Python 3.12+ without external dependencies.
3. **Validate before opening a PR:** Run the structural validator and all bundled unit tests with bytecode generation disabled:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 skills/skill-creator/scripts/quick_validate.py --json skills/<skill-name>
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s skills/skill-creator/tests
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s skills/skill-auditor/tests
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s skills/architecture-spine/tests
```

4. **Keep changes focused:** One logical improvement or skill update per pull request.
