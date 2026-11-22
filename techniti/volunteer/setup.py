# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Records the volunteer module needs on every site. Runs after each migrate and only adds what is missing."""

import frappe

ROLES = {
	"Volunteer Coordinator": 1,
	"CEO": 1,
	"Volunteer": 0,  # app only, no desk
}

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
