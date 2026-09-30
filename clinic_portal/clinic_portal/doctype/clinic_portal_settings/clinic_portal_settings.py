import frappe
from frappe import _
from frappe.model.document import Document


class ClinicPortalSettings(Document):
	def validate(self):
		for field in ("booking_window_days",):
			if self.get(field) is not None and self.get(field) <= 0:
				frappe.throw(_("{0} must be greater than zero").format(self.meta.get_label(field)))


def get_settings():
	"""Cached settings document (single)."""
	return frappe.get_cached_doc("Clinic Portal Settings")
