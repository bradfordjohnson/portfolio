#!/usr/bin/env python3
"""Sync external files defined in sync.toml into this repository."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
GITHUB_BLOB_RE = re.compile(
    r"^https://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+)/blob/(?P<ref>[^/]+)/(?P<path>.+)$"
)
GITHUB_HOSTS = {"raw.githubusercontent.com", "github.com", "api.github.com"}


def normalize_url(url: str) -> str:
    match = GITHUB_BLOB_RE.match(url)
    if match:
        return (
            f"https://raw.githubusercontent.com/"
            f"{match['owner']}/{match['repo']}/{match['ref']}/{match['path']}"
        )
    return url


def get_github_token() -> str | None:
    if token := os.environ.get("GITHUB_TOKEN"):
        return token.strip()

    env_local = REPO_ROOT / ".env.local"
    if env_local.is_file():
        for line in env_local.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key.strip() == "GITHUB_TOKEN":
                return value.strip().strip("'\"")

    if shutil.which("gh"):
        result = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()

    return None


def fetch_bytes(url: str, token: str | None) -> bytes:
    headers = {"User-Agent": "portfolio-sync/1.0"}
    host = urllib.parse.urlparse(url).hostname
    if token and host in GITHUB_HOSTS:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sync_file(source: str, dest: Path, token: str | None, dry_run: bool) -> str:
    url = normalize_url(source)
    remote_bytes = fetch_bytes(url, token)

    if dest.exists():
        if sha256(dest.read_bytes()) == sha256(remote_bytes):
            return "unchanged"
        status = "updated"
    else:
        status = "created"

    if not dry_run:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(remote_bytes)

    return status


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=REPO_ROOT / "sync.toml",
        help="Path to sync manifest (default: sync.toml)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Check for changes without writing files",
    )
    args = parser.parse_args()

    if not args.config.is_file():
        print(f"error: config file not found: {args.config}", file=sys.stderr)
        return 1

    config = tomllib.loads(args.config.read_text(encoding="utf-8"))
    entries = config.get("files", [])
    if not entries:
        print("No files configured in sync.toml.")
        return 0

    token = get_github_token()
    prefix = "[dry-run] " if args.dry_run else ""
    had_error = False

    for entry in entries:
        if entry.get("enabled", True) is False:
            continue

        source = entry["source"]
        dest_rel = entry["dest"]
        dest = REPO_ROOT / dest_rel

        try:
            status = sync_file(source, dest, token, args.dry_run)
            print(f"{prefix}{status:9s}  {dest_rel}")
        except urllib.error.HTTPError as err:
            had_error = True
            hint = ""
            if err.code in (401, 403, 404) and not token:
                hint = " (private repo? set GITHUB_TOKEN in env or .env.local)"
            print(f"error      {dest_rel}: HTTP {err.code}{hint}", file=sys.stderr)
        except Exception as err:  # noqa: BLE001
            had_error = True
            print(f"error      {dest_rel}: {err}", file=sys.stderr)

    return 1 if had_error else 0


if __name__ == "__main__":
    raise SystemExit(main())
