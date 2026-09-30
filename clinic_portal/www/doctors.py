"""/doctors — the dental team, each with a direct "book with this doctor" link."""

from clinic_portal import website

no_cache = 0  # same HTML for every visitor: served from the page cache (cleared by cms.clear_cache)
sitemap = 1


def get_context(context):
	return website.build_context(
		context, "doctors", title="أطباؤنا", page="doctors",
		description="أطباء الأسنان في مجمع توكير الطبي: استشاريون وأخصائيون بشهادات البورد السعودي والزمالة البريطانية. احجز مع طبيبك مباشرة.",
		description_en="The dentists at 2Care Medical Complex: consultants and specialists with Saudi Board and British Fellowship certificates. Book with your doctor directly.",
	)
