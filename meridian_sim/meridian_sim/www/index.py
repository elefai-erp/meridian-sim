import frappe

from meridian_sim.engine import library


def get_context(context):
	context.no_cache = 1
	context.full_width = 1
	context.show_sidebar = 0
	context.enrolled = frappe.db.count("Student Application", {"status": "Enrolled"})
	context.scenario_count = len(library.all_scenarios())
	return context
