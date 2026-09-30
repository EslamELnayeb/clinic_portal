frappe.ui.form.on("Booking Reason", {
	refresh(frm) {
		frm.add_custom_button(__("Tree View"), () => frappe.set_route("Tree", "Booking Reason"));
		if (frm.doc.review_status !== "Approved") {
			frm.dashboard.set_headline_alert(__("Draft: awaiting clinical sign-off. It cannot be enabled until approved."), "orange");
		}
	},
});

// A Booking Item is a row ID of the chosen category's items (stable across edits): reject IDs from another category.
frappe.ui.form.on("Booking Reason Target", {
	booking_item(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.booking_item || !row.website_service) return;
		frappe.db.get_doc("Website Service", row.website_service).then((svc) => {
			if (!(svc.booking_items || []).some((i) => i.name === row.booking_item)) {
				frappe.msgprint(__("Row {0}: that Booking Item is not in {1}", [row.idx, svc.title_ar]));
				frappe.model.set_value(cdt, cdn, "booking_item", "");
			}
		});
	},
});
