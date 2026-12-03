# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Roles and workflow for Website Change Request. Runs after each migrate and only adds what is missing."""

import frappe

ROLES = {
	"Website Requester": 1,  # raises change requests
	"Website Approver": 1,  # approves the request, then publishes the preview
	"Website Bot": 1,  # the GitHub Actions' API user
}

# state: (role that may edit in this state, workflow state style)
STATES = {
	"Draft": ("All", ""),
	"Pending Approval": ("Website Approver", "Warning"),
	"Approved": ("Website Bot", "Primary"),
	"Preview Ready": ("Website Approver", "Info"),
	"Publishing": ("Website Bot", "Primary"),
	"Live": ("Website Approver", "Success"),
	"Rejected": ("Website Approver", "Danger"),
	"Failed": ("Website Approver", "Danger"),
}

TRANSITIONS = [
	("Draft", "Submit", "Pending Approval", "All"),
	("Pending Approval", "Approve", "Approved", "Website Approver"),
	("Pending Approval", "Reject", "Rejected", "Website Approver"),
	("Approved", "Mark Preview Ready", "Preview Ready", "Website Bot"),
	("Approved", "Mark Failed", "Failed", "Website Bot"),
	("Preview Ready", "Publish", "Publishing", "Website Approver"),
	("Preview Ready", "Request Changes", "Approved", "Website Approver"),
	("Preview Ready", "Reject", "Rejected", "Website Approver"),
	("Publishing", "Mark Live", "Live", "Website Bot"),
	("Publishing", "Mark Failed", "Failed", "Website Bot"),
	("Failed", "Retry", "Approved", "Website Approver"),
	("Failed", "Reject", "Rejected", "Website Approver"),
]

def after_migrate():
	for role, desk_access in ROLES.items():
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": desk_access}).insert(
				ignore_permissions=True
			)

	setup_workflow()


def setup_workflow():
	for state, (_role, style) in STATES.items():
		if not frappe.db.exists("Workflow State", state):
			frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": state, "style": style}).insert(
				ignore_permissions=True
			)
	for action in {t[1] for t in TRANSITIONS}:
		if not frappe.db.exists("Workflow Action Master", action):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(
				ignore_permissions=True
			)

	if frappe.db.exists("Workflow", "Website Change Request"):
		return
	frappe.get_doc(
		{
			"doctype": "Workflow",
			"workflow_name": "Website Change Request",
			"document_type": "Website Change Request",
			"workflow_state_field": "workflow_state",
			"is_active": 1,
			"send_email_alert": 0,
			"states": [
				{"state": state, "doc_status": "0", "allow_edit": role} for state, (role, _style) in STATES.items()
			],
			"transitions": [
				{"state": s, "action": a, "next_state": n, "allowed": r, "allow_self_approval": 1}
				for s, a, n, r in TRANSITIONS
			],
		}
	).insert(ignore_permissions=True)
