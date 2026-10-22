frappe.ui.form.on("Website Service", {
	setup(frm) {
		// enabled doctors only, by name (content users have no read access to Doctor records)
		frm.set_query("doctors", () => ({ query: "clinic_portal.cms.doctor_link_query" }));
		// Grouped Services: any other service (a group cannot contain itself; nesting is refused on save)
		frm.set_query("grouped_services", () => ({ filters: { name: ["!=", frm.doc.name || ""] } }));
	},
	refresh(frm) {
		if (frm.is_new() || !frm.perm[0].write) return;
		// Booking Items: suggestions from the services booked today whose names match the search words.
		frm.add_custom_button(__("Suggest Booking Items"), () => suggest(frm), __("Online Booking"));
		frm.add_custom_button(__("Coverage Report"), () => frappe.set_route("query-report", "Online Booking Coverage"), __("Online Booking"));
	},
});

function suggest(frm) {
	frappe.call("clinic_portal.navigator.suggest_booking_items", { website_service: frm.doc.name }).then(({ message: rows }) => {
		const have = new Set((frm.doc.booking_items || []).map((r) => r.service));
		rows = (rows || []).filter((r) => !have.has(r.service));
		if (!rows.length) {
			frappe.msgprint(__("No matching services found. Check Booking Search Text / Search Synonyms, or add items by hand."));
			return;
		}
		const d = new frappe.ui.Dialog({
			title: __("Suggested Booking Items"),
			fields: [
				{ fieldtype: "HTML", options: `<p class="text-muted small">${__("Clinic services booked in the last year whose names match this category. Tick the ones patients should be able to book here; they are added to the table unsaved, for you to review.")}</p>` },
				...rows.map((r, i) => ({
					fieldtype: "Check", fieldname: `s${i}`, default: i === 0 ? 1 : 0,
					label: `${frappe.utils.escape_html(r.label)} · ${__("{0} visits, {1} doctors", [r.visits, r.doctors])}`,
				})),
			],
			primary_action_label: __("Add"),
			primary_action(values) {
				const noDefault = !(frm.doc.booking_items || []).some((r) => r.is_default && r.enabled);
				rows.forEach((r, i) => {
					if (!values[`s${i}`]) return;
					const row = frm.add_child("booking_items", { service: r.service, service_name: r.label, enabled: 1 });
					if (noDefault && i === rows.findIndex((x, j) => values[`s${j}`])) row.is_default = 1;
				});
				frm.refresh_field("booking_items");
				frm.scroll_to_field("booking_items");
				d.hide();
			},
		});
		d.show();
	});
}
