import re

import frappe
from frappe import _
from frappe.model.document import Document


class ClinicPortalSettings(Document):
	def validate(self):
		for field in ("booking_window_days",):
			if self.get(field) is not None and self.get(field) <= 0:
				frappe.throw(_("{0} must be greater than zero").format(self.meta.get_label(field)))
		self.validate_analytics()

	def validate_analytics(self):
		for field, pattern, example in (
			("gtm_container_id", r"GTM-[A-Z0-9]{4,12}", "GTM-XXXXXXX"),
			("ga4_measurement_id", r"G-[A-Z0-9]{4,15}", "G-XXXXXXXXXX"),
		):
			value = (self.get(field) or "").strip().upper()
			self.set(field, value)
			if value and not re.fullmatch(pattern, value):
				frappe.throw(_("{0} must look like {1}").format(self.meta.get_label(field), example))
		url = (self.get("privacy_policy_url") or "").strip()
		self.privacy_policy_url = url
		if url and not (url.startswith("/") or url.startswith("https://")):
			frappe.throw(_("Privacy Policy URL must start with / or https://"))
		if self.enable_analytics and not (self.gtm_container_id or self.ga4_measurement_id):
			frappe.throw(_("Enter a GTM Container ID or a GA4 Measurement ID to enable analytics"))


def get_settings():
	"""Cached settings document (single)."""
	return frappe.get_cached_doc("Clinic Portal Settings")
