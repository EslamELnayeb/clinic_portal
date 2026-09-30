import frappe
from frappe import _
from frappe.model.document import Document

from clinic_portal import cms


class WebsiteandMobileSettings(Document):
	def validate(self):
		seen = set()
		for row in self.sections:
			if row.section in seen:
				frappe.throw(_("Section {0} is listed twice.").format(row.section))
			seen.add(row.section)
		# Every section keeps a row, so hiding one never loses its place.
		for key in cms.SECTIONS:
			if key not in seen:
				self.append("sections", {"section": key, "label": key.replace("_", " ").title(), "show_on_website": 0, "show_on_mobile": 0})
		cms.prepare_images(self, ("logo", "favicon"))

	def on_update(self):
		cms.clear_cache()
