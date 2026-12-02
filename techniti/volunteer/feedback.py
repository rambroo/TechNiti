# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Session feedback from the app's punch out.

Every session gets a star rating. At or below the threshold in Volunteer Settings the volunteer
must say what went wrong, and that becomes an Issue in the "Volunteering 1:1" project with a
Task to fix it, assigned to the volunteer team. Submitting the feedback also confirms the
session's hours, which then go for approval.
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, get_datetime, getdate, now_datetime, nowdate

from techniti.volunteer.hours import send_confirmed_session
from techniti.volunteer.utils import assign, coordinator_users, role_users

PROJECT_NAME = "Volunteering 1:1"


def record_feedback(volunteer, stars, activity_type=None, remarks=None, problem=None, punch_time=None):
	if not 1 <= stars <= 5:
		frappe.throw(_("Choose between 1 and 5 stars."))
	threshold = cint(frappe.db.get_single_value("Volunteer Settings", "issue_below_stars")) or 3
	low = stars <= threshold
	if low and not (problem or "").strip():
		frappe.throw(_("Please tell us what did not go well, so we can fix it."))
	if activity_type and not frappe.db.exists("Volunteer Activity Type", activity_type):
		activity_type = None

	out_time = get_datetime(punch_time) if punch_time else now_datetime()
	v = frappe.db.get_value("Volunteer", volunteer, ["employee", "full_name", "email"], as_dict=True)
	fb = frappe.get_doc(
		{
			"doctype": "Volunteer Session Feedback",
			"volunteer": volunteer,
			"employee": v.employee,
			"date": getdate(out_time),
			"punch_out_time": out_time,
			"activity_type": activity_type,
			"rating": stars / 5,  # the Rating field stores a fraction
			"remarks": remarks,
			"problem": problem if low else None,
		}
	).insert(ignore_permissions=True)

	if low:
		# The volunteer may not create or assign tasks; the issue is raised on their behalf.
		caller = frappe.session.user
		frappe.set_user("Administrator")
		try:
			raise_issue(fb, stars, v)
		finally:
			frappe.set_user(caller)
	return {"name": fb.name, "issue": fb.issue, "sent_hours": send_confirmed_session(volunteer, fb)}


def raise_issue(fb, stars, v):
	project = feedback_project()
	what = (fb.problem or "").strip()
	subject = _("{0} stars from {1}: {2}").format(stars, v.full_name, what[:80])
	details = _("Session on {0}{1}.<br><br><b>What did not go well:</b> {2}{3}").format(
		frappe.format(fb.date, "Date"),
		f" ({fb.activity_type})" if fb.activity_type else "",
		frappe.utils.escape_html(what),
		("<br><b>Other remarks:</b> " + frappe.utils.escape_html(fb.remarks)) if fb.remarks else "",
	)

	issue = frappe.get_doc(
		{
			"doctype": "Issue",
			"subject": subject,
			"raised_by": v.email,
			"description": details,
			"project": project,
			"priority": "High" if stars <= 2 and frappe.db.exists("Issue Priority", "High") else None,
		}
	).insert(ignore_permissions=True)

	task = frappe.get_doc(
		{
			"doctype": "Task",
			"subject": _("Fix: {0}").format(subject)[:140],
			"project": project,
			"issue": issue.name,
			"description": details,
			"exp_start_date": nowdate(),
			"exp_end_date": add_days(nowdate(), 7),
			"priority": "High" if stars <= 2 else "Medium",
		}
	).insert(ignore_permissions=True)

	assign(
		"Task",
		task.name,
		role_users(frappe.db.get_single_value("Volunteer Settings", "issue_role")) or coordinator_users(),
		subject,
	)
	fb.db_set({"issue": issue.name, "task": task.name})


def feedback_project():
	"""The project issues go to: the one in Volunteer Settings, else "Volunteering 1:1" (made if missing)."""
	project = frappe.db.get_single_value("Volunteer Settings", "feedback_project")
	if project:
		return project
	project = frappe.db.get_value("Project", {"project_name": PROJECT_NAME})
	if not project:
		project = frappe.get_doc(
			{
				"doctype": "Project",
				"project_name": PROJECT_NAME,
				"status": "Open",
				"company": frappe.db.get_single_value("Volunteer Settings", "company") or frappe.defaults.get_global_default("company"),
			}
		).insert(ignore_permissions=True).name
	frappe.db.set_single_value("Volunteer Settings", "feedback_project", project)
	return project
