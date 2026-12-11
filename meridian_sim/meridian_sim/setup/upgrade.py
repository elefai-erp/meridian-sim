"""One-off: move students enrolled before the weekly simulation onto it.

    bench --site <site> execute meridian_sim.setup.upgrade.existing_students

Each gets their own books and starts Week 1 today, so nobody is handed a pile
of overdue work. Safe to run twice.
"""

import frappe
from frappe.utils import nowdate

from meridian_sim import books
from meridian_sim.engine import story_clock
from meridian_sim.setup.golden_template import COMPANY


def existing_students():
    for inst in frappe.get_all("Sim Instance", filters={"status": "Active"}, fields=["name", "student"]):
        if frappe.db.exists("Sim Task", {"instance": inst.name}):
            continue
        if inst.student == "Administrator":  # the preview desk uses the template books
            frappe.db.set_value("Sim Instance", inst.name, "company", COMPANY)
        else:
            books.create(inst.name)
        frappe.db.set_value("Sim Instance", inst.name, "start_date", nowdate())
        story_clock.advance(inst.name)
        story_clock.send_email(
            inst.name, "Priya Sharma", "New: your own books and weekly tasks",
            "Hi,\n\nYou now have your own set of company books in LedgerDesk, and your work is listed under "
            "Tasks on your desk, with guidance notes for each. Submit each one to get it marked. "
            "New work arrives every week, starting today.\n\nEntries you made earlier stay in the old shared "
            "books and are not carried over.\n\nPriya",
        )
        frappe.db.commit()
        print(f"{inst.name} ({inst.student}) upgraded")


def brand_emails():
    """Turn off Frappe's own "Sent via ERPNext" footer on this site, since ours carry the branding."""
    settings = frappe.get_doc("System Settings")
    settings.disable_standard_email_footer = 1
    settings.save(ignore_permissions=True)
    frappe.db.commit()
    print("standard email footer off")


def resend_welcome():
    """Email every enrolled student the welcome message again, with a fresh set-password link."""
    from meridian_sim.student_enrollment import send_welcome

    for app in frappe.get_all("Student Application", filters={"status": "Enrolled"},
                              fields=["name", "email", "full_name"]):
        if not frappe.db.exists("User", app.email):
            continue
        user = frappe.get_doc("User", app.email)
        send_welcome(user, app.name, user._reset_password(send_email=False))
        print("welcome email queued for", app.full_name)
    frappe.db.commit()
