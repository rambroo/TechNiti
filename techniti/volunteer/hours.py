# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Volunteer hours: punch sessions, Hours Claims and the totals on the Volunteer.

A session is one IN punch followed by an OUT punch on the same day (Employee Checkin,
from the attendance app). Each becomes a Volunteer Activity Log in status Pending. The
volunteer (or the month-end job) puts the waiting sessions into an Hours Claim; the
coordinator or the CEO approves or rejects each one. Only approved logs count.
"""

import frappe
from frappe import _
from frappe.desk.form.assign_to import add as assign_to, close_all_assignments
from frappe.utils import flt, get_datetime, get_last_day, getdate, now_datetime, nowdate, time_diff_in_hours

APPROVER_ROLES = ("Volunteer Coordinator", "CEO")
MIN_SESSION_HOURS = 5 / 60


def sync_sessions(volunteer):
	"""Turn this volunteer's unprocessed IN/OUT punches into Pending Activity Logs. Returns how many were made."""
	employee, start = frappe.db.get_value("Volunteer", volunteer, ["employee", "joining_date"])
	if not employee:
		return 0

	# Only punches after the last session already made, and after any opening balance from migration.
	last_out = frappe.db.get_value(
		"Volunteer Activity Log",
		{"volunteer": volunteer, "source": "App Punch"},
		"max(out_time)",
	)
	opening = frappe.db.get_value(
		"Volunteer Activity Log",
		{"volunteer": volunteer, "source": "Opening Balance"},
		"max(date)",
	)
	since = max(
		[get_datetime(d) for d in (last_out, opening and f"{opening} 23:59:59", start) if d],
		default=None,
	)

	filters = {"employee": employee}
	if since:
		filters["time"] = (">", since)
	punches = frappe.get_all(
		"Employee Checkin", filters=filters, fields=["name", "log_type", "time"], order_by="time asc"
	)

	made = 0
	open_in = None
	for p in punches:
		if p.log_type == "IN":
			# Two INs in a row: the first one never got its OUT, so it is dropped.
			open_in = p
		elif p.log_type == "OUT" and open_in and getdate(open_in.time) == getdate(p.time):
			ref = f"{open_in.name}|{p.name}"
			# A punch out straight after punching in (a mistake) is not a session.
			too_short = time_diff_in_hours(p.time, open_in.time) < MIN_SESSION_HOURS
			if not too_short and not frappe.db.exists("Volunteer Activity Log", {"external_reference": ref}):
				frappe.get_doc(
					{
						"doctype": "Volunteer Activity Log",
						"volunteer": volunteer,
						"date": getdate(open_in.time),
						"source": "App Punch",
						"in_time": open_in.time,
						"out_time": p.time,
						"external_reference": ref,
					}
				).insert(ignore_permissions=True)
				made += 1
			open_in = None
		else:
			open_in = None

	if made:
		update_volunteer_hours(volunteer)
	return made


def sync_all_sessions():
	"""Daily: make sessions for every Active volunteer, then raise month-end claims on the last day."""
	for volunteer in frappe.get_all("Volunteer", filters={"status": "Active", "employee": ("is", "set")}, pluck="name"):
		sync_sessions(volunteer)

	if getdate(nowdate()) == get_last_day(nowdate()) and frappe.db.get_single_value(
		"Volunteer Settings", "raise_claims_at_month_end"
	):
		for volunteer in frappe.get_all(
			"Volunteer Activity Log", filters={"status": "Pending"}, pluck="volunteer", distinct=True
		):
			create_claim(volunteer, raised_by="Month End", sync=False)


def create_claim(volunteer, raised_by="Coordinator", sync=True):
	"""Put every Pending session of the volunteer into one new Hours Claim and assign it to the approvers."""
	if sync:
		sync_sessions(volunteer)

	logs = frappe.get_all(
		"Volunteer Activity Log",
		filters={"volunteer": volunteer, "status": "Pending"},
		fields=["name", "date", "source", "in_time", "out_time", "hours", "activities_performed"],
		order_by="date asc, in_time asc",
	)
	if not logs:
		frappe.throw(_("There are no sessions waiting for approval."))

	claim = frappe.get_doc(
		{
			"doctype": "Volunteer Hours Claim",
			"volunteer": volunteer,
			"raised_by": raised_by,
			"from_date": logs[0].date,
			"to_date": logs[-1].date,
			"sessions": [
				{
					"activity_log": log.name,
					"date": log.date,
					"source": log.source,
					"in_time": log.in_time,
					"out_time": log.out_time,
					"hours": log.hours,
					"activities_performed": log.activities_performed,
				}
				for log in logs
			],
		}
	).insert(ignore_permissions=True)

	for log in logs:
		frappe.db.set_value("Volunteer Activity Log", log.name, {"status": "Claimed", "hours_claim": claim.name})

	approvers = get_approvers(volunteer)
	if approvers:
		assign_to(
			{
				"doctype": "Volunteer Hours Claim",
				"name": claim.name,
				"assign_to": approvers,
				"description": _("Approve {0} hours for {1}").format(claim.total_hours, claim.volunteer_name),
			},
			ignore_permissions=True,
		)
	return claim


def get_approvers(volunteer):
	"""The volunteer's coordinator if they have a user, otherwise everyone with the coordinator role."""
	coordinator = frappe.db.get_value("Volunteer", volunteer, "coordinator")
	user = coordinator and frappe.db.get_value("Employee", coordinator, "user_id")
	if user:
		return [user]
	return frappe.get_all(
		"Has Role",
		filters={"role": "Volunteer Coordinator", "parenttype": "User", "parent": ("not in", ("Administrator", "Guest"))},
		pluck="parent",
		distinct=True,
	)


def can_approve(user=None):
	user = user or frappe.session.user
	return user == "Administrator" or bool(set(APPROVER_ROLES) & set(frappe.get_roles(user)))


def apply_claim(claim):
	"""On submit: write each session's decision onto its Activity Log."""
	approved_on = now_datetime()
	for row in claim.sessions:
		frappe.db.set_value(
			"Volunteer Activity Log",
			row.activity_log,
			{
				"status": "Approved" if row.decision == "Approve" else "Rejected",
				"approved_by": frappe.session.user,
				"approved_on": approved_on,
				"approver_remark": row.remark,
			},
		)
	close_all_assignments("Volunteer Hours Claim", claim.name)
	update_volunteer_hours(claim.volunteer)


def reopen_claim(claim):
	"""On cancel: the sessions go back to Pending so they can be claimed again."""
	for row in claim.sessions:
		frappe.db.set_value(
			"Volunteer Activity Log",
			row.activity_log,
			{"status": "Pending", "hours_claim": None, "approved_by": None, "approved_on": None, "approver_remark": None},
		)
	update_volunteer_hours(claim.volunteer)


def update_volunteer_hours(volunteer):
	"""Recalculate approved and waiting hours on the Volunteer, and add any milestone now due."""
	rows = frappe.get_all(
		"Volunteer Activity Log",
		filters={"volunteer": volunteer, "status": ("in", ("Pending", "Claimed", "Approved"))},
		fields=["status", "sum(hours) as hours", "max(date) as last_date"],
		group_by="status",
	)
	approved = sum(flt(r.hours) for r in rows if r.status == "Approved")
	pending = sum(flt(r.hours) for r in rows if r.status != "Approved")
	last_date = max((r.last_date for r in rows if r.status == "Approved" and r.last_date), default=None)

	frappe.db.set_value(
		"Volunteer",
		volunteer,
		{"total_hours": flt(approved, 2), "pending_hours": flt(pending, 2), "last_activity_date": last_date},
	)
	add_due_milestones(volunteer, approved)


def add_due_milestones(volunteer, approved_hours):
	reached = frappe.get_all(
		"Volunteer Milestone", filters={"hours": ("<=", approved_hours)}, fields=["name", "hours"], order_by="hours asc"
	)
	if not reached:
		return
	doc = frappe.get_doc("Volunteer", volunteer)
	have = {row.milestone for row in doc.milestones}
	new = [m for m in reached if m.name not in have]
	if not new:
		return
	for m in new:
		doc.append("milestones", {"milestone": m.name, "hours": m.hours, "status": "Due", "due_on": nowdate()})
	doc.flags.ignore_permissions = True
	doc.save()


def session_hours(in_time, out_time):
	if out_time <= in_time:
		frappe.throw(_("Out time must be after in time."))
	return flt(time_diff_in_hours(out_time, in_time), 2)
