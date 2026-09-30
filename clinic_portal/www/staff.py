"""/staff — employee portal: the clinic website's entry point to the ERPNext Desk.

Rendering only. Sign-in goes through clinic_portal.api.staff.login (Frappe's LoginManager).
"""

import frappe

from clinic_portal import website

no_cache = 1
sitemap = 0


def get_context(context):
	user = frappe.session.user
	info = None
	if user != "Guest":
		info = frappe.db.get_value("User", user, ["full_name", "user_type", "enabled"], as_dict=True)
	context.staff_signed_in = bool(info and info.user_type == "System User" and info.enabled)
	context.staff_name = (info.full_name or user) if context.staff_signed_in else ""
	# A patient session on this browser is replaced (never reused) when an employee signs in.
	context.other_session = bool(info) and not context.staff_signed_in
	context.csrf_token = frappe.sessions.get_csrf_token() if user != "Guest" else ""
	context.expired = frappe.form_dict.get("expired") == "1"

	return website.build_context(
		context, "staff", title="بوابة الموظفين", scripts=("staff.js",), noindex=True,
		description="دخول موظفي مجمع توكير الطبي إلى نظام العمل.",
		description_en="Staff sign-in to the 2Care Medical Complex system.",
	)
