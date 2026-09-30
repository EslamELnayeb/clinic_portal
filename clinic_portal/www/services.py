"""/services — dental services explorer, dermatology, and the before/after explainer."""

from clinic_portal import website

no_cache = 0  # same HTML for every visitor: served from the page cache (cleared by cms.clear_cache)
sitemap = 1


def get_context(context):
	return website.build_context(
		context, "services", title="خدماتنا", scripts=("services.js",), page="services",
		description="خدمات الأسنان في مجمع توكير الطبي: العام، الجراحة، الجذور، التقويم، الزراعة، التعويضات، التنظيف، "
		"الفينير وطب أسنان الأطفال، إضافة إلى الجلدية والتجميل والليزر.",
		description_en="Dental services at 2Care Medical Complex: general dentistry, surgery, root canal, orthodontics, implants, crowns & bridges, cleaning, veneers and children's dentistry, plus dermatology, cosmetics and laser.",
	)
