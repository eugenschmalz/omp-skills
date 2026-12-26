#!/usr/bin/env python3
"""Inspect OMP MCP configuration without executing servers or emitting secrets."""

import argparse
import json
import re
import shutil
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

PLACEHOLDER = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}")
PRIVACY = re.compile(r"/home/|~/|127\.0\.0\.1|localhost:|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|sk-|ghp_|Bearer\s", re.I)
SENSITIVE_KEY_RE = re.compile(r"secret|token|key|password|auth|credential|sk-|ghp_|bearer", re.I)
COMMON = {"type", "enabled", "timeout", "requestIdFormat", "instructions", "platforms", "auth", "oauth"}
STDIO = {"command", "args", "env", "cwd"}
HTTP = {"url", "headers"}


def load(path: Path, label: str, errors: list[str]) -> object:
    def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in items:
            if key in result:
                errors.append(f"{label}: duplicate JSON key")
            result[key] = value
        return result

    try:
        with path.open(encoding="utf-8") as source:
            return json.load(source, object_pairs_hook=pairs)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        errors.append(f"{label}: cannot read valid JSON")
        return None


def secret_fields(value: object, server: str, field: str, warnings: list[str]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, (dict, list)):
                secret_fields(item, server, str(key), warnings)
            elif not isinstance(item, str) or not PLACEHOLDER.fullmatch(item):
                warnings.append(f"server {server}: {field}.{key} contains a literal")
    elif isinstance(value, list):
        for item in value:
            secret_fields(item, server, field, warnings)
    elif not isinstance(value, str) or not PLACEHOLDER.fullmatch(value):
        warnings.append(f"server {server}: {field} contains a literal")


def inspect_servers(data: object, errors: list[str], warnings: list[str]) -> tuple[dict[str, object], dict[str, object], dict[str, bool]]:
    if not isinstance(data, dict) or not isinstance(data.get("mcpServers"), dict):
        errors.append("mcp: mcpServers must be an object")
        return {}, {}, {}
    servers = data["mcpServers"]
    summary: dict[str, object] = {}
    commands: dict[str, bool] = {}
    for name, config in servers.items():
        if not isinstance(config, dict):
            errors.append(f"server {name}: configuration must be an object")
            continue
        kind = config.get("type", "stdio")
        if not isinstance(kind, str) or kind not in ("stdio", "http", "sse"):
            errors.append(f"server {name}: unsupported transport")
            continue
        if kind == "sse":
            warnings.append(f"server {name}: legacy sse transport")
        for key in config:
            if key not in COMMON | (STDIO if kind == "stdio" else HTTP):
                errors.append(f"server {name}: unsupported key {key}")
        for key in ("enabled", "instructions"):
            if key in config and not isinstance(config[key], bool):
                errors.append(f"server {name}: {key} must be boolean")
        if "timeout" in config and (isinstance(config["timeout"], bool) or not isinstance(config["timeout"], (int, float)) or config["timeout"] < 0):
            errors.append(f"server {name}: invalid timeout")
        if "requestIdFormat" in config and config["requestIdFormat"] not in ("number", "string"):
            errors.append(f"server {name}: invalid requestIdFormat")
        if "platforms" in config and (not isinstance(config["platforms"], list) or not all(isinstance(x, str) for x in config["platforms"])):
            errors.append(f"server {name}: platforms must be an array of strings")
        required = "command" if kind == "stdio" else "url"
        if not isinstance(config.get(required), str) or not config[required]:
            errors.append(f"server {name}: missing or invalid {required}")
        for key in ("env", "headers", "auth", "oauth"):
            if key in config:
                if not isinstance(config[key], dict):
                    errors.append(f"server {name}: {key} must be an object")
                secret_fields(config[key], name, key, warnings)
        if kind == "stdio":
            command = config.get("command")
            if isinstance(command, str) and command:
                commands[name] = shutil.which(command) is not None
            args = config.get("args", [])
            if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
                errors.append(f"server {name}: args must be an array of strings")
            else:
                if any("@latest" in arg.lower() for arg in args):
                    warnings.append(f"server {name}: latest package is not pinned")
                if isinstance(command, str) and Path(command).name in ("npx", "uvx"):
                    packages = [arg for arg in args if not arg.startswith("-")]
                    if not packages or not re.search(r"(?:@[^@]+|==[^=]+)$", packages[0]) or "@latest" in packages[0].lower():
                        warnings.append(f"server {name}: package may be unpinned")
            if "cwd" in config and not isinstance(config["cwd"], str):
                errors.append(f"server {name}: cwd must be a string")
        else:
            url = config.get("url")
            if isinstance(url, str):
                try:
                    query = urlsplit(url).query
                    if query and any(SENSITIVE_KEY_RE.search(k) or SENSITIVE_KEY_RE.search(v) for k, v in parse_qsl(query, keep_blank_values=True)):
                        warnings.append(f"server {name}: URL query may contain a secret")
                except ValueError:
                    errors.append(f"server {name}: invalid URL")
        summary[name] = {"enabled": config.get("enabled") is True, "transport": kind}
    return servers, summary, commands


def inspect_catalog(data: object, label: str, servers: dict[str, object], errors: list[str], warnings: list[str]) -> set[str]:
    names: set[str] = set()
    if not isinstance(data, list):
        errors.append(f"{label}: catalog must be an array")
        return names
    for entry in data:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str) or not isinstance(entry.get("description"), str):
            errors.append(f"{label}: entry must have string name and description")
            continue
        name, description = entry["name"], entry["description"]
        if name in names:
            errors.append(f"{label}: duplicate name {name}")
        names.add(name)
        if name not in servers:
            errors.append(f"{label}: server {name} is not configured")
        elif isinstance(servers[name], dict) and servers[name].get("enabled") is True:
            errors.append(f"{label}: always-on server {name} is listed")
        if len(description) > 2000:
            errors.append(f"{label}: server {name} description exceeds 2000 characters")
        if not 220 <= len(description) <= 360 or "not for" not in description.lower():
            warnings.append(f"{label}: server {name} description needs review")
        if PRIVACY.search(description):
            errors.append(f"{label}: server {name} description contains private material")
    return names


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path.home() / ".omp" / "agent"
    parser.add_argument("--mcp-json", type=Path, default=base / "mcp.json")
    parser.add_argument("--active-catalog", type=Path, default=base / "skill-router-mcp.json")
    parser.add_argument("--parked-catalog", type=Path, default=base / "skill-router-mcp.parked.json")
    args = parser.parse_args()
    errors: list[str] = []
    warnings: list[str] = []
    paths = {"mcp": args.mcp_json, "active": args.active_catalog, "parked": args.parked_catalog}
    data = {label: load(path, label, errors) for label, path in paths.items()}
    servers, summary, commands = inspect_servers(data["mcp"], errors, warnings)
    active = inspect_catalog(data["active"], "active", servers, errors, warnings)
    parked = inspect_catalog(data["parked"], "parked", servers, errors, warnings)
    for name in sorted(active & parked):
        errors.append(f"server {name}: present in both catalogs")
    result = {
        "files": {label: path.is_file() for label, path in paths.items()},
        "tools": {"standard": {name: shutil.which(name) is not None for name in ("o2ctl", "npx", "uvx", "python3", "docker")}, "server_commands": commands},
        "servers": summary,
        "catalogs": {"active": len(active), "parked": len(parked)},
        "errors": errors,
        "warnings": warnings,
        "verdict": "fail" if errors else "warnings" if warnings else "clean",
    }
    print(json.dumps(result, ensure_ascii=True))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
