"""The scenario library, compiled from scenarios/**/*.yaml by tools/build_library.py."""

import json
from functools import lru_cache
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "library" / "scenarios.json"


@lru_cache(maxsize=1)
def all_scenarios() -> dict:
    return json.loads(PATH.read_text())


def get(slug: str) -> dict | None:
    return all_scenarios().get(slug)


def for_week(week: int) -> list:
    return sorted((slug, s) for slug, s in all_scenarios().items() if s["week"] == week)
