"""Real emails to students: new week, deadline close, gone quiet, appraisal ready.

Run hourly from the story clock. The Administrator preview desk and disabled
users are never emailed.
"""

import frappe
from frappe.utils import (
    add_to_date,
    escape_html,
    format_date,
    get_datetime,
    get_url,
    now_datetime,
    time_diff_in_seconds,
)

from meridian_sim import branding
from meridian_sim.engine import rules


def _recipient(student):
    if student == "Administrator":
        return None
    return frappe.db.get_value("User", {"name": student, "enabled": 1}, ["name", "first_name"], as_dict=True)


def _send(user, subject, heading, paragraphs, tasks=(), instance=None, preheader=""):
    """One branded email with a button to the Tasks page."""
    body = f"<p style=\"margin:0 0 16px;font-size:15px;color:#132338;\">Hi {escape_html(user.first_name or 'there')},</p>"
    body += "".join(branding.paragraph(p) for p in paragraphs)
    if tasks:
        body += branding.task_list(tasks, lambda d: format_date(d, "d MMM"))
    body += branding.button("Open your tasks", get_url("/mytasks"))
    frappe.sendmail(recipients=[user.name], subject=subject,
                    message=branding.render(preheader or subject, heading, body),
                    reference_doctype="Sim Instance", reference_name=instance)


def _days_idle(inst) -> float:
    """Days since the student last did anything (or since they started)."""
    last = frappe.db.sql(
        "select max(at) from `tabSim Action Log` where instance=%s and user=%s",
        (inst.name, inst.student),
    )[0][0]
    since = max(get_datetime(last or inst.start_date), get_datetime(inst.start_date))
    return time_diff_in_seconds(now_datetime(), since) / 86400


def remind(instance: str) -> str | None:
    """Send this student the one email that is due now, if any. Returns its kind."""
    inst = frappe.db.get_value(
        "Sim Instance", instance,
        ["name", "student", "status", "start_date", "sim_week", "last_week_emailed", "last_reminder_at"],
        as_dict=True,
    )
    user = _recipient(inst.student)
    if not user or inst.status != "Active" or not inst.start_date:
        return None
    now = now_datetime()
    open_tasks = frappe.get_all(
        "Sim Task", filters={"instance": instance, "status": "Open"},
        fields=["name", "title", "week", "due_at", "due_reminded"], order_by="due_at asc",
        limit_page_length=200,
    )
    soon_limit = add_to_date(now, hours=rules.DUE_SOON_HOURS)
    due_soon = [t for t in open_tasks if not t.due_reminded and t.due_at and now < t.due_at <= soon_limit]
    idle = _days_idle(inst)
    hours = None
    if inst.last_reminder_at:
        hours = time_diff_in_seconds(now, inst.last_reminder_at) / 3600
    week = inst.sim_week or 1
    kind = rules.reminder_due(week, inst.last_week_emailed or 0, idle, hours, len(due_soon), len(open_tasks))

    if kind == "week":
        new = [t for t in open_tasks if t.week == week]
        _send(user, f"Week {week}: your new tasks have arrived", f"Week {week} has started",
              [f"You have {len(new)} new tasks at Meridian Trading.",
               "Each one has guidance notes on how to proceed, where to look and how to use AI."],
              new, instance, f"{len(new)} new tasks for week {week} of 12")
        frappe.db.set_value("Sim Instance", instance, "last_week_emailed", week, update_modified=False)
    elif kind == "due":
        _send(user, f"Due soon: {len(due_soon)} task(s) close in 2 days", "Deadline coming up",
              ["These are due within 2 days. Work submitted late loses marks."], due_soon, instance,
              "Tasks due within 2 days")
        for t in due_soon:
            frappe.db.set_value("Sim Task", t.name, "due_reminded", 1, update_modified=False)
    elif kind == "idle":
        overdue = sum(1 for t in open_tasks if t.due_at and t.due_at < now)
        late = f", {overdue} of them overdue" if overdue else ""
        _send(user, f"We haven't seen you for {int(idle)} days", "Your desk is waiting",
              [f"You have {len(open_tasks)} tasks waiting{late}.",
               "Missed work counts as zero in your final appraisal, and problems left alone come back later.",
               "Start with just one today. These are the oldest:"],
              open_tasks[:3], instance, f"{len(open_tasks)} tasks are waiting for you")
    if kind:
        frappe.db.set_value("Sim Instance", instance, "last_reminder_at", now, update_modified=False)
    return kind


def run():
    if now_datetime().hour not in rules.SEND_HOURS:
        return
    for name in frappe.get_all("Sim Instance", filters={"status": "Active"}, pluck="name"):
        try:
            remind(name)
            frappe.db.commit()
        except Exception:  # noqa: BLE001 - one bad address must not stop the rest
            frappe.db.rollback()
            frappe.log_error(title=f"student reminder failed for {name}")


def appraisal_ready(instance: str, report: dict):
    user = _recipient(frappe.db.get_value("Sim Instance", instance, "student"))
    if not user:
        return
    body = (f"<p style=\"margin:0 0 16px;font-size:15px;color:#132338;\">Hi {escape_html(user.first_name or 'there')},</p>"
            + branding.paragraph("You have finished the 12 weeks at Meridian Trading. Here is your result:")
            + branding.score_card(report["overall"], report["band"])
            + branding.paragraph("The full report, with your strengths and what to work on next, is on your Tasks page.")
            + branding.button("Read your appraisal", get_url("/mytasks")))
    frappe.sendmail(recipients=[user.name], subject="Your final appraisal is ready",
                    message=branding.render(f"You scored {report['overall']}/100", "Your final appraisal", body),
                    reference_doctype="Sim Instance", reference_name=instance)
