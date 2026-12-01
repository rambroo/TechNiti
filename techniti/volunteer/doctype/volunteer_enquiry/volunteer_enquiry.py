# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from techniti.volunteer.utils import CLOSED_ENQUIRY, check_email_free, clean_email, clean_mobile, close_todos

# The last call's outcome moves the enquiry along.
OUTCOME_STATUS = {
	"Will attend induction": "Induction Scheduled",
	"Attended induction": "Inducted",
	"Will register": "Inducted",
	"Not interested": "Not Interested",
}


class VolunteerEnquiry(Document):
	def before_insert(self):
		if frappe.form_dict.get("web_form"):
			self.source = "Web Form"
		self.email = clean_email(self.email)
		self.mobile = clean_mobile(self.mobile)
		if self.flags.ignore_duplicate_check:
			return
		check_email_free(self.email)
		open_ = {"status": ("not in", CLOSED_ENQUIRY)}
		if frappe.db.exists("Volunteer Enquiry", {"email": self.email, **open_}) or frappe.db.exists(
			"Volunteer Enquiry", {"mobile": self.mobile, **open_}
		):
			frappe.throw(_("We already have your details and the volunteer team will call you. Thank you for your patience!"))
		if frappe.db.exists("Volunteer", {"mobile": self.mobile}):
			frappe.throw(_("This mobile number is already registered with us."))

	def validate(self):
		if not self.is_new():
			if self.has_value_changed("email"):
				self.email = clean_email(self.email)
			if self.has_value_changed("mobile"):
				self.mobile = clean_mobile(self.mobile)
		self.update_follow_ups()

	def update_follow_ups(self):
		before = self.get_doc_before_save()
		known = {row.name for row in before.follow_ups} if before else set()
		for i, row in enumerate(self.follow_ups, 1):
			row.call_no = i
			if row.name not in known and not row.done_by:
				row.done_by = frappe.session.user
		self.follow_up_count = len(self.follow_ups)

		if self.status in ("Registered",) or not self.follow_ups:
			return
		last = self.follow_ups[-1].outcome
		max_calls = cint(frappe.db.get_single_value("Volunteer Settings", "max_follow_ups")) or 3
		if last in OUTCOME_STATUS:
			self.status = OUTCOME_STATUS[last]
		elif self.follow_up_count >= max_calls and all(r.outcome == "No response" for r in self.follow_ups[-max_calls:]):
			self.status = "Not Responding"
		elif self.status == "New":
			self.status = "Contacted"

	def on_update(self):
		before = self.get_doc_before_save()
		# A new call logged, or the enquiry closed: the follow-up task on the dashboard is done.
		if (before and len(before.follow_ups) < len(self.follow_ups)) or self.status in CLOSED_ENQUIRY:
			close_todos(self.doctype, self.name)
			self.db_set("next_follow_up", None)

	@frappe.whitelist()
	def create_volunteer(self):
		"""After induction: make the Volunteer (status Registered) from this enquiry."""
		if self.volunteer:
			return self.volunteer
		first, _sep, last = self.full_name.strip().rpartition(" ")
		volunteer = frappe.get_doc(
			{
				"doctype": "Volunteer",
				"first_name": first or last,
				"last_name": last if first else None,
				"email": self.email,
				"mobile": self.mobile,
				"motivation": self.motivation,
				"profession": self.profession,
				"induction_date": self.induction_date,
				"enquiry": self.name,
				"status": "Registered",
			}
		).insert()
		self.reload()
		return volunteer.name
