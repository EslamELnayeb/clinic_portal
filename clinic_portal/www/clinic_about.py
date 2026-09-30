"""/about — who the clinic is (served here via website_route_rules; frappe has its own www/about)."""

from clinic_portal import website

no_cache = 0  # same HTML for every visitor: served from the page cache (cleared by cms.clear_cache)
sitemap = 0  # listed as /about, not /clinic_about


def get_context(context):
	return website.build_context(
		context, "about", title="من نحن", page="about",
		description="تعرّف على مجمع توكير الطبي: رؤيتنا ورسالتنا وقيمنا وأطباؤنا المعتمدون في طب وتجميل الأسنان والجلدية.",
		description_en="About 2Care Medical Complex: our vision, mission and values, and our certified doctors in dentistry, cosmetic dentistry and dermatology.",
	)
