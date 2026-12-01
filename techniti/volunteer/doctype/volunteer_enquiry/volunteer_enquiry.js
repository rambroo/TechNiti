// Copyright (c) 2026, Rohan Rambhiya and contributors
// For license information, please see license.txt

frappe.ui.form.on("Volunteer Enquiry", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.volunteer) {
			frm.add_custom_button(__("Open Volunteer"), () => frappe.set_route("Form", "Volunteer", frm.doc.volunteer));
		} else if (!["Not Interested", "Not Responding"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Create Volunteer"), () =>
				frm.call("create_volunteer").then((r) => frappe.set_route("Form", "Volunteer", r.message))
			).addClass("btn-primary");
		}
		if (frm.doc.next_follow_up) {
			frm.dashboard.set_headline(
				__("Follow-up call {0} is due. Add a row below after you call.", [(frm.doc.follow_up_count || 0) + 1])
			);
		}
	},
});
