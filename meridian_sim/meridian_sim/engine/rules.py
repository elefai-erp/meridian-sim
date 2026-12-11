"""Pure simulation rules: calendar, scoring and appraisal bands.

No frappe imports, so CI can test these without a bench.
"""

import json

TOTAL_WEEKS = 12
GRACE_DAYS = 7  # after week 12, before the final appraisal is generated
TASK_DAYS = 7  # a task is "on time" within this many days of release
PASS_SCORE = 60  # below this, the scenario's consequence surfaces

IDLE_DAYS = 3  # no activity for this long starts the reminders
IDLE_REPEAT_HOURS = 48  # then one every two days until they do something
MIN_GAP_HOURS = 24  # never more than one deadline or inactivity reminder a day
DUE_SOON_HOURS = 48
SEND_HOURS = range(9, 20)  # site time

# Master document weights.
WEIGHTS = {
    "accuracy": 25,
    "ownership": 20,
    "responsiveness": 15,
    "communication": 15,
    "analytical": 15,
    "ai_usage": 10,
}
# Responsiveness is measured from timestamps, never judged by the AI.
AI_DIMENSIONS = tuple(d for d in WEIGHTS if d != "responsiveness")


def reminder_due(week, last_week_emailed, days_idle, hours_since_reminder, due_soon, open_tasks):
    """Which email, if any, a student should get now: "week", "due", "idle" or None.

    Week 1 is covered by the enrolment email. `hours_since_reminder` is None if
    none was ever sent.
    """
    if week > max(last_week_emailed, 1):
        return "week"
    if hours_since_reminder is not None and hours_since_reminder < MIN_GAP_HOURS:
        return None
    if due_soon:
        return "due"
    if open_tasks and days_idle >= IDLE_DAYS and (
            hours_since_reminder is None or hours_since_reminder >= IDLE_REPEAT_HOURS):
        return "idle"
    return None


def week_for(days_since_start: int) -> int:
    return max(1, min(TOTAL_WEEKS, days_since_start // 7 + 1))


def is_finished(days_since_start: int) -> bool:
    return days_since_start >= TOTAL_WEEKS * 7 + GRACE_DAYS


def responsiveness(days_taken: float) -> int:
    """100 within the task window, then minus 10 a day, floor 20."""
    if days_taken <= TASK_DAYS:
        return 100
    return max(20, round(100 - (days_taken - TASK_DAYS) * 10))


def overall(scores: dict) -> int:
    return round(sum(scores.get(d, 0) * w for d, w in WEIGHTS.items()) / 100)


def band(score: int) -> str:
    if score >= 80:
        return "Exceeds Expectations"
    if score >= PASS_SCORE:
        return "Meets Expectations"
    return "Below Expectations"


def extract_json(text: str) -> dict:
    """The first JSON object in a model reply (tolerates code fences and prose)."""
    start = (text or "").find("{")
    if start < 0:
        raise ValueError("no JSON object in AI reply")
    obj, _ = json.JSONDecoder().raw_decode(text[start:])
    if not isinstance(obj, dict):
        raise ValueError("AI reply is not a JSON object")  # noqa: TRY004 - one error type for callers
    return obj


def _clamp(value) -> int:
    return max(0, min(100, round(float(value))))


def _text_list(value, limit=6) -> list:
    if isinstance(value, str):
        value = [value]
    return [str(v)[:600] for v in (value or [])][:limit]


def parse_assessment(reply: str, days_taken: float) -> dict:
    """Validate the AI's marking. Raises ValueError if a score is missing."""
    data = extract_json(reply)
    raw = data.get("scores") or {}
    missing = [d for d in AI_DIMENSIONS if d not in raw]
    if missing:
        raise ValueError(f"AI reply is missing scores: {', '.join(missing)}")
    scores = {d: _clamp(raw[d]) for d in AI_DIMENSIONS}
    scores["responsiveness"] = responsiveness(days_taken)
    total = overall(scores)
    # A wrong answer must not pass on style and speed alone.
    if scores["accuracy"] < 40:
        total = min(total, PASS_SCORE - 1)
    return {
        "scores": scores,
        "overall": total,
        "summary": str(data.get("summary") or "")[:1500],
        "strengths": _text_list(data.get("strengths")),
        "gaps": _text_list(data.get("gaps")),
        "next_steps": _text_list(data.get("next_steps")),
    }


def aggregate(tasks: list) -> dict:
    """Final scores across every released task; unanswered tasks count as zero.

    Each item is the stored assessment dict, or None if never assessed.
    """
    n = len(tasks) or 1
    scores = {d: round(sum((t or {}).get("scores", {}).get(d, 0) for t in tasks) / n) for d in WEIGHTS}
    total = round(sum((t or {}).get("overall", 0) for t in tasks) / n)
    return {
        "scores": scores,
        "overall": total,
        "band": band(total),
        "released": len(tasks),
        "completed": sum(1 for t in tasks if t),
        "passed": sum(1 for t in tasks if t and t.get("overall", 0) >= PASS_SCORE),
    }
