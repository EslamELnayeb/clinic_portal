// Doctor form (clinic app): shortcut to this doctor's online-booking coverage, kept in clinic_portal's
// Portal Doctor Profile so the clinic app's Doctor DocType is not changed.
frappe.ui.form.on("Doctor", {
	refresh(frm) {
		if (frm.is_new() || !frappe.model.can_read("Portal Doctor Profile")) return;
		frm.add_custom_button(__("Online Booking Coverage"), () => {
			frappe.db.exists("Portal Doctor Profile", frm.doc.name).then((exists) => {
				if (exists) return frappe.set_route("Form", "Portal Doctor Profile", frm.doc.name);
				frappe.new_doc("Portal Doctor Profile", { doctor: frm.doc.name, is_bookable: 1 });
			});
		});
	},
});
