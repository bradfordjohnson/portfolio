#!/usr/bin/env bash
set -euo pipefail

SITE_DIR="$(cd "$(dirname "$0")/../fordjohnson.com" && pwd)"
rm -rf "$SITE_DIR/_site" "$SITE_DIR/.quarto"
