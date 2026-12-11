"""One set of books per student: a company cloned from the golden template.

A User Permission restricts the student to their own company, so no student
can see or change another's vouchers.
"""

import frappe

from meridian_sim.setup import golden_template as golden


def company_for(instance: str) -> tuple[str, str]:
    number = instance.split("-")[-1].lstrip("0") or "0"
    return f"Meridian Trading {number}", f"M{number}"


def create(instance: str) -> str:
    """Idempotent. Returns the company name."""
    inst = frappe.get_doc("Sim Instance", instance)
    name, abbr = company_for(instance)
    if not frappe.db.exists("Company", name):
        template = frappe.get_doc("Company", golden.COMPANY)
        frappe.get_doc({
            "doctype": "Company", "company_name": name, "abbr": abbr,
            "default_currency": template.default_currency, "country": template.country,
            "create_chart_of_accounts_based_on": "Existing Company",
            "existing_company": golden.COMPANY,
        }).insert(ignore_permissions=True)
    golden.populate(name, abbr)
    restrict(inst.student, name)
    inst.db_set("company", name)
    return name


def restrict(user: str, company: str):
    if user == "Administrator" or "System Manager" in frappe.get_roles(user):
        return
    if not frappe.db.exists("User Permission", {"user": user, "allow": "Company", "for_value": company}):
        frappe.get_doc({
            "doctype": "User Permission", "user": user, "allow": "Company",
            "for_value": company, "apply_to_all_doctypes": 1, "is_default": 1,
        }).insert(ignore_permissions=True)
    frappe.defaults.set_user_default("company", company, user)
    frappe.clear_cache(user=user)
