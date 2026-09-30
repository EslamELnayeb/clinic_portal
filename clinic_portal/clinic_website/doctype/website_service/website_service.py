import frappe
from frappe.model.document import Document

from clinic_portal import cms


class WebsiteService(Document):
	def validate(self):
		cms.make_slug(self, ("title_en", "booking_search"), "service")
		cms.prepare_images(self, ("image",))

	def on_update(self):
		cms.clear_cache()

	def on_trash(self):
		cms.clear_cache()
