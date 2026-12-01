# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Follow-up calls for enquiries that have not registered yet.

Runs daily, but only puts tasks on the coordinators' dashboard on the follow-up days set in
Volunteer Settings (Friday and Saturday by default, before the Sunday induction). The first call
is due a couple of days after the enquiry, then every few days, up to the set number of calls.
The coordinator closes a task by adding the call to the enquiry's Follow-up Calls table.
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, nowdate

from techniti.volunteer.utils import CLOSED_ENQUIRY, coordinator_users, make_todo

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def run_follow_ups(today=None):
	today = getdate(today or nowdate())
	settings = frappe.get_cached_doc("Volunteer Settings")
	days = {d.strip().title() for d in (settings.follow_up_weekdays or "Friday, Saturday").split(",")}
	if WEEKDAYS[today.weekday()] not in days:
		return 0

	max_calls = cint(settings.max_follow_ups) or 3
	first_after = cint(settings.first_follow_up_after_days)
	gap = cint(settings.follow_up_gap_days) or 5
	users = coordinator_users()
	next_induction = next_weekday(today, settings.induction_weekday or "Sunday")

	made = 0
	for e in frappe.get_all(
		"Volunteer Enquiry",
		filters={"status": ("not in", CLOSED_ENQUIRY), "volunteer": ("is", "not set")},
		fields=["name", "full_name", "mobile", "status", "creation", "follow_up_count"],
	):
		count = cint(e.follow_up_count)
		if count >= max_calls or frappe.db.exists(
			"ToDo", {"reference_type": "Volunteer Enquiry", "reference_name": e.name, "status": "Open"}
		):
			continue
		last_call = frappe.db.get_value(
			"Volunteer Enquiry Follow Up", {"parent": e.name, "parenttype": "Volunteer Enquiry"}, "max(date)"
		)
		due = add_days(getdate(last_call), gap) if last_call else add_days(getdate(e.creation), first_after)
		if getdate(due) > today:
			continue

		make_todo(
			users,
			"Volunteer Enquiry",
			e.name,
			_("Follow-up call {0} of {1}: {2} ({3}) is {4} and not registered yet. Next induction: {5}.").format(
				count + 1, max_calls, e.full_name, e.mobile, e.status, frappe.format(next_induction, "Date")
			),
			date=today,
		)
		frappe.db.set_value("Volunteer Enquiry", e.name, "next_follow_up", today, update_modified=False)
		made += 1
	return made


def next_weekday(today, weekday):
	ahead = (WEEKDAYS.index(weekday) - today.weekday()) % 7
	return add_days(today, ahead)
