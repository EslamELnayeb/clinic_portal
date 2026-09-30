from frappe.model.document import Document

from clinic_portal import cms


class WebsiteContent(Document):
	def validate(self):
		cms.validate_link(self.hero_button_link, self.meta.get_label("hero_button_link"))
		cms.prepare_images(self, ("hero_image", "about_image", "vision_image", "mission_image"))

	def on_update(self):
		cms.clear_cache()
