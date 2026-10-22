"""404 — branded "page not found" in the website's language (replaces Frappe's www/404)."""

from clinic_portal import error_pages

no_cache = 1
sitemap = 0


def get_context(context):
	return error_pages.build(
		context, code=404, icon="i-info", lang=error_pages.page_lang(),
		heading="الصفحة غير موجودة",
		lead="لم نجد الصفحة التي تبحث عنها. ربما نُقلت أو أن الرابط غير صحيح.",
	)
