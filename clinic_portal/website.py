"""Page context for the public website (www/*.html extend templates/clinic/base.html).

All content comes from the Website & Mobile CMS (`clinic_portal.cms`), the same data the mobile app
reads through `clinic_portal.api.content`. Nothing clinic-specific is hard-coded here.
"""

from __future__ import annotations

import os

import frappe
from frappe.utils import cint
from markupsafe import Markup, escape

import clinic_portal
from clinic_portal import cms
from clinic_portal.analytics import analytics_config
from clinic_portal.website_i18n import alternate_path, localized_path, request_lang, translator

WEB_DIR = ("clinic_portal", "public", "website")

# Main navigation. `page` = CMS page switch that can hide the entry (None = always shown).
NAV = [
	{"key": "home", "route": "/", "label": "الرئيسية", "icon": "i-home", "page": None},
	{"key": "about", "route": "/about", "label": "من نحن", "icon": "i-info", "page": "about"},
	{"key": "services", "route": "/services", "label": "الخدمات", "icon": "s-tooth", "page": "services"},
	{"key": "doctors", "route": "/doctors", "label": "الأطباء", "icon": "i-award", "page": "doctors"},
	{"key": "book", "route": "/book", "label": "الحجز", "icon": "i-cal", "page": None},
	{"key": "contact", "route": "/contact", "label": "تواصل معنا", "icon": "i-phone", "page": "contact"},
]


def asset_version(*files: str) -> str:
	"""Content-based cache busting (Cloudflare caches /assets by URL)."""
	web = frappe.get_app_path(*WEB_DIR)
	stamps = [int(os.path.getmtime(os.path.join(web, f))) for f in files if os.path.exists(os.path.join(web, f))]
	return f"{clinic_portal.__version__}-{max(stamps) if stamps else 0}"


def _patient_count() -> int:
	patients = frappe.cache().get_value("clinic_portal:patient_count")
	if patients is None:
		patients = frappe.db.count("Customer", {"disabled": 0})
		frappe.cache().set_value("clinic_portal:patient_count", patients, expires_in_sec=24 * 3600)
	return cint(patients)


def _escaped(value):
	"""Frappe's website Jinja does not autoescape: CMS text is escaped once here, before any template sees it."""
	if isinstance(value, str):
		return escape(value)
	if isinstance(value, dict):
		return {k: _escaped(v) for k, v in value.items()}
	if isinstance(value, list):
		return [_escaped(v) for v in value]
	return value


def en_count(n: int, word: str) -> str:
	return f"{n} {word}{'' if n == 1 else 's'}"


def _services_count(n: int, lang: str) -> str:
	if lang != "ar":
		return en_count(n, "service")
	return "خدمة واحدة" if n == 1 else ar_count(n, "خدمة", "خدمتان", "خدمات", "خدمة")


def ar_count(n: int, one: str, two: str, few: str, many: str) -> str:
	"""Arabic number agreement: 1 طبيب واحد, 2 طبيبان, 3–10 أطباء, 11+ طبيباً."""
	if n == 1:
		return f"{one} واحد"
	if n == 2:
		return two
	return f"{n} {few if 3 <= n % 100 <= 10 else many}"


def build_context(context, active: str, *, title: str | None = None, description: str | None = None,
                  description_en: str | None = None, scripts: tuple[str, ...] = (), noindex: bool = False,
                  page: str | None = None, lang: str | None = None):
	"""`page`: the CMS page switch this route depends on (hidden page → 404).
	Language: Arabic at /…, English at /en/… (website_i18n); `t()` translates the templates' Arabic text.
	`lang` overrides the URL language (error pages follow the language Frappe used for the message)."""
	lang = lang or request_lang()
	frappe.local.lang = lang  # Frappe 13 has no before_request hook (see website_i18n.set_request_language)
	t = translator(lang)
	context.lang, context.dir, context.t = lang, ("ltr" if lang == "en" else "rtl"), t
	context.u = lambda path: localized_path(path, lang)
	# The portal picks its language from ?lang= (English pages open it in English).
	context.portal = lambda path="": f"/portal{path}" + ("?lang=en" if lang == "en" else "")
	context.lp = "/en" if lang == "en" else ""
	context.home_url = "/en" if lang == "en" else "/"
	raw = cms.get_content("web", lang)
	context.raw = raw  # unescaped, only for tojson (see book.py)
	data = _escaped(raw)
	site, contact, home = data["site"], data["contact"], data["homepage"]
	if page and not data["pages"].get(page):
		raise frappe.PageDoesNotExistError
	context.maintenance = not site["enabled"] and active != "staff"

	clinic_name = site["name"]
	# Absolute links (canonical, hreflang, og:image) use the public website address, not the ERP host_name.
	base_url = site.get("url") or ""
	context.abs_url = lambda path: path if not path or not path.startswith("/") else f"{base_url}{path}"
	context.active = active
	context.nav = [dict(n, label=t(n["label"]), route=localized_path(n["route"], lang))
	               for n in NAV if not n["page"] or data["pages"].get(n["page"])]
	context.noindex = noindex
	# /about and /contact are served from www/clinic_*.html via website_route_rules.
	route = next((n["route"] for n in NAV if n["key"] == active), f"/{active}")
	context.canonical = localized_path(route, lang)
	context.alt = alternate_path(route)  # {"ar": …, "en": …} for the language switch + hreflang
	title = t(title) if title else None
	context.page_title = title or clinic_name
	# Parts are already HTML-escaped (t() and CMS values), so the joined title is marked safe, not escaped twice.
	context.title = Markup(f"{title} — {clinic_name}" if title else f"{clinic_name} — {t('طب الأسنان والجلدية في شمال الرياض')}")
	about = home.get("about") or {}
	context.about_short = about.get("description") or ""
	context.description = escape((description_en if lang == "en" and description_en else description) or context.about_short)
	context.clinic_name = clinic_name
	context.title_en = site["name_en"]
	# Brand line under the name: the other language's name.
	context.brand_sub = site["name_ar"] if lang == "en" else site["name_en"]
	context.logo = site["logo"]
	context.favicon = site["favicon"]
	context.colors = site["colors"]

	context.contact = contact
	context.phone = contact["phone"] or ""
	context.phone_display = contact["phone_display"] or ""
	context.whatsapp = contact["whatsapp"] or ""
	context.address = contact["address"] or ""
	context.maps_url = contact["maps_url"] or ""
	context.hours = contact["working_hours"] or ""
	context.social = data["social"]
	context.booking_enabled = cint(frappe.get_cached_doc("Clinic Portal Settings").enable_booking)
	# Booking buttons: with online booking off they become WhatsApp / call buttons instead of a dead end.
	context.book_href, context.book_icon, contact_label, contact_short = localized_path("/book", lang), "i-cal", None, None
	if not context.booking_enabled:
		if context.whatsapp:
			context.book_href, context.book_icon = f"https://wa.me/{context.whatsapp}", "i-wa"
			contact_label, contact_short = t("تواصل عبر واتساب"), t("واتساب")
		elif context.phone:
			context.book_href, context.book_icon = f"tel:{context.phone}", "i-phone"
			contact_label, contact_short = t("اتصل بنا"), t("اتصل")
	context.book_external = context.book_href.startswith("https://")
	context.bl = lambda label: contact_label or t(label)
	context.book_short = contact_short or ("Book" if lang == "en" else "احجز")
	# GTM / GA4 + cookie banner (templates/clinic/analytics_head.html). Never on the employee portal.
	context.analytics = None if active == "staff" else analytics_config()

	context.pages = data["pages"]  # links to a hidden page are not rendered
	context.visible = data["visible"]
	context.home = home
	hero = home.get("hero") or {}
	context.hero_link = localized_path(hero.get("button_link") or "/book", lang)
	if contact_label:
		context.hero_link = context.book_href
		for s in data["services"]:
			s["booking_url"] = context.book_href
		for d in data["doctors"]:
			if not d.get("whatsapp_only"):
				d["booking_url"] = context.book_href
	context.services = data["services"] if data["visible"]["services"] else []
	# Service groups: groups and ungrouped services are listed; a group's services show inside it.
	context.top_services = [s for s in context.services if not s.get("group_ids")]
	context.services_by_slug = {s["slug"]: s for s in context.services}
	context.group_counts = {s["slug"]: _services_count(len(s["member_ids"]), lang) for s in context.services if s.get("is_group")}
	context.doctors = data["doctors"]
	context.before_after = data["before_after"]
	doctors_by_id = {d["slug"]: d for d in data["doctors"]}
	context.service_doctors = {s["slug"]: [doctors_by_id[i] for i in (s["group_doctor_ids"] if s.get("is_group") else s["doctor_ids"])
	                                       if i in doctors_by_id] for s in data["services"]}
	context.stats = {
		"services": len([s for s in context.services if s["category"] == "Dental"]),
		"doctors": len(context.doctors),
		"consultants": len([d for d in context.doctors if d["is_consultant"]]),
		"patients": _patient_count(),
	}
	context.labels = {
		"doctors": ar_count(context.stats["doctors"], "طبيب", "طبيبان", "أطباء", "طبيباً"),
		"consultants": ar_count(context.stats["consultants"], "استشاري", "استشاريان", "استشاريين", "استشارياً"),
	} if lang == "ar" else {
		"doctors": en_count(context.stats["doctors"], "doctor"),
		"consultants": en_count(context.stats["consultants"], "consultant"),
	}
	context.service_titles = {s["slug"]: s["title"] for s in context.services}

	context.css_version = asset_version("site.css", "theme.js")
	context.js_version = asset_version("core.js", "home.js", "services.js", "ba.js", "book.js", "staff.js")
	context.page_scripts = () if context.maintenance else scripts
	context.year = frappe.utils.nowdate()[:4]
	context.no_breadcrumbs = 1
	# Frappe 13 keys its page cache by route + browser language, not by URL language, so /about and
	# /en/about would serve each other's copy: never page-cache (the CMS data itself stays cached).
	context.no_cache = 1
	return context
