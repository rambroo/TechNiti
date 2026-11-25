// Copyright (c) 2026, Rohan Rambhiya and contributors
// For license information, please see license.txt

frappe.ui.form.on("Volunteer", {
	refresh(frm) {
		if (frm.is_new()) return;
		const print = (format) =>
			window.open(
				`/printview?doctype=Volunteer&name=${encodeURIComponent(frm.doc.name)}&format=${encodeURIComponent(format)}&no_letterhead=1`
			);

		if (frm.doc.status === "Graduated") {
			frm.add_custom_button(__("Certificate"), () => print("Volunteer Certificate"), __("Print"));
			frm.add_custom_button(__("Letter of Recommendation"), () => print("Volunteer LOR"), __("Print"));
		} else if (frm.doc.status === "Active") {
			frappe.db.get_single_value("Volunteer Settings", "graduation_hours").then((needed) => {
				if ((frm.doc.total_hours || 0) < (needed || 60)) return;
				frm.add_custom_button(__("Graduate"), () =>
					frappe.confirm(
						__("Mark {0} as Graduated with {1} approved hours?", [frm.doc.full_name, frm.doc.total_hours]),
						() => frm.call("graduate").then(() => frm.reload_doc())
					)
				).addClass("btn-primary");
			});
		}
	},
});