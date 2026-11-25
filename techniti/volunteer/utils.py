# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Checks and helpers shared by enquiries, volunteers and the scheduled jobs."""

import frappe
from frappe import _
from frappe.utils import nowdate, validate_email_address

# Commonly mistyped mail domains; an address with one of these is almost certainly a typo.
EMAIL_TYPO_DOMAINS = ("gmial.com", "gamil.com", "gmai.com", "gmail.con", "gmail.co", "gnail.com", "yahooo.com", "yaho.com", "hotmial.com", "outlok.com")
FAKE_MOBILES = ("1234567890", "9876543210", "0123456789")
CLOSED_ENQUIRY = ("Registered", "Not Responding", "Not Interested")


def clean_email(email):
	email = (email or "").strip().lower()
	validate_email_address(email, throw=True)
	if email.split("@")[-1] in EMAIL_TYPO_DOMAINS:
		frappe.throw(_("Please check the email address. Did you mean {0}?").format(email.split("@")[0] + "@gmail.com"))
	return email


def clean_mobile(number):
	"""Return the 10-digit Indian mobile number, or stop with a clear message."""
	digits = "".join(ch for ch in str(number) if ch.isdigit())
	if len(digits) == 12 and digits.startswith("91"):
		digits = digits[2:]
	elif len(digits) == 11 and digits.startswith("0"):
		digits = digits[1:]
	if len(digits) != 10 or digits[0] not in "6789" or len(set(digits)) == 1 or digits in FAKE_MOBILES:
		frappe.throw(_("Enter a valid 10-digit mobile number, for example 9876501234."))
	return digits


def check_email_free(email):
	"""Stop if the email already belongs to a volunteer, a login or an employee."""
	taken = _("This email is already registered with us. If you are already a volunteer or part of the team, sign in instead or ask the volunteer team for help.")
	if frappe.db.exists("Volunteer", {"email": email}) or frappe.db.exists("User", {"email": email}) or frappe.db.exists("User", email):
		frappe.throw(taken)
	for field in ("user_id", "personal_email", "company_email", "prefered_email"):
		if frappe.db.exists("Employee", {field: email}):
			frappe.throw(taken)


def coordinator_users():
	return frappe.get_all(
		"Has Role",
		filters={"role": "Volunteer Coordinator", "parenttype": "User", "parent": ("not in", ("Administrator", "Guest"))},
		pluck="parent",
		distinct=True,
	)


def make_todo(users, doctype, name, description, date=None):
	"""An open task on each user's dashboard, linked to the record. Skips users who already have one for it."""
	for user in users:
		if frappe.db.exists("ToDo", {"allocated_to": user, "reference_type": doctype, "reference_name": name,
									 "status": "Open", "description": description}):
			continue
		frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": user,
				"reference_type": doctype,
				"reference_name": name,
				"description": description,
				"date": date or nowdate(),
				"assigned_by": "Administrator",
			}
		).insert(ignore_permissions=True)


def close_todos(doctype, name, like=None):
	filters = {"reference_type": doctype, "reference_name": name, "status": "Open"}
	if like:
		filters["description"] = ("like", like)
	for todo in frappe.get_all("ToDo", filters=filters, pluck="name"):
		frappe.db.set_value("ToDo", todo, "status", "Closed")
