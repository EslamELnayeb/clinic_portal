"""/contact — phone, WhatsApp, hours and location (served here via website_route_rules)."""

from clinic_portal import website

no_cache = 0  # same HTML for every visitor: served from the page cache (cleared by cms.clear_cache)
sitemap = 0


def get_context(context):
	return website.build_context(
		context, "contact", title="تواصل معنا", page="contact",
		description="تواصل مع مجمع توكير الطبي في شمال الرياض: الهاتف وواتساب وساعات العمل والموقع على الخرائط.",
		description_en="Contact 2Care Medical Complex in North Riyadh: phone, WhatsApp, working hours and our location on the map.",
	)
