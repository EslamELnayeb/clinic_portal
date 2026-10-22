import frappe
from frappe import _
from frappe.model.document import Document

from clinic_portal import cms


class WebsiteService(Document):
	def validate(self):
		cms.make_slug(self, ("title_en", "booking_search"), "service")
		cms.prepare_images(self, ("image",))
		self.validate_group()

	def validate_group(self):
		"""Grouped Services: one level only (a group's services are ordinary services, never groups)."""
		members = [r.website_service for r in self.get("grouped_services") or []]
		if not members:
			return
		title = lambda name: frappe.db.get_value("Website Service", name, "title_ar") or name
		if self.name in members:
			frappe.throw(_("A service cannot be grouped under itself."))
		dupes = {m for m in members if members.count(m) > 1}
		if dupes:
			frappe.throw(_("{0} is listed twice in Grouped Services.").format(title(dupes.pop())))
		nested = frappe.get_all(cms.GROUP_ITEM, filters={"parenttype": "Website Service", "parent": ("in", members)}, pluck="parent")
		if nested:
			frappe.throw(_("{0} is itself a group, so it cannot be grouped under another service.").format(title(nested[0])))
		parents = frappe.get_all(cms.GROUP_ITEM, filters={"parenttype": "Website Service", "website_service": self.name,
		                                                  "parent": ("!=", self.name)}, pluck="parent")
		if parents:
			frappe.throw(_("This service is grouped under {0}, so it cannot be a group itself.").format(title(parents[0])))

	def on_update(self):
		cms.clear_cache()

	def on_trash(self):
		cms.clear_cache()
