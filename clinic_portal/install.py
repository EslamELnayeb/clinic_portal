import frappe

PATIENT_ROLE = "Portal Patient"
CONTENT_ROLES = ("Clinic Content Manager", "Clinic Content Editor")


def after_install():
	if not frappe.db.exists("Role", PATIENT_ROLE):
		frappe.get_doc(
			{
				"doctype": "Role",
				"role_name": PATIENT_ROLE,
				"desk_access": 0,
			}
		).insert(ignore_permissions=True)

	settings = frappe.get_single("Clinic Portal Settings")
	for df in settings.meta.fields:
		if df.default is not None and settings.get(df.fieldname) in (None, ""):
			settings.set(df.fieldname, df.default)
	# Go-live is a conscious decision: booking starts closed until doctors are configured.
	settings.enable_booking = 0
	defaults = {
		"company": frappe.defaults.get_global_default("company"),
		"customer_group": frappe.db.get_single_value("Selling Settings", "customer_group"),
		"territory": frappe.db.get_single_value("Selling Settings", "territory"),
		"default_lead_source": "الموقع" if frappe.db.exists("Lead Source", "الموقع") else None,
	}
	for field, value in defaults.items():
		if value and not settings.get(field):
			settings.set(field, value)
	settings.flags.ignore_mandatory = True
	settings.save(ignore_permissions=True)

	# Website & Mobile CMS: roles + the initial content (same steps as the 0.4 patch; idempotent).
	from clinic_portal.patches.v0_4 import setup_cms

	setup_cms.setup_roles()
	setup_cms.seed_settings()
	setup_cms.seed_contact()
	setup_cms.seed_content()
	names = setup_cms.seed_services()
	setup_cms.seed_doctors(names)
	setup_cms.seed_before_after(names)

	# A fresh install marks every patch as done without running it: run the idempotent seed patches here.
	# 0.5 English CMS text, 0.6 Care Navigator (role, desk, appointment fields, reason tree, duplicates,
	# doctor profiles, backfills), 0.7 default booking service.
	from clinic_portal.patches.v0_5 import english_content
	from clinic_portal.patches.v0_6 import care_navigator_setup as nav
	from clinic_portal.patches.v0_7 import default_booking_service

	english_content.execute()
	nav.execute()
	default_booking_service.execute()


def before_uninstall():
	"""Disable the portal-only users and drop the role. Customers and appointments
	created through the portal are normal clinic records and are kept."""
	users = frappe.get_all("Has Role", filters={"role": PATIENT_ROLE, "parenttype": "User"}, pluck="parent")
	for user in set(users):
		if frappe.db.get_value("User", user, "user_type") == "Website User":
			frappe.db.set_value("User", user, "enabled", 0)
	frappe.db.delete("Has Role", {"role": PATIENT_ROLE})
	if frappe.db.exists("Role", PATIENT_ROLE):
		frappe.delete_doc("Role", PATIENT_ROLE, ignore_permissions=True, force=True)
	# Care Navigator: the appointment custom fields, workspace and report go with the module; the
	# permission rules added for them do not.
	from clinic_portal.patches.v0_6 import care_navigator_setup as nav

	frappe.db.delete("Custom DocPerm", {"role": nav.MANAGER})
	meta = frappe.get_meta(nav.APPOINTMENT)
	if not any(df.permlevel == 1 and df.fieldname != "booking_reason" for df in meta.fields):
		frappe.db.delete("Custom DocPerm", {"parent": nav.APPOINTMENT, "permlevel": 1, "role": ("in", nav.REASON_READERS)})
	# CMS roles: the CMS DocTypes and workspace are removed with the app's modules.
	for role in (*CONTENT_ROLES, nav.MANAGER):
		frappe.db.delete("Has Role", {"role": role})
		if frappe.db.exists("Role", role):
			frappe.delete_doc("Role", role, ignore_permissions=True, force=True)
