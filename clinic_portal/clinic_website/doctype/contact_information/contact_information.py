import frappe
from frappe import _
from frappe.model.document import Document

from clinic_portal import cms


class ContactInformation(Document):
	def validate(self):
		cms.validate_link(self.maps_url, self.meta.get_label("maps_url"))
		if self.whatsapp and len("".join(ch for ch in self.whatsapp if ch.isdigit())) < 9:
			frappe.throw(_("WhatsApp Number must be a full number in international format, e.g. 9665XXXXXXXX."))
		for row in self.social_links:
			if not row.url.startswith("https://"):
				frappe.throw(_("Social Media row {0}: the link must start with https://").format(row.idx))
			if row.platform == "Other" and not row.label:
				frappe.throw(_("Social Media row {0}: enter a label for “Other”.").format(row.idx))
			cms.prepare_images(row, ("icon",))

	def on_update(self):
		cms.clear_cache()
