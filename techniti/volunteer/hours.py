# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Volunteer hours: punch sessions, Hours Claims and the totals on the Volunteer.

A session is one IN punch followed by an OUT punch on the same day (Employee Checkin,
from the attendance app). Each becomes a Volunteer Activity Log in status Pending. The
volunteer confirms each session's hours with the feedback at punch out, which sends it for
approval (the Hours tab and the month-end job send anything left waiting) as an Hours Claim; the
role set for the session's activity type in Volunteer Settings approves or rejects each one,
so one request can become several claims. Only approved logs count.
"""

import frappe
from frappe import _
from frappe.desk.form.assign_to import close_all_assignments
from frappe.utils import add_to_date, flt, get_datetime, get_last_day, getdate, now_datetime, nowdate, time_diff_in_hours

from techniti.volunteer.utils import assign, coordinator_users, full_access_roles, make_todo, role_users

MIN_SESSION_HOURS = 5 / 60


def sync_sessions(volunteer, send=True):
	"""Turn this volunteer's unprocessed IN/OUT punches into Pending Activity Logs. Returns how many were made.

	A session the volunteer already confirmed at punch out (feedback sent before the punch reached
	the server) goes for approval straight away, unless send is False."""
	employee, start, usual_type = frappe.db.get_value(
		"Volunteer", volunteer, ["employee", "joining_date", "volunteering_type"]
	)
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
	confirmed = False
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
				# What the volunteer did comes from the feedback they gave at punch out.
				feedback = session_feedback(volunteer, p.time)
				log = frappe.get_doc(
					{
						"doctype": "Volunteer Activity Log",
						"volunteer": volunteer,
						"date": getdate(open_in.time),
						"source": "App Punch",
						"in_time": open_in.time,
						"out_time": p.time,
						"external_reference": ref,
						"activity_type": (feedback and feedback.activity_type) or usual_type,
						"activities_performed": feedback and feedback.remarks,
					}
				).insert(ignore_permissions=True)
				if feedback:
					frappe.db.set_value("Volunteer Session Feedback", feedback.name, "activity_log", log.name)
					confirmed = True
				made += 1
			open_in = None
		else:
			open_in = None

	if made:
		update_volunteer_hours(volunteer)
	if confirmed and send:
		create_claim(volunteer, raised_by="Volunteer", sync=False)
	return made


def send_confirmed_session(volunteer, feedback):
	"""Punch-out feedback confirms the session's hours: send it (and anything else waiting) for approval.

	Returns the hours sent, or 0 when the punch has not reached the server yet; sync_sessions
	sends it when it does."""
	sync_sessions(volunteer, send=False)
	log = frappe.db.get_value("Volunteer Session Feedback", feedback.name, "activity_log")
	if not log:
		# The session was made before the feedback came in, e.g. by the app refreshing in between.
		out_time = get_datetime(feedback.punch_out_time)
		log = frappe.db.get_value(
			"Volunteer Activity Log",
			{
				"volunteer": volunteer,
				"source": "App Punch",
				"status": "Pending",
				"out_time": ("between", (add_to_date(out_time, minutes=-10), add_to_date(out_time, minutes=10))),
			},
		)
		if not log or frappe.db.exists("Volunteer Session Feedback", {"activity_log": log}):
			return 0
		values = {"activity_type": feedback.activity_type, "activities_performed": feedback.remarks}
		frappe.db.set_value("Volunteer Activity Log", log, {k: v for k, v in values.items() if v})
		feedback.db_set("activity_log", log)
	if frappe.db.get_value("Volunteer Activity Log", log, "status") != "Pending":
		return 0
	return flt(sum(c.total_hours for c in create_claim(volunteer, raised_by="Volunteer", sync=False)), 2)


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


def session_feedback(volunteer, out_time):
	"""The feedback given at this punch out (sent within a few minutes of it), if any."""
	out_time = get_datetime(out_time)
	for fb in frappe.get_all(
		"Volunteer Session Feedback",
		filters={"volunteer": volunteer, "date": getdate(out_time), "activity_log": ("is", "not set")},
		fields=["name", "activity_type", "remarks", "punch_out_time"],
	):
		if fb.punch_out_time and abs((get_datetime(fb.punch_out_time) - out_time).total_seconds()) <= 600:
			return fb


def approver_role_for(activity_type):
	"""The role that approves this activity type (Volunteer Settings > Approval roles); None means the coordinators."""
	return activity_type and frappe.db.get_value(
		"Volunteer Approval Role", {"parent": "Volunteer Settings", "activity_type": activity_type}, "approver_role"
	)


def approver_roles():
	return set(frappe.get_all("Volunteer Approval Role", filters={"parent": "Volunteer Settings"}, pluck="approver_role"))


def create_claim(volunteer, raised_by="Coordinator", sync=True):
	"""Put the volunteer's Pending sessions into Hours Claims, one per approver role, and assign each claim.

	Returns the claims made."""
	if sync:
		sync_sessions(volunteer, send=False)

	logs = frappe.get_all(
		"Volunteer Activity Log",
		filters={"volunteer": volunteer, "status": "Pending"},
		fields=["name", "date", "source", "in_time", "out_time", "hours", "activities_performed", "activity_type"],
		order_by="date asc, in_time asc",
	)
	if not logs:
		frappe.throw(_("There are no sessions waiting for approval."))

	usual_type = frappe.db.get_value("Volunteer", volunteer, "volunteering_type")
	groups = {}
	for log in logs:
		log.activity_type = log.activity_type or usual_type
		groups.setdefault(approver_role_for(log.activity_type), []).append(log)

	return [make_claim(volunteer, raised_by, role, group) for role, group in groups.items()]


def make_claim(volunteer, raised_by, approver_role, logs):
	claim = frappe.get_doc(
		{
			"doctype": "Volunteer Hours Claim",
			"volunteer": volunteer,
			"raised_by": raised_by,
			"approver_role": approver_role,
			"from_date": logs[0].date,
			"to_date": logs[-1].date,
			"sessions": [
				{
					"activity_log": log.name,
					"date": log.date,
					"source": log.source,
					"activity_type": log.activity_type,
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

	description = _("Approve {0} hours for {1}").format(claim.total_hours, claim.volunteer_name)
	approvers = role_users(approver_role) if approver_role else get_approvers(volunteer)
	if approver_role and not approvers:
		# Nobody can approve until someone is given the role: tell the coordinators.
		approvers = coordinator_users()
		description = _("No user has the role {0}, so nobody can approve {1} hours for {2}. Give the role to the right person.").format(
			approver_role, claim.total_hours, claim.volunteer_name
		)
	if approvers:
		assign("Volunteer Hours Claim", claim.name, approvers, description)
	return claim


def get_approvers(volunteer):
	"""Users with the coordinator role. The volunteer's own coordinator first, if they hold the role."""
	users = coordinator_users()
	coordinator = frappe.db.get_value("Volunteer", volunteer, "coordinator")
	user = coordinator and frappe.db.get_value("Employee", coordinator, "user_id")
	return [user] if user in users else users


def can_approve(user=None, claim=None):
	"""Without a claim: may this user approve anything (shows the app's Approvals tab)?
	With a claim: users with its approver role may; a claim with no approver role goes to the coordinator role and the CEO."""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if user == "Administrator" or "System Manager" in roles:
		return True
	if claim is None:
		return bool((full_access_roles() | approver_roles()) & roles)
	if claim.approver_role:
		return claim.approver_role in roles
	return bool(full_access_roles() & roles)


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
	flag_graduation(volunteer, approved)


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

	users = milestone_owners(doc)
	for m in new:
		make_todo(users, "Volunteer", volunteer, _("Milestone reward due: {0} for {1} ({2} hours).").format(m.name, doc.full_name, m.hours))


def milestone_owners(doc):
	return get_approvers(doc.name)


def flag_graduation(volunteer, approved_hours):
	"""Approved hours reached the graduation mark: the coordinator does the graduation check."""
	needed = flt(frappe.db.get_single_value("Volunteer Settings", "graduation_hours")) or 60
	doc = frappe.get_cached_doc("Volunteer", volunteer)
	if approved_hours < needed or doc.status != "Active":
		return
	if frappe.db.exists("ToDo", {"reference_type": "Volunteer", "reference_name": volunteer, "description": ("like", "Graduation check%")}):
		return
	make_todo(
		milestone_owners(doc),
		"Volunteer",
		volunteer,
		_("Graduation check: {0} has {1} approved hours. Open the volunteer and click Graduate.").format(doc.full_name, approved_hours),
	)


def session_hours(in_time, out_time):
	if out_time <= in_time:
		frappe.throw(_("Out time must be after in time."))
	return flt(time_diff_in_hours(out_time, in_time), 2)
