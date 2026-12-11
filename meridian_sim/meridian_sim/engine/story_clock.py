"""The story clock: releases each week's scenarios to every active student.

A student's week is counted from the instance start date. Releasing is
idempotent (one Sim Task per instance and scenario), so a missed or repeated
scheduler run is harmless.
"""

import frappe
from frappe.utils import add_to_date, date_diff, now_datetime, nowdate

from meridian_sim.engine import library, rules

SENDER_EMAILS = {
    "Priya Sharma": "priya.sharma@meridiantrading.in",
    "Rajan Mehta": "rajan.mehta@meridiantrading.in",
    "Kavita Reddy": "hr@meridiantrading.in",
    "Vikram Agarwal": "md@meridiantrading.in",
    "Suresh Electricals": "accounts@sureshelectricals.in",
    "HDFC Bank": "statements@hdfcbank.net.in",
}
STUDENT_EMAIL = "accounts@meridiantrading.in"


def sender_email(name: str) -> str:
    if name in SENDER_EMAILS:
        return SENDER_EMAILS[name]
    slug = "".join(c if c.isalnum() else "." for c in name.lower()).strip(".")
    return f"{slug}@example.in"


def send_email(instance, sender, subject, body):
    frappe.get_doc({
        "doctype": "Sim Email", "instance": instance, "folder": "Inbox",
        "sender": sender, "sender_email": sender_email(sender), "to_email": STUDENT_EMAIL,
        "subject": subject, "body": body, "received_at": now_datetime(),
    }).insert(ignore_permissions=True)


def send_chat(instance, sender, message):
    frappe.get_doc({
        "doctype": "Sim Chat Message", "instance": instance, "channel": sender,
        "direction": "In", "sender": sender, "message": message, "sent_at": now_datetime(),
    }).insert(ignore_permissions=True)


def deliver(instance, scenario):
    delivery = scenario["delivery"]
    for e in delivery.get("emails", []):
        send_email(instance, e["from"], e["subject"], e["body"])
    for c in delivery.get("chats", []):
        send_chat(instance, c["from"], c["message"])
    for d in delivery.get("documents", []):
        frappe.get_doc({
            "doctype": "Sim Document", "instance": instance, "title": d["title"],
            "category": d["category"], "dropped_by": d.get("from", "Rajan Mehta"),
            "dropped_at": now_datetime(), "description": d.get("description", ""),
            "content": d["content"],
        }).insert(ignore_permissions=True)
    if scenario["rajan"]["asked_probability"] != "low":
        send_chat(instance, "Rajan Mehta", scenario["rajan"]["advice"].strip())


def release_week(instance: str, week: int) -> int:
    """Release every scenario of `week` not yet given to this instance."""
    released = 0
    for slug, scenario in library.for_week(week):
        if frappe.db.exists("Sim Task", {"instance": instance, "scenario": slug}):
            continue
        deliver(instance, scenario)
        frappe.get_doc({
            "doctype": "Sim Task", "instance": instance, "scenario": slug,
            "title": scenario["title"], "week": week, "status": "Open",
            "released_at": now_datetime(),
            "due_at": add_to_date(now_datetime(), days=rules.TASK_DAYS),
        }).insert(ignore_permissions=True)
        released += 1
    return released


def advance(instance: str):
    """Bring one instance up to date with the calendar."""
    from meridian_sim.engine import consequence

    start = frappe.db.get_value("Sim Instance", instance, "start_date")
    days = max(0, date_diff(nowdate(), start))
    week = rules.week_for(days)
    for w in range(1, week + 1):
        release_week(instance, w)
    frappe.db.set_value("Sim Instance", instance, "sim_week", week)
    consequence.surface_due(instance, week)


def tick():
    """Hourly scheduler entry point (hooks.scheduler_events)."""
    from meridian_sim import appraisal, reminders

    if not frappe.db.table_exists("Sim Task"):
        return
    # Administrator's instance is a preview desk; it advances too.
    for inst in frappe.get_all("Sim Instance", filters={"status": "Active"},
                               fields=["name", "start_date"]):
        if not inst.start_date:
            continue
        try:
            advance(inst.name)
            if rules.is_finished(date_diff(nowdate(), inst.start_date)):
                appraisal.queue_final(inst.name)
            frappe.db.commit()
        except Exception:  # noqa: BLE001 - one broken instance must not stop the rest
            frappe.db.rollback()
            frappe.log_error(title=f"story clock failed for {inst.name}")
    appraisal.retry_pending()
    reminders.run()
