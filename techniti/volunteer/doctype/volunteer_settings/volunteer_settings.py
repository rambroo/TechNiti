# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.permissions import add_permission, update_permission_property

CLAIM = "Volunteer Hours Claim"


class VolunteerSettings(Document):
	def validate(self):
		seen = set()
		for row in self.approval_roles:
			if row.activity_type in seen:
				frappe.throw(_("Approval roles row {0}: {1} is listed twice.").format(row.idx, row.activity_type))
			seen.add(row.activity_type)

	def on_update(self):
		# An approver role opens the claims routed to it (the permission hook limits it to those).
		for role in {row.approver_role for row in self.approval_roles}:
			if frappe.db.exists("Custom DocPerm", {"parent": CLAIM, "role": role, "permlevel": 0}):
				continue
			add_permission(CLAIM, role)
			for ptype in ("write", "submit", "print"):
				update_permission_property(CLAIM, role, 0, ptype, 1)
