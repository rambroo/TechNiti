# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

import frappe
import requests
from frappe import _
from frappe.model.document import Document

# Workflow states that start a GitHub Action, and the repository_dispatch event each one sends.
DISPATCH_EVENTS = {"Approved": "wcr-approved", "Publishing": "wcr-publish"}


class WebsiteChangeRequest(Document):
	def before_insert(self):
		self.requested_by = self.requested_by or frappe.session.user

	def validate(self):
		before = self.get_doc_before_save()
		if (
			before
			and before.workflow_state == "Preview Ready"
			and self.workflow_state == "Approved"
			and not (self.reviewer_comment or "").strip()
		):
			frappe.throw(_("Write what should change in Reviewer Comment and save, then click Request Changes."))

	def on_update(self):
		# Only on the move into the state: the bot's own saves later must not start the Action again.
		event = DISPATCH_EVENTS.get(self.workflow_state)
		if event and self.has_value_changed("workflow_state"):
			# Not "event=": frappe.enqueue keeps that keyword for itself.
			frappe.enqueue(dispatch, enqueue_after_commit=True, name=self.name, event_type=event)


def dispatch(name, event_type):
	"""Start the make-change or publish GitHub Action for this request."""
	settings = frappe.get_single("Website Request Settings")
	if not settings.enabled:
		frappe.get_doc("Website Change Request", name).add_comment(
			"Info", _("Website automation is switched off in Website Request Settings, so nothing was started.")
		)
		return

	try:
		r = requests.post(
			f"https://api.github.com/repos/{settings.github_repo}/dispatches",
			headers={
				"Accept": "application/vnd.github+json",
				"Authorization": f"Bearer {settings.get_password('github_token', raise_exception=False)}",
				"X-GitHub-Api-Version": "2022-11-28",
			},
			json={"event_type": event_type, "client_payload": {"request": name}},
			timeout=30,
		)
		r.raise_for_status()
	except Exception as e:
		frappe.log_error(f"Website Change Request {name}: GitHub dispatch failed")
		frappe.db.set_value(
			"Website Change Request",
			name,
			{"workflow_state": "Failed", "deploy_log": _("Could not start the GitHub Action: {0}").format(e)},
		)
