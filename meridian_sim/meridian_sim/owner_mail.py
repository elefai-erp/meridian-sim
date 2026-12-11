"""Updates to the programme owner: new application, new enrolment, finished student with certificate.

The address is `meridian_notify_email` in the site config. Nothing here may break the
action that triggers it, so every public function swallows and logs its own errors.
"""

import json

import frappe
from frappe.utils import get_url, getdate, nowdate
from frappe.utils.pdf import get_pdf

from meridian_sim import branding, certificate


def _owner():
    return frappe.conf.get("meridian_notify_email")


def _send(subject, preheader, heading, body, attachments=None):
    frappe.sendmail(recipients=[_owner()], subject=subject, attachments=attachments or [],
                    message=branding.render(preheader, heading, body, kicker="Admin update"))


def _guard(fn):
    def wrapper(*args, **kwargs):
        if not _owner():
            return
        try:
            fn(*args, **kwargs)
        except Exception:  # noqa: BLE001 - never block enrolment or the appraisal
            frappe.log_error(title=f"owner email failed: {fn.__name__}")
    return wrapper


def _applicant_rows(app):
    return [("Name", app.full_name), ("Email", app.email), ("Phone", app.phone), ("City", app.city),
            ("Education", app.education), ("Level", app.level_interested), ("Why they want to join", app.why_join)]


@_guard
def application_received(app):
    body = branding.facts(_applicant_rows(app)) + branding.button(
        "Review application", get_url(f"/app/student-application/{app.name}"))
    body = branding.paragraph("A new student has applied. Set the status to <b>Enrolled</b> to approve.") + body
    _send(f"New application: {app.full_name}", f"{app.full_name} has applied", "New student application", body)


@_guard
def student_enrolled(app, instance):
    total = frappe.db.count("Student Application", {"status": "Enrolled"})
    company = frappe.db.get_value("Sim Instance", instance, "company")
    body = (branding.paragraph(f"<b>{frappe.utils.escape_html(app.full_name)}</b> is now enrolled. "
                               f"That makes {total} students on the programme.")
            + branding.facts(_applicant_rows(app) + [("Simulation", instance), ("Their books", company),
                                                     ("Started", nowdate())])
            + branding.button("Open application", get_url(f"/app/student-application/{app.name}")))
    _send(f"Enrolled: {app.full_name} ({total} students)", f"{app.full_name} is enrolled", "New enrolment", body)


@_guard
def completed(instance, report, tasks, results):
    """tasks: Sim Task rows; results: matching assessment dicts or None."""
    student = frappe.db.get_value("Sim Instance", instance, "student")
    name = frappe.db.get_value("User", student, "full_name") or student
    number = f"KBA-{instance}-{getdate(nowdate()).year}"
    passed = report["overall"] >= certificate.PASS_SCORE
    data = {"student": name, "instance": instance, "certificate_no": number,
            "date": getdate(nowdate()).strftime("%d %B %Y"), "report": report,
            "tasks": [{"week": t.week, "title": t.title, "score": (r or {}).get("overall")}
                      for t, r in zip(tasks, results)]}
    pdf = get_pdf(certificate.build(data), certificate.PDF_OPTIONS)
    kind = "Certificate" if passed else "Appraisal"
    fname = f"{kind}_{''.join(c if c.isalnum() else '_' for c in name)}.pdf"
    rows = [(label, report["scores"].get(key)) for key, label, _ in certificate.DIMENSIONS]
    note = ("The certificate and full report are attached." if passed else
            "The score is below the pass mark, so <b>no certificate was issued</b>. The report is attached.")
    body = (branding.paragraph(f"<b>{frappe.utils.escape_html(name)}</b> has finished the 12 weeks. {note}")
            + branding.score_card(report["overall"], report["band"])
            + branding.facts([("Tasks completed", f"{report['completed']} of {report['released']}"),
                              ("Tasks passed", report["passed"])] + rows + [("Reference", number)])
            + branding.paragraph(frappe.utils.escape_html(str(report.get("narrative") or "")[:1500]).replace("\n", "<br>")))
    _send(f"{kind}: {name} scored {report['overall']}/100 ({report['band']})", f"{name} finished the programme",
          "A student has finished", body, [{"fname": fname, "fcontent": pdf}])


def sample_results():
    """A believable report for previews and tests."""
    scores = {"accuracy": 78, "ownership": 72, "responsiveness": 90, "communication": 70, "analytical": 68, "ai_usage": 60}
    return json.loads(json.dumps({"scores": scores, "overall": 74, "band": "Meets Expectations", "released": 55,
                                  "completed": 48, "passed": 39}))
