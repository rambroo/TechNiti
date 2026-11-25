# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""An hours approver who is not a coordinator (e.g. the Food drive approver) sees only the claims routed to them."""

import frappe

FULL_ACCESS = {"System Manager", "Volunteer Coordinator", "CEO"}


def _limited(user):
	return user != "Administrator" and not (FULL_ACCESS & set(frappe.get_roles(user)))


def claim_query(user=None):
	user = user or frappe.session.user
	if _limited(user):
		return "`tabVolunteer Hours Claim`.approver = {0}".format(frappe.db.escape(user))


def claim_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if _limited(user):
		return doc.approver == user
	return True
