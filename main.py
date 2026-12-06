#!/usr/bin/env python3
"""Deterministic entry runner using Python standard library only.

Copies the local entry.png into /output/entry.png, or into
$MAKEFUN_OUTPUT_DIR/entry.png when MAKEFUN_OUTPUT_DIR is set.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def resolve_output_dir() -> Path:
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    if env_dir:
        return Path(env_dir)
    return Path("/output")


def main() -> int:
    source = Path(__file__).resolve().parent / "entry.png"
    if not source.is_file():
        sys.stderr.write(f"Error: missing source image at {source}\n")
        return 1

    output_dir = resolve_output_dir()
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"

    if source.resolve() != destination.resolve():
        destination.write_bytes(source.read_bytes())

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
