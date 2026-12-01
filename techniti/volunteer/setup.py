# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Records the volunteer module needs on every site. Runs after each migrate and only adds what is missing."""

import json

import frappe

ROLES = {
	"Volunteer Coordinator": 1,
	"CEO": 1,
	"Volunteer": 0,  # app only, no desk
	"Food Drive Approver": 1,  # approves Food drive hours (Volunteer Settings > Approval roles)
	"Education Approver": 1,  # approves teaching and lecture hours
}

# Volunteer Settings > Approval roles on a new site; activity types not listed go to the coordinator role.
APPROVAL_ROLES = [
	("Food drive", "Food Drive Approver"),
	("One-to-one teaching", "Education Approver"),
	("Group lecture", "Education Approver"),
]

# From the reward columns of the staff tracker.
MILESTONES = [
	(10, "Handwritten appreciation", None),
	(20, "Instagram tagging", None),
	(30, "Feedback meet with CEO and Founder", "Insights from the meet"),
	(45, "Google review", "Google review link"),
	(60, "Acrylic", None),
	(80, "Badges", None),
	(100, "Trophy", None),
	(120, "Step-up status", None),
	(150, "Photo frame", None),
	(200, "Personalised book", None),
]

ACTIVITY_TYPES = ["One-to-one teaching", "Group lecture", "Food drive", "Event", "Online / Admin"]

LOCATIONS = [
	("Veer Savarkar", "Food Drive Location"),
	("Pathshala", "Food Drive Location"),
	("Shivaji Nagar", "Food Drive Location"),
	("Bhagwati Hospital", "Food Drive Location"),
	("Shatabdi Hospital", "Food Drive Location"),
	("Trauma Hospital", "Food Drive Location"),
	("Sector-8", "Food Drive Location"),
	("Krantijyoti Hospital", "Food Drive Location"),
	("MHB", "Food Drive Location"),
	("Manohar Govt. Hospital", "Food Drive Location"),
	("Narvane School", "Food Drive Location"),
	("Mahavir Nagar", "Food Drive Location"),
	("PPS", "Centre"),
	("NGO", "Centre"),
]


def after_migrate():
	for role, desk_access in ROLES.items():
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": desk_access}).insert(
				ignore_permissions=True
			)

	if frappe.db.exists("DocType", "Employment Type") and not frappe.db.exists("Employment Type", "Volunteer"):
		frappe.get_doc({"doctype": "Employment Type", "employee_type_name": "Volunteer"}).insert(ignore_permissions=True)

	if not frappe.db.count("Volunteer Milestone"):
		for hours, reward, evidence in MILESTONES:
			frappe.get_doc(
				{"doctype": "Volunteer Milestone", "hours": hours, "reward": reward, "evidence_needed": evidence}
			).insert(ignore_permissions=True)

	if not frappe.db.count("Volunteer Activity Type"):
		for name in ACTIVITY_TYPES:
			frappe.get_doc({"doctype": "Volunteer Activity Type", "activity_type": name}).insert(ignore_permissions=True)

	if not frappe.db.count("Volunteer Location"):
		for name, kind in LOCATIONS:
			frappe.get_doc({"doctype": "Volunteer Location", "location_name": name, "location_type": kind}).insert(
				ignore_permissions=True
			)

	setup_settings()
	setup_print_formats()
	setup_dashboard()


SETTINGS_DEFAULTS = {
	"max_follow_ups": 3,
	"first_follow_up_after_days": 2,
	"follow_up_gap_days": 5,
	"follow_up_weekdays": "Friday, Saturday",
	"induction_weekday": "Sunday",
	"issue_below_stars": 3,
	"lor_signatory": "Shraddha Khodidas Mehta",
	"lor_signatory_designation": "CEO",
	"graduation_hours": 60,
	"coordinator_role": "Volunteer Coordinator",
	"issue_role": "Volunteer Coordinator",
}

NUMBER_CARDS = [
	("Volunteer Follow-ups Due", "ToDo", [["ToDo", "reference_type", "=", "Volunteer Enquiry"], ["ToDo", "status", "=", "Open"]]),
	("New Volunteer Enquiries", "Volunteer Enquiry", [["Volunteer Enquiry", "status", "=", "New"]]),
	("Volunteer Hours Waiting", "Volunteer Hours Claim", [["Volunteer Hours Claim", "docstatus", "=", 0]]),
	("Volunteer Rewards Due", "ToDo", [["ToDo", "reference_type", "=", "Volunteer"], ["ToDo", "status", "=", "Open"]]),
	("Open Volunteer Issues", "Task", [["Task", "issue", "is", "set"], ["Task", "status", "not in", ["Completed", "Cancelled", "Template"]]]),
]

SHORTCUTS = [
	("Enquiries", "Volunteer Enquiry"),
	("Volunteers", "Volunteer"),
	("Hours Claims", "Volunteer Hours Claim"),
	("Session Feedback", "Volunteer Session Feedback"),
	("My Tasks", "ToDo"),
	("Milestone Journey", "Volunteer Milestone"),
	("Activity Types", "Volunteer Activity Type"),
	("Volunteer Settings", "Volunteer Settings"),
]


def setup_settings():
	settings = frappe.get_single("Volunteer Settings")
	changed = False
	for field, value in SETTINGS_DEFAULTS.items():
		if not settings.get(field):
			settings.set(field, value)
			changed = True
	if not settings.approval_roles:
		for activity_type, role in APPROVAL_ROLES:
			if frappe.db.exists("Volunteer Activity Type", activity_type):
				settings.append("approval_roles", {"activity_type": activity_type, "approver_role": role})
				changed = True
	if changed:
		settings.flags.ignore_permissions = True
		settings.save()


def setup_print_formats():
	from techniti.volunteer.print_formats import PRINT_FORMATS

	for name, html in PRINT_FORMATS.items():
		doc = frappe.get_doc("Print Format", name) if frappe.db.exists("Print Format", name) else frappe.new_doc("Print Format")
		doc.update({"name": name, "doc_type": "Volunteer", "module": "Volunteer", "standard": "No", "custom_format": 1,
					"print_format_type": "Jinja", "html": html})
		doc.flags.ignore_permissions = True
		doc.save() if not doc.is_new() else doc.insert()


def setup_dashboard():
	"""The coordinators' Volunteering workspace: counts of what needs doing today, then the lists."""
	for label, doctype, filters in NUMBER_CARDS:
		if not frappe.db.exists("Number Card", label):
			frappe.get_doc(
				{
					"doctype": "Number Card",
					"label": label,
					"name": label,
					"type": "Document Type",
					"document_type": doctype,
					"function": "Count",
					"filters_json": json.dumps(filters),
					"is_public": 1,
					"show_percentage_stats": 0,
				}
			).insert(ignore_permissions=True)

	if frappe.db.exists("Workspace", "Volunteering"):
		return
	content = [{"id": "h1", "type": "header", "data": {"text": "<span class=\"h4\"><b>Today</b></span>", "col": 12}}]
	content += [{"id": f"n{i}", "type": "number_card", "data": {"number_card_name": label, "col": 4}}
				for i, (label, _dt, _f) in enumerate(NUMBER_CARDS)]
	content += [{"id": "h2", "type": "header", "data": {"text": "<span class=\"h4\"><b>Volunteering</b></span>", "col": 12}}]
	content += [{"id": f"s{i}", "type": "shortcut", "data": {"shortcut_name": label, "col": 3}}
				for i, (label, _dt) in enumerate(SHORTCUTS)]
	frappe.get_doc(
		{
			"doctype": "Workspace",
			"name": "Volunteering",
			"label": "Volunteering",
			"title": "Volunteering",
			"public": 1,
			"icon": "users",
			"content": json.dumps(content),
			"number_cards": [{"number_card_name": label, "label": label} for label, _dt, _f in NUMBER_CARDS],
			"shortcuts": [{"label": label, "type": "DocType", "link_to": dt, "doc_view": "List" if dt != "Volunteer Settings" else ""}
						  for label, dt in SHORTCUTS],
			"roles": [{"role": r} for r in ("Volunteer Coordinator", "CEO", "System Manager")],
		}
	).insert(ignore_permissions=True)
