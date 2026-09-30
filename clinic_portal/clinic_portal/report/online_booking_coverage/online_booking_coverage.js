frappe.query_reports["Online Booking Coverage"] = {
	filters: [
		{ fieldname: "severity", label: __("Severity"), fieldtype: "Select", options: "\nProblem\nWarning\nInfo" },
		{ fieldname: "check", label: __("Check"), fieldtype: "Data" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "severity" && data) {
			const color = { Problem: "red", Warning: "orange", Info: "blue" }[data.severity];
			value = `<span class="indicator-pill ${color}">${value}</span>`;
		}
		return value;
	},
};
