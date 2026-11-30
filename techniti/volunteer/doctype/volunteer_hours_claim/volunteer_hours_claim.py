# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from techniti.volunteer.hours import apply_claim, can_approve, reopen_claim
from techniti.volunteer.utils import coordinator_role


class VolunteerHoursClaim(Document):
	def validate(self):
		self.total_hours = flt(sum(flt(row.hours) for row in self.sessions), 2)
		self.approved_hours = flt(sum(flt(row.hours) for row in self.sessions if row.decision == "Approve"), 2)

	def before_submit(self):
		if not can_approve(claim=self):
			frappe.throw(_("These hours go to the {0} role for approval.").format(self.approver_role or coordinator_role()))
		if frappe.session.user == frappe.db.get_value("Volunteer", self.volunteer, "user_id"):
			frappe.throw(_("You cannot approve your own hours."))
		for row in self.sessions:
			if row.decision == "Reject" and not row.remark:
				frappe.throw(_("Row {0}: give a remark for the rejected session.").format(row.idx))

		approved = sum(1 for row in self.sessions if row.decision == "Approve")
		self.status = "Approved" if approved == len(self.sessions) else "Rejected" if not approved else "Partly Approved"
		self.approved_by = frappe.session.user

	def on_submit(self):
		apply_claim(self)

	def on_cancel(self):
		self.db_set("status", "Cancelled")
		reopen_claim(self)
