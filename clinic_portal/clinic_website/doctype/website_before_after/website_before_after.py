import frappe
from frappe import _
from frappe.model.document import Document

from clinic_portal import cms


class WebsiteBeforeAfter(Document):
	def validate(self):
		if self.media_type == "Photo":
			self.illustration = None
			if not (self.before_image and self.after_image):
				frappe.throw(_("Upload both the before and the after photo."))
			if self.enabled and not self.patient_consent:
				frappe.throw(_("Patient photos can only be published after confirming the patient's consent."), title=_("Consent required"))
			cms.prepare_images(self, ("before_image", "after_image"))
		else:
			self.before_image = self.after_image = None
			self.patient_consent = 0
			if not self.illustration:
				frappe.throw(_("Choose an illustration."))

	def on_update(self):
		cms.clear_cache()

	def on_trash(self):
		cms.clear_cache()
