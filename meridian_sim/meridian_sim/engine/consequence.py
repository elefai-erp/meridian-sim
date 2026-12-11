"""The consequence engine: mistakes compound silently and surface weeks later.

A scenario's consequence arrives in its `surfaces_week` unless the student has
already handled the task with a passing score.
"""

import frappe

from meridian_sim.engine import library, rules


def surface_due(instance: str, week: int):
    tasks = frappe.get_all(
        "Sim Task",
        filters={"instance": instance, "consequence_done": 0},
        fields=["name", "scenario", "status", "score", "week"],
    )
    for task in tasks:
        scenario = library.get(task.scenario)
        cons = (scenario or {}).get("consequence")
        if not cons or week < cons["surfaces_week"] or week <= task.week:
            continue
        # Submitted but not yet marked: wait for the score before deciding.
        if task.status in ("Submitted", "Marking Failed"):
            continue
        if not (task.status == "Assessed" and (task.score or 0) >= rules.PASS_SCORE):
            _surface(instance, cons["message"])
        frappe.db.set_value("Sim Task", task.name, "consequence_done", 1)


def _surface(instance, message):
    from meridian_sim.engine.story_clock import send_email

    send_email(instance, message["from"], message["subject"], message["body"])


def evaluate_due_checks():
    """Daily scheduler entry point (hooks.scheduler_events)."""
    if not frappe.db.table_exists("Sim Task"):
        return
    for inst in frappe.get_all("Sim Instance", filters={"status": "Active"},
                               fields=["name", "sim_week"]):
        surface_due(inst.name, inst.sim_week or 1)
