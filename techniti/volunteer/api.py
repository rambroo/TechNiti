# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Endpoints for the attendance app.

A volunteer only ever gets their own record: every call looks the volunteer up from the
signed-in user, never from an argument. An approver only sees and decides the claims routed
to them (by activity type), or every unrouted claim if they are a coordinator or the CEO.
"""

import json

import frappe
from frappe import _
from frappe.utils import cint, flt, get_datetime, getdate

from techniti.volunteer.feedback import record_feedback
from techniti.volunteer.hours import can_approve, create_claim, sync_sessions
from techniti.volunteer.utils import coordinator_role

LOG_FIELDS = [
	"name", "date", "source", "in_time", "out_time", "hours", "status",
	"activity_type", "location", "activities_performed", "approver_remark", "hours_claim",
]


def _my_volunteer():
	return frappe.db.get_value("Volunteer", {"user_id": frappe.session.user})


def _require_volunteer():
	volunteer = _my_volunteer()
	if not volunteer:
		frappe.throw(_("Your login is not linked to a volunteer record."), frappe.PermissionError)
	return volunteer


def _require_approver():
	if not can_approve():
		frappe.throw(_("Only an hours approver can do this."), frappe.PermissionError)


def _my_pending_claims():
	claims = frappe.get_all(
		"Volunteer Hours Claim",
		filters={"docstatus": 0},
		fields=["name", "volunteer", "volunteer_name", "from_date", "to_date", "total_hours", "raised_by",
				"approver_role", "creation"],
		order_by="creation asc",
	)
	return [c for c in claims if can_approve(claim=c)]


@frappe.whitelist()
def get_app_context():
	"""What the app needs after sign-in: the volunteer summary (or None) and whether to show Approvals."""
	volunteer = _my_volunteer()
	approver = can_approve()
	return {
		"volunteer": _summary(volunteer) if volunteer else None,
		"can_approve": approver,
		"pending_approvals": len(_my_pending_claims()) if approver else 0,
		"feedback_issue_below": cint(frappe.db.get_single_value("Volunteer Settings", "issue_below_stars")) or 3,
	}


def _summary(volunteer):
	sync_sessions(volunteer)
	v = frappe.db.get_value(
		"Volunteer",
		volunteer,
		["name", "gr_number", "full_name", "status", "coordinator_name", "total_hours", "pending_hours",
		 "last_activity_date", "joining_date"],
		as_dict=True,
	)
	graduation_hours = flt(frappe.db.get_single_value("Volunteer Settings", "graduation_hours")) or 60
	next_milestone = frappe.db.get_value(
		"Volunteer Milestone", {"hours": (">", flt(v.total_hours))}, ["reward", "hours"], as_dict=True, order_by="hours asc"
	)
	v.update(
		{
			"graduation_hours": graduation_hours,
			"next_milestone": next_milestone,
			"milestones": frappe.get_all(
				"Volunteer Milestone Tracker",
				filters={"parent": volunteer, "parenttype": "Volunteer"},
				fields=["milestone", "hours", "status", "due_on", "done_on"],
				order_by="hours asc",
			),
			"unclaimed_sessions": frappe.db.count("Volunteer Activity Log", {"volunteer": volunteer, "status": "Pending"}),
		}
	)
	return v


@frappe.whitelist()
def get_my_sessions(status=None, limit=50):
	volunteer = _require_volunteer()
	sync_sessions(volunteer)
	filters = {"volunteer": volunteer}
	if status:
		filters["status"] = status
	return frappe.get_all(
		"Volunteer Activity Log",
		filters=filters,
		fields=LOG_FIELDS,
		order_by="date desc, in_time desc",
		limit=min(cint(limit) or 50, 200),
	)


@frappe.whitelist(methods=["POST"])
def request_approval():
	"""Volunteer taps Request approval: all waiting sessions go into one Hours Claim."""
	volunteer = _require_volunteer()
	claims = create_claim(volunteer, raised_by="Volunteer")
	return {
		"name": ", ".join(c.name for c in claims),
		"total_hours": flt(sum(c.total_hours for c in claims), 2),
		"sessions": sum(len(c.sessions) for c in claims),
	}


@frappe.whitelist()
def get_my_claims(limit=20):
	volunteer = _require_volunteer()
	return frappe.get_all(
		"Volunteer Hours Claim",
		filters={"volunteer": volunteer, "docstatus": ("<", 2)},
		fields=["name", "from_date", "to_date", "status", "total_hours", "approved_hours", "creation"],
		order_by="creation desc",
		limit=min(cint(limit) or 20, 100),
	)


@frappe.whitelist(methods=["POST"])
def add_manual_log(date, hours=None, in_time=None, out_time=None, activity_type=None, location=None,
				   activities_performed=None, difficulties=None):
	"""Work done away from the punch (e.g. an online lecture). It waits for approval like any session."""
	volunteer = _require_volunteer()
	if getdate(date) > getdate():
		frappe.throw(_("The date cannot be in the future."))
	log = frappe.get_doc(
		{
			"doctype": "Volunteer Activity Log",
			"volunteer": volunteer,
			"date": date,
			"source": "Manual",
			"in_time": in_time and get_datetime(in_time),
			"out_time": out_time and get_datetime(out_time),
			"hours": flt(hours),
			"activity_type": activity_type,
			"location": location,
			"activities_performed": activities_performed,
			"difficulties": difficulties,
		}
	).insert(ignore_permissions=True)
	return log.name


@frappe.whitelist()
def get_log_options():
	return {
		"activity_types": frappe.get_all("Volunteer Activity Type", pluck="name", order_by="name"),
		"locations": frappe.get_all("Volunteer Location", pluck="name", order_by="name"),
	}


@frappe.whitelist()
def get_pending_claims():
	_require_approver()
	return _my_pending_claims()


@frappe.whitelist()
def get_claim(name):
	claim = frappe.get_doc("Volunteer Hours Claim", name)
	if not can_approve(claim=claim) and claim.volunteer != _my_volunteer():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return {
		"name": claim.name,
		"volunteer": claim.volunteer,
		"volunteer_name": claim.volunteer_name,
		"status": claim.status,
		"docstatus": claim.docstatus,
		"total_hours": claim.total_hours,
		"approved_hours": claim.approved_hours,
		"sessions": [
			{k: row.get(k) for k in ("name", "activity_log", "date", "source", "activity_type", "in_time", "out_time", "hours",
									 "activities_performed", "decision", "remark")}
			for row in claim.sessions
		],
	}


@frappe.whitelist(methods=["POST"])
def decide_claim(name, decisions=None):
	"""Approve the claim. `decisions` = [{"row": <session row name>, "decision": "Reject", "remark": "..."}];
	rows left out are approved."""
	claim = frappe.get_doc("Volunteer Hours Claim", name)
	if not can_approve(claim=claim):
		frappe.throw(_("These hours go to the {0} role for approval.").format(claim.approver_role or coordinator_role()),
					 frappe.PermissionError)
	if claim.docstatus != 0:
		frappe.throw(_("This claim has already been decided."))

	by_row = {d.get("row"): d for d in (json.loads(decisions) if isinstance(decisions, str) else decisions or [])}
	for row in claim.sessions:
		d = by_row.get(row.name)
		if d:
			row.decision = "Reject" if d.get("decision") == "Reject" else "Approve"
			row.remark = d.get("remark")
	claim.flags.ignore_permissions = True
	claim.submit()
	return {"name": claim.name, "status": claim.status, "approved_hours": claim.approved_hours}


@frappe.whitelist(methods=["POST"])
def submit_session_feedback(rating, activity_type=None, remarks=None, problem=None, punch_time=None):
	"""The volunteer's rating of the session they just punched out of. A low rating raises an issue."""
	volunteer = _require_volunteer()
	return record_feedback(volunteer, cint(rating), activity_type, remarks, problem, punch_time)
