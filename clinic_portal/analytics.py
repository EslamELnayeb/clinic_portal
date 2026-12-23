"""Google Tag Manager / GA4 settings for the public website (base.html) and the patient portal (boot).

Values come from Clinic Portal Settings → Analytics. Tags are loaded with Google Consent Mode v2 defaulting
to "denied"; the visitor's choice is stored in localStorage `cp_consent` and shared by the site and portal.
Only generic event names are ever sent: no names, ID/Iqama, mobile numbers, services or doctors.
"""

from __future__ import annotations

import frappe
from frappe.utils import cint


def analytics_config() -> dict | None:
	"""{"gtm": "GTM-…", "ga4": "G-…", "privacy_url": "…"} or None when analytics is off."""
	try:
		s = frappe.get_cached_doc("Clinic Portal Settings")
	except Exception:
		return None
	if not cint(s.get("enable_analytics")):
		return None
	gtm = (s.get("gtm_container_id") or "").strip()
	ga4 = (s.get("ga4_measurement_id") or "").strip()
	if not (gtm or ga4):
		return None
	return {"gtm": gtm, "ga4": ga4, "privacy_url": (s.get("privacy_policy_url") or "").strip()}
