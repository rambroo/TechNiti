# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class VolunteerActivityType(Document):
	def on_update(self):
		# The approver needs the role to open the claims routed to them.
		if self.approver and "Volunteer Approver" not in frappe.get_roles(self.approver):
			user = frappe.get_doc("User", self.approver)
			user.flags.ignore_permissions = True
			user.add_roles("Volunteer Approver")
