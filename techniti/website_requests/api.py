# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Endpoints the website GitHub Actions call, logged in as the Website Bot user."""

import frappe
from frappe import _
from frappe.utils import cint, now_datetime

# stage -> (state the request must be in, state on success)
STAGES = {"make": ("Approved", "Preview Ready"), "publish": ("Publishing", "Live")}


def check_bot():
	if not {"Website Bot", "System Manager"} & set(frappe.get_roles()):
		frappe.throw(_("Only the Website Bot can do this."), frappe.PermissionError)


@frappe.whitelist()
def get_request(name):
	"""Everything Claude needs to make the change, including the attached files."""
	check_bot()
	doc = frappe.get_doc("Website Change Request", name)
	return {
		"name": doc.name,
		"title": doc.title,
		"page_url": doc.page_url,
		"priority": doc.priority,
		"change_description": doc.change_description,
		"reviewer_comment": doc.reviewer_comment,
		"previous_summary": doc.change_summary,
		"workflow_state": doc.workflow_state,
		"attachments": frappe.get_all(
			"File",
			filters={"attached_to_doctype": doc.doctype, "attached_to_name": doc.name, "is_folder": 0},
			fields=["file_name", "file_url", "is_private"],
		),
	}


@frappe.whitelist(methods=["POST"])
def report(name, stage, ok, preview_url=None, pr_url=None, summary=None, log=None):
	"""Write an Action's result back and move the request on (or to Failed) in one save."""
	check_bot()
	if stage not in STAGES:
		frappe.throw(_("Unknown stage {0}").format(stage))
	from_state, success_state = STAGES[stage]

	doc = frappe.get_doc("Website Change Request", name)
	if doc.workflow_state != from_state:
		frappe.throw(_("{0} is {1}, not {2}.").format(name, doc.workflow_state, from_state))

	ok = cint(ok)
	for field, value in (("preview_url", preview_url), ("pr_url", pr_url), ("change_summary", summary), ("deploy_log", log)):
		if value:
			doc.set(field, value)
	if ok and stage == "make":
		doc.reviewer_comment = None
	if ok and stage == "publish":
		doc.published_on = now_datetime()
	doc.workflow_state = success_state if ok else "Failed"
	doc.save()
	return doc.workflow_state
