import frappe
from frappe import _
from frappe.model.document import Document

from clinic_portal import catalog


class PortalDoctorProfile(Document):
	def validate(self):
		seen = set()
		for row in self.services:
			if row.service in seen:
				frappe.throw(_("Row {0}: service {1} is listed twice").format(row.idx, row.service_name or row.service))
			seen.add(row.service)
		categories = [row.website_service for row in self.website_services]
		if len(categories) != len(set(categories)):
			frappe.throw(_("A service category is listed twice"))

		if self.is_bookable:
			doctor = frappe.db.get_value(
				"Doctor", self.doctor, ["disabled", "physician_schedule", "time_per_appointment"], as_dict=True
			)
			if doctor.disabled:
				frappe.throw(_("Doctor {0} is disabled and cannot be bookable").format(self.doctor))
			if not doctor.physician_schedule:
				frappe.throw(_("Doctor {0} has no Physician Schedule").format(self.doctor))
			if not (self.slot_minutes or frappe.utils.cint(doctor.time_per_appointment)):
				frappe.throw(_("Set Slot Length here or Time Per Appointment on the Doctor"))

	def on_update(self):
		catalog.clear_cache()

	def on_trash(self):
		catalog.clear_cache()
