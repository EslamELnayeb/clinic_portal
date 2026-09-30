import frappe
from frappe import _
from frappe.model.document import Document

from clinic_portal import cms


class WebsiteDoctor(Document):
	def validate(self):
		cms.make_slug(self, ("full_name_en",), "doctor")
		cms.prepare_images(self, ("photo",))
		seen = set()
		for row in self.services:
			if row.website_service in seen:
				frappe.throw(_("{0} is listed twice in Services.").format(row.website_service))
			seen.add(row.website_service)
		self.doctor_name = None
		if self.doctor:
			row = frappe.db.get_value("Doctor", self.doctor, ["name", "first_name", "last_name", "disabled"], as_dict=True)
			if not row:
				frappe.throw(_("Clinic Doctor {0} does not exist.").format(self.doctor))
			self.doctor_name = cms.doctor_label(row)
			if row.disabled:
				frappe.msgprint(_("Clinic Doctor {0} is disabled, so “Book with this doctor” opens the general booking page.").format(self.doctor), indicator="orange", alert=True)

	def on_update(self):
		cms.clear_cache()
		# The booking wizard falls back to this photo; refresh its catalog when that could change.
		if any(self.has_value_changed(f) for f in ("photo", "doctor", "enabled")):
			from clinic_portal import catalog

			catalog.clear_cache()

	def on_trash(self):
		cms.clear_cache()
