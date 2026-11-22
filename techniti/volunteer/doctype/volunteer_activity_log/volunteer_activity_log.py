# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_datetime, getdate

from techniti.volunteer.hours import session_hours, update_volunteer_hours


class VolunteerActivityLog(Document):
	def validate(self):
		if self.in_time and self.out_time:
			self.hours = session_hours(get_datetime(self.in_time), get_datetime(self.out_time))
			self.date = getdate(self.in_time)
		elif self.source in ("App Punch", "Kiosk", "Vidyan"):
			frappe.throw(_("A {0} session needs both an in time and an out time.").format(self.source))

		if flt(self.hours) <= 0:
			frappe.throw(_("Hours must be more than zero."))

		# Opening balances come in already approved; nothing else may skip the claim.
		if self.is_new() and self.source in ("Opening Balance", "Vidyan"):
			self.status = "Approved"

		before = self.get_doc_before_save()
		if before and before.status == "Approved" and flt(before.hours) != flt(self.hours):
			frappe.throw(_("This session is already approved. Cancel its Hours Claim to change it."))

	def on_update(self):
		update_volunteer_hours(self.volunteer)

	def on_trash(self):
		if self.status in ("Claimed", "Approved") and self.hours_claim:
			frappe.throw(_("This session is in Hours Claim {0}. Cancel that first.").format(self.hours_claim))

	def after_delete(self):
		update_volunteer_hours(self.volunteer)
