# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, nowdate, validate_email_address

PRIVATE_FIELDS = ("aadhaar_file", "pan_file")
# Commonly mistyped mail domains; an enquiry with one of these is almost certainly a typo.
EMAIL_TYPO_DOMAINS = ("gmial.com", "gamil.com", "gmai.com", "gmail.con", "gmail.co", "gnail.com", "yahooo.com", "yaho.com", "hotmial.com", "outlok.com")
FAKE_MOBILES = ("1234567890", "9876543210", "0123456789")


class Volunteer(Document):
	def autoname(self):
		# GR Number is the volunteer's ID. Migrated volunteers keep theirs; new ones take the next number.
		if not self.gr_number:
			self.gr_number = cint(frappe.db.get_single_value("Volunteer Settings", "next_gr_number")) or 1
		if frappe.db.exists("Volunteer", str(self.gr_number)):
			frappe.throw(_("GR Number {0} is already used.").format(self.gr_number))
		self.name = str(self.gr_number)

	def before_insert(self):
		if frappe.form_dict.get("web_form") == "volunteering-step-1":
			self.status = "Enquiry"
		if self.first_name and not self.last_name and " " in self.first_name.strip():
			self.first_name, self.last_name = self.first_name.strip().rsplit(" ", 1)
		self.email = (self.email or "").strip().lower()
		self.check_not_already_registered()

	def after_insert(self):
		next_number = cint(frappe.db.get_single_value("Volunteer Settings", "next_gr_number"))
		if self.gr_number >= next_number:
			frappe.db.set_single_value("Volunteer Settings", "next_gr_number", self.gr_number + 1)

	def validate(self):
		self.clean_contact_details()
		self.full_name = " ".join(filter(None, [self.first_name, self.middle_name, self.last_name]))
		if self.aadhaar_last4 and (len(self.aadhaar_last4) != 4 or not self.aadhaar_last4.isdigit()):
			frappe.throw(_("Enter only the last 4 digits of the Aadhaar number."))
		self.log_status_change()
		self.make_id_files_private()

	def clean_contact_details(self):
		if self.email and (self.is_new() or self.has_value_changed("email")):
			self.email = self.email.strip().lower()
			validate_email_address(self.email, throw=True)
			if self.email.split("@")[-1] in EMAIL_TYPO_DOMAINS:
				frappe.throw(_("Please check the email address. Did you mean {0}?").format(self.email.split("@")[0] + "@gmail.com"))
		for fieldname in ("mobile", "alternate_mobile"):
			if self.get(fieldname) and (self.is_new() or self.has_value_changed(fieldname)):
				self.set(fieldname, clean_mobile(self.get(fieldname)))

	def check_not_already_registered(self):
		"""Stop a second profile, employee or login for the same person. Migration sets flags.ignore_duplicate_check."""
		if self.flags.ignore_duplicate_check:
			return
		taken = _("This email is already registered with us. If you are already a volunteer or part of the team, sign in instead or ask the volunteer team for help.")
		if frappe.db.exists("Volunteer", {"email": self.email}) or frappe.db.exists("User", {"email": self.email}) or frappe.db.exists("User", self.email):
			frappe.throw(taken)
		for field in ("user_id", "personal_email", "company_email", "prefered_email"):
			if frappe.db.exists("Employee", {field: self.email}):
				frappe.throw(taken)
		if self.mobile and frappe.db.exists("Volunteer", {"mobile": self.mobile}):
			frappe.throw(_("This mobile number is already registered with us."))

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
