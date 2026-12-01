# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""An hours approver who is not a coordinator (e.g. the Food drive approver role) sees only the claims routed to their roles."""

import frappe

from techniti.volunteer.utils import full_access_roles


def _limited(user):
	return user != "Administrator" and not (full_access_roles() & set(frappe.get_roles(user)))


def claim_query(user=None):
	user = user or frappe.session.user
	if _limited(user):
		roles = ", ".join(frappe.db.escape(r) for r in frappe.get_roles(user))
		return "`tabVolunteer Hours Claim`.approver_role in ({0})".format(roles)


def claim_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if _limited(user):
		return doc.approver_role in frappe.get_roles(user)
	return True
