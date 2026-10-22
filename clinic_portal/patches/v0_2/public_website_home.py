import frappe


def execute():
	"""0.2: "/" is the public website, so patients no longer get a role home page."""
	if frappe.db.exists("Role", "Portal Patient"):
		frappe.db.set_value("Role", "Portal Patient", "home_page", None)
	frappe.cache().delete_key("home_page")
