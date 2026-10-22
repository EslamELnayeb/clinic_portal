"""Branded 404 / 403 / 500 and message pages (www/404, www/message, www/error) instead of Frappe's.

Frappe 13 looks web pages up app by app with frappe last, so these replace Frappe's own pages for the
whole site, desk-side messages included (frappe.respond_as_web_page, /app as a guest → 403).

Pages get the full website header and footer (website.build_context). If that fails — a 500 may be the
database or the cache itself — they fall back to a bare page that needs neither (templates/clinic/bare.html).
"""

import frappe

from clinic_portal import website
from clinic_portal.website_i18n import alternate_path, request_lang, translator

FALLBACK_NAME = {"ar": "مجمع توكير الطبي", "en": "2Care Medical Complex"}


def page_lang(follow_frappe: bool = False) -> str:
	"""/en/… is English. Elsewhere a page that shows a Frappe message follows frappe.local.lang (the language
	Frappe translated the message into: browser for guests, user language when signed in)."""
	if request_lang() == "en":
		return "en"
	if follow_frappe and (frappe.local.lang or "").lower().startswith("en"):
		return "en"
	return "ar"


def build(context, *, code, icon, heading, lead=None, lang="ar", full=True):
	"""`heading` / `lead` are the Arabic source strings (translated with website_i18n like every page)."""
	t = translator(lang)
	context.minimal = True
	if full:
		try:
			website.build_context(context, "error", title=heading, noindex=True, lang=lang)
			context.minimal = False
			context.maintenance = False  # an error page is shown even while the website is "being updated"
			# The language switch keeps the visitor on the same address.
			context.alt = alternate_path(_request_path())
		except Exception:
			frappe.log_error(title="Clinic Website: error page fell back to the bare layout")
	if context.minimal:
		_bare(context, lang, t(heading))
	context.error_code = code
	context.error_icon = icon
	context.heading = t(heading)
	context.lead = t(lead) if lead else None
	context.no_cache = 1
	return context


def _bare(context, lang, title):
	t = translator(lang)
	name = FALLBACK_NAME[lang]
	try:
		name = frappe.db.get_single_value("Website and Mobile Settings", f"clinic_name_{lang}") or name
	except Exception:
		pass
	context.update({  # frappe._dict.update takes a dict only
		"lang": lang, "dir": "ltr" if lang == "en" else "rtl", "t": t, "lp": "/en" if lang == "en" else "",
		"home_url": "/en" if lang == "en" else "/", "clinic_name": name, "title": f"{title} — {name}",
		"css_version": website.asset_version("site.css", "theme.js"), "phone": "", "phone_display": "",
		"whatsapp": "", "alt": alternate_path(_request_path()),
	})


def _request_path() -> str:
	request = getattr(frappe.local, "request", None)
	return (request.path if request else "/") or "/"
