# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, nowdate

from techniti.volunteer.utils import (
	CLOSED_ENQUIRY,
	check_email_free,
	clean_email,
	clean_mobile,
	close_todos,
	full_access_roles,
)

PRIVATE_FIELDS = ("pan_file",)
PAN_FORMAT = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")


class Volunteer(Document):
	def autoname(self):
		# GR Number is the volunteer's ID. Migrated volunteers keep theirs; new ones take the next number.
		if not self.gr_number:
			self.gr_number = cint(frappe.db.get_single_value("Volunteer Settings", "next_gr_number")) or 1
		if frappe.db.exists("Volunteer", str(self.gr_number)):
			frappe.throw(_("GR Number {0} is already used.").format(self.gr_number))
		self.name = str(self.gr_number)

	def before_insert(self):
		if self.first_name and not self.last_name and " " in self.first_name.strip():
			self.first_name, self.last_name = self.first_name.strip().rsplit(" ", 1)
		self.email = (self.email or "").strip().lower()
		self.check_not_already_registered()

	def after_insert(self):
		next_number = cint(frappe.db.get_single_value("Volunteer Settings", "next_gr_number"))
		if self.gr_number >= next_number:
			frappe.db.set_single_value("Volunteer Settings", "next_gr_number", self.gr_number + 1)
		self.link_enquiry()

	def validate(self):
		self.clean_contact_details()
		self.full_name = " ".join(filter(None, [self.first_name, self.middle_name, self.last_name]))
		self.check_pan()
		self.check_ready_for_active()
		self.log_status_change()
		self.make_id_files_private()

	def clean_contact_details(self):
		if self.email and (self.is_new() or self.has_value_changed("email")):
			self.email = clean_email(self.email)
		for fieldname in ("mobile", "alternate_mobile"):
			if self.get(fieldname) and (self.is_new() or self.has_value_changed(fieldname)):
				self.set(fieldname, clean_mobile(self.get(fieldname)))

	def check_pan(self):
		"""The PAN of whoever paid the volunteering fee (a parent, say), with a photo of that card to verify it."""
		if self.pan:
			self.pan = re.sub(r"\s", "", self.pan).upper()
			if not PAN_FORMAT.match(self.pan):
				frappe.throw(_("{0} is not a valid PAN. It has 10 characters, like ABCDE1234F.").format(self.pan))

	def check_ready_for_active(self):
		"""Photo and the fee payer's PAN are compulsory, checked when the volunteer is made Active rather than
		on every save, so records without them (from an enquiry, or migrated) still save."""
		if self.status != "Active" or not self.has_value_changed("status"):
			return
		required = (("photo", _("Photo")), ("pan", _("Fee Payer's PAN")), ("pan_file", _("Fee Payer's PAN Card")))
		missing = [label for field, label in required if not self.get(field)]
		if missing:
			frappe.throw(_("Fill in {0} before making the volunteer Active.").format(", ".join(missing)))

	def check_not_already_registered(self):
		"""Stop a second profile, employee or login for the same person. Migration sets flags.ignore_duplicate_check."""
		if self.flags.ignore_duplicate_check:
			return
		check_email_free(self.email)
		if self.mobile and frappe.db.exists("Volunteer", {"mobile": clean_mobile(self.mobile)}):
			frappe.throw(_("This mobile number is already registered with us."))

	def link_enquiry(self):
		"""Registration closes the person's open enquiry, so its follow-up calls stop."""
		enquiry = self.enquiry or frappe.db.get_value(
			"Volunteer Enquiry", {"email": self.email, "status": ("not in", CLOSED_ENQUIRY)}
		) or (self.mobile and frappe.db.get_value(
			"Volunteer Enquiry", {"mobile": clean_mobile(self.mobile), "status": ("not in", CLOSED_ENQUIRY)}
		))
		if not enquiry:
			return
		frappe.db.set_value("Volunteer Enquiry", enquiry, {"status": "Registered", "volunteer": self.name, "next_follow_up": None})
		close_todos("Volunteer Enquiry", enquiry)
		if not self.enquiry:
			self.db_set("enquiry", enquiry)

	@frappe.whitelist()
	def graduate(self):
		"""Coordinator's graduation check passed: the volunteer becomes Graduated and the certificate and LOR can be printed."""
		frappe.only_for(tuple(full_access_roles()))
		needed = flt(frappe.db.get_single_value("Volunteer Settings", "graduation_hours")) or 60
		if flt(self.total_hours) < needed:
			frappe.throw(_("{0} has {1} approved hours; graduation needs {2}.").format(self.full_name, self.total_hours, needed))
		self.status = "Graduated"
		self.status_reason = _("Completed {0} approved hours").format(self.total_hours)
		self.graduation_date = nowdate()
		self.save()
		close_todos("Volunteer", self.name, like="Graduation check%")
		return self.status
	def on_update(self):
		if self.status == "Active" and not self.employee:
			self.create_employee()

	def log_status_change(self):
		before = self.get_doc_before_save()
		old = before.status if before else None
		if old == self.status:
			return
		self.append(
			"status_history",
			{
				"date": nowdate(),
				"from_status": old,
				"to_status": self.status,
				"reason": self.status_reason,
				"changed_by": frappe.session.user,
			},
		)
		self.status_reason = None

	def make_id_files_private(self):
		for fieldname in PRIVATE_FIELDS:
			url = self.get(fieldname)
			if not url or url.startswith("/private/"):
				continue
			file_name = frappe.db.get_value("File", {"file_url": url, "attached_to_doctype": self.doctype})
			if file_name:
				file = frappe.get_doc("File", file_name)
				file.is_private = 1
				file.save(ignore_permissions=True)
				self.set(fieldname, file.file_url)

	def create_employee(self):
		"""Link the volunteer's existing Employee, or create one with a login the same way as for staff.

		Runs as the system user: the coordinator who marks a volunteer Active need not be allowed to
		create employees, users or user permissions.
		"""
		caller = frappe.session.user
		frappe.set_user("Administrator")
		try:
			self._create_employee()
		finally:
			frappe.set_user(caller)
		frappe.msgprint(_("Employee {0} and login {1} are ready.").format(self.employee, self.user_id), alert=True)

	def _create_employee(self):
		existing = frappe.db.get_value("Employee", {"user_id": self.email}) or frappe.db.get_value(
			"Employee", {"personal_email": self.email}
		)
		if existing:
			employee = frappe.get_doc("Employee", existing)
		else:
			missing = [label for field, label in (("gender", _("Gender")), ("date_of_birth", _("Date of Birth"))) if not self.get(field)]
			if missing:
				frappe.throw(_("Fill in {0} before making the volunteer Active.").format(", ".join(missing)))

			settings = frappe.get_cached_doc("Volunteer Settings")
			company = settings.company or frappe.defaults.get_global_default("company")
			if not company:
				frappe.throw(_("Set the Company in Volunteer Settings."))

			employee = frappe.get_doc(
				{
					"doctype": "Employee",
					"first_name": self.first_name,
					"middle_name": self.middle_name,
					"last_name": self.last_name,
					"gender": self.gender,
					"date_of_birth": self.date_of_birth,
					"date_of_joining": self.joining_date or nowdate(),
					"company": company,
					"employment_type": settings.employment_type or "Volunteer",
					"status": "Active",
					"cell_number": self.mobile,
					"personal_email": self.email,
					"prefered_contact_email": "Personal Email",
					"image": self.photo,
				}
			).insert(ignore_permissions=True)

		if not employee.user_id:
			user = frappe.db.get_value("User", self.email)
			if user:
				employee.user_id = user
				employee.save(ignore_permissions=True)
			else:
				# The coordinator who marks a volunteer Active need not be allowed to create users.
				user = frappe.get_doc(
					{
						"doctype": "User",
						"email": self.email,
						"first_name": self.first_name,
						"middle_name": self.middle_name,
						"last_name": self.last_name,
						"gender": self.gender,
						"birth_date": self.date_of_birth,
						"phone": self.mobile,
						"enabled": 1,
					}
				).insert(ignore_permissions=True)
				employee.user_id = user.name
				employee.save(ignore_permissions=True)

		if employee.employment_type != "Volunteer":
			employee.db_set("employment_type", "Volunteer")
		user = frappe.get_doc("User", employee.user_id)
		user.flags.ignore_permissions = True
		user.add_roles("Volunteer")

		self.db_set({"employee": employee.name, "user_id": employee.user_id})

