"""/sitemap.xml — the public clinic website: every visible page in Arabic and English, with hreflang
alternates, on the public website address (Website & Mobile Settings → Website URL).

Replaces Frappe's sitemap, which listed the template names (/clinic_home), Frappe's own /about and
/contact, ERPNext shop pages and the demo blog post on the ERP host instead of the clinic pages.
"""

from frappe.utils import nowdate

from clinic_portal import cms, website
from clinic_portal.website_i18n import alternate_path

no_cache = 1
sitemap = 0


def get_context(context):
	data = cms.get_content("web", "ar")
	site = data["site"]
	links = []
	if site["enabled"]:
		base, today = site["url"], nowdate()
		for n in website.NAV:
			if n["page"] and not data["pages"].get(n["page"]):
				continue
			alt = {lang: base + path for lang, path in alternate_path(n["route"]).items()}
			for lang in ("ar", "en"):
				links.append({"loc": alt[lang], "lastmod": today, "alternates": alt})
	return {"links": links}
