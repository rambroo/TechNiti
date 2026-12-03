// Copyright (c) 2026, Rohan Rambhiya and contributors
// For license information, please see license.txt

const WCR_NOTES = {
	"Pending Approval": __("Waiting for a Website Approver to approve or reject this request."),
	Approved: __("Claude is making this change. The preview link appears here in a few minutes; reload to check."),
	"Preview Ready": __("Open the preview. If it is right, click Publish. If not, write a Reviewer Comment, save, then click Request Changes."),
	Publishing: __("Putting the change on the live site. Reload in a minute or two."),
	Failed: __("Something went wrong; see Log. Retry runs it again, or Reject closes the request."),
};

frappe.ui.form.on("Website Change Request", {
	refresh(frm) {
		if (WCR_NOTES[frm.doc.workflow_state]) {
			frm.set_intro(WCR_NOTES[frm.doc.workflow_state], frm.doc.workflow_state === "Failed" ? "red" : "blue");
		}
		if (frm.doc.preview_url && frm.doc.workflow_state !== "Live") {
			frm.add_custom_button(__("Open Preview"), () => window.open(frm.doc.preview_url, "_blank"));
		}
	},
});
