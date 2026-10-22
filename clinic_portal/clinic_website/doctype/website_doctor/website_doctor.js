frappe.ui.form.on("Website Doctor", {
	setup(frm) {
		// Clinic doctors are searched through a whitelisted method (content users have no access to Doctor records).
		frm.set_query("doctor", () => ({ query: "clinic_portal.cms.doctor_link_query" }));
	},
});
