"""Student enrollment, triggered when a Student Application is set to Enrolled.

Creates (idempotently) a desk (System User) login with the "Meridian Student" role plus
LedgerDesk roles, an Active Sim Instance with the student's own company books and Week 1
work, and emails the student a set-password link plus the sign-in URL. No plaintext
password is ever sent.

If email can't be queued, a ToDo goes to the System Managers so the link can
be relayed by hand (same fallback model as notify.py).
"""

import random

import frappe
from frappe.utils import escape_html, get_url, nowdate

from meridian_sim import books, branding, owner_mail
from meridian_sim.engine import story_clock
from meridian_sim.notify import notify_reviewers

ROLE = "Meridian Student"
# Desk roles so LedgerDesk (/app) opens. A User Permission (books.py) limits each
# student to their own company.
DESK_ROLES = ("Accounts User", "Sales User", "Purchase User")


WELCOME = (
    "Hi,\n\nWelcome aboard. You are our new accountant, and the books in LedgerDesk are yours alone.\n\n"
    "Your work arrives every week in InboxPro, PingDesk and DriveBox. Each piece of work is also listed "
    "under Tasks on your desk, with notes on how to approach it, where to look and how to use AI. "
    "Do the work in the books, then write up what you did and why and submit it.\n\n"
    "One tip: not every instruction you get here is correct. Check before you act.\n\nPriya"
)


def _ensure_role():
    if not frappe.db.exists("Role", ROLE):
        frappe.get_doc({"doctype": "Role", "role_name": ROLE, "desk_access": 0}).insert(
            ignore_permissions=True
        )


def _ensure_user(app):
    email = (app.email or "").strip().lower()
    if frappe.db.exists("User", email):
        user = frappe.get_doc("User", email)
    else:
        parts = (app.full_name or "Student").strip().split(" ", 1)
        user = frappe.get_doc({
            "doctype": "User", "email": email, "first_name": parts[0],
            "last_name": parts[1] if len(parts) > 1 else "",
            "mobile_no": app.phone or None,
            "send_welcome_email": 0, "user_type": "System User",
            # Set at insert, or Frappe warns "Newly created user has no roles enabled".
            "roles": [{"role": r} for r in (ROLE, *DESK_ROLES)],
        }).insert(ignore_permissions=True)
    have = {r.role for r in user.roles}
    missing = [r for r in (ROLE, *DESK_ROLES) if r not in have]
    for r in missing:
        user.append("roles", {"role": r})
    if missing or user.user_type != "System User":
        user.user_type = "System User"
        user.save(ignore_permissions=True)
    return user


def start_simulation(user: str) -> str:
    """A new instance with its own books and the Week 1 work delivered."""
    inst = frappe.get_doc({
        "doctype": "Sim Instance", "student": user, "status": "Active",
        "level": "junior-accountant", "seed": random.randint(1, 2**31),
        "start_date": nowdate(), "sim_week": 1,
        "gstin": "36AAECM4712F1Z8", "tan": "HYDM04712E",
    }).insert(ignore_permissions=True)
    books.create(inst.name)
    story_clock.send_email(inst.name, "Priya Sharma", "Welcome to Meridian Trading", WELCOME)
    story_clock.advance(inst.name)
    return inst.name


def send_welcome(user, application: str, link: str):
    """The branded enrolment email with a set-password link."""
    sign_in = get_url("/login")
    body = (
        f'<p style="margin:0 0 16px;font-size:15px;color:#132338;">Hi {escape_html(user.first_name)},</p>'
        + branding.paragraph("Congratulations. Your application to Knowledge Bridge Academy has been approved, "
                             "and your 12-week job at Meridian Trading starts now.")
        + branding.button("Set your password", link)
        + branding.callout(
            f"After that, sign in any time at <a href=\"{sign_in}\" style=\"color:#1e5c83;\">{sign_in}</a>. "
            "Your username is this email address.")
        + branding.paragraph("The password link can be used once, so please set it soon. Your first week of "
                             "work is waiting on your desk: each task comes with guidance notes on how to "
                             "proceed, where to look and how to use AI.")
    )
    frappe.sendmail(
        recipients=[user.name],
        subject="You're enrolled - Knowledge Bridge Academy",
        message=branding.render("Set your password and start your first week", "Welcome aboard", body,
                                kicker="You're in"),
        reference_doctype="Student Application", reference_name=application,
    )


def enroll(app_name: str):
    """Idempotent. Safe to call twice: the linked_instance guard stops repeats."""
    app = frappe.get_doc("Student Application", app_name)
    if app.status != "Enrolled" or app.linked_instance:
        return
    if not app.email:
        notify_reviewers("Student Application", app.name,
                         f"{app.full_name} was enrolled but has no email — contact them by phone: {app.phone}.",
                         "High")
        return

    _ensure_role()
    user = _ensure_user(app)

    instance = frappe.db.get_value("Sim Instance", {"student": user.name, "status": ["!=", "Completed"]})
    if not instance:
        instance = start_simulation(user.name)
    app.db_set("linked_instance", instance, notify=False)
    owner_mail.student_enrolled(app, instance)

    link = user._reset_password(send_email=False)
    try:
        send_welcome(user, app.name, link)
    except Exception:  # noqa: BLE001 - any mail failure falls back to a ToDo
        frappe.log_error(title="Student enrollment email failed")
        notify_reviewers("Student Application", app.name,
                         f"Enrolled {app.full_name} but the email failed. Send them this set-password link by hand: {link}",
                         "High")
        return

    notify_reviewers("Student Application", app.name,
                     f"{app.full_name} enrolled: login created, welcome email queued, {instance} (Active).",
                     "Low")
