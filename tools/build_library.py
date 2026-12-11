#!/usr/bin/env python3
"""Compile scenarios/**/*.yaml into the app's library/scenarios.json.

Usage: python3 tools/build_library.py          write the file
       python3 tools/build_library.py --check  fail if it is out of date
"""
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "meridian_sim" / "meridian_sim" / "library" / "scenarios.json"


def build() -> str:
    library = {
        path.stem: yaml.safe_load(path.read_text())
        for path in sorted((ROOT / "scenarios").rglob("*.yaml"))
    }
    return json.dumps(library, indent=1, ensure_ascii=False, sort_keys=True, default=str) + "\n"


if __name__ == "__main__":
    content = build()
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != content:
            sys.exit("library/scenarios.json is out of date: run python3 tools/build_library.py")
        print("library up to date")
    else:
        OUT.write_text(content)
        print(f"wrote {OUT.relative_to(ROOT)}")
