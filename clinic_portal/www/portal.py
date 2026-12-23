import frappe

from clinic_portal.analytics import analytics_config
from clinic_portal.api.auth import session_info

no_cache = 1


def get_context(context):
	# Booking browse works for guests; login-only screens are guarded by the API + router.
	frappe.db.commit()
	context.no_cache = 1
	context.boot = frappe._dict(
		{
			"site_name": frappe.local.site,
			"socketio_port": frappe.conf.socketio_port,
			"csrf_token": frappe.sessions.get_csrf_token(),
			"lang": _portal_lang(),
			# No patient names in the HTML shell: it is the one thing a browser might keep.
			"session": {k: v for k, v in session_info().items() if k != "patients"},
			"clinic": _clinic_contact(),
			# GTM / GA4 IDs (frontend/src/analytics.js); None when analytics is off.
			"analytics": analytics_config(),
		}
	)
	return context


def _portal_lang():
	"""?lang=en|ar (links from the English / Arabic website), else the browser language. Frappe 13 reports
	the browser's tag as-is ("en-US", "ar-SA"), so only its first two letters count."""
	requested = (frappe.form_dict.get("lang") or "").lower()
	if requested in ("ar", "en"):
		return requested
	return "en" if (frappe.local.lang or "").lower().startswith("en") else "ar"


def _clinic_contact():
	# Contact details and the clinic name live in the Website & Mobile CMS (single source).
	s = frappe.get_cached_doc("Clinic Portal Settings")
	c = frappe.get_cached_doc("Contact Information")
	return {
		"name": frappe.get_cached_doc("Website and Mobile Settings").get("clinic_name_ar") or "مجمع توكير الطبي",
		"phone": c.get("phone"),
		"whatsapp": "".join(ch for ch in (c.get("whatsapp") or "") if ch.isdigit()),
		"hours": c.get("working_hours_ar"),
		"address": c.get("address_ar"),
		"maps_url": c.get("maps_url"),
		"booking_enabled": bool(s.get("enable_booking")),
		"registration_enabled": bool(s.get("enable_registration")),
	}
