frappe.treeview_settings["Booking Reason"] = {
	breadcrumb: "Online Booking",
	title: __("Booking Reasons"),
	fields: [
		{ fieldtype: "Data", fieldname: "label_ar", label: __("Label (Arabic)"), reqd: true },
		{ fieldtype: "Data", fieldname: "label_en", label: __("Label (English)") },
		{ fieldtype: "Check", fieldname: "is_group", label: __("Has Sub-options (question node)") },
	],
	ignore_fields: ["parent_booking_reason"],
	onload(treeview) {
		treeview.page.set_secondary_action(__("Coverage Report"), () =>
			frappe.set_route("query-report", "Online Booking Coverage")
		);
	},
};
