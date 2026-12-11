import frappe

from meridian_sim.engine import library


def get_context(context):
	context.no_cache = 1
	context.full_width = 1
	context.show_sidebar = 0
	context.enrolled = frappe.db.count("Student Application", {"status": "Enrolled"})
	context.scenario_count = len(library.all_scenarios())
	context.weeks = [{"n": w, "titles": [s["title"] for _, s in library.for_week(w)]} for w in range(1, 13)]
	context.metatags = {
		"title": "Knowledge Bridge Academy: a 12-week accounting job simulation",
		"description": "Don't study accounting, do the job. Work 12 weeks as the accountant of a fictional company, "
			"with real documents, deadlines and consequences. Apply in two minutes.",
	}
	return context
