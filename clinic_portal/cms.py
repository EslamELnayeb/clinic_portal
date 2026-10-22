"""Website & Mobile CMS: the one place that turns the Clinic Website DocTypes into public content.

    Website and Mobile Settings   branding, section visibility, pages
    Website Content               hero, about, vision, mission, values, highlights, booking steps
    Contact Information           phone, WhatsApp, email, address, hours, social links
    Website Service / Doctor / Before After   published lists, ordered by display_order

`get_content(platform, lang)` is used both by the website pages (server-rendered, same process) and by
the public API (`clinic_portal.api.content`) for the mobile app. It returns an explicit allow-list of
public fields only; disabled / hidden content never leaves the server. Results are cached per
platform + language and dropped whenever any CMS document is saved (see `clear_cache`).
"""

from __future__ import annotations

import hashlib
import html
import io
import json
import re
from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.utils import cint, get_url

SETTINGS = "Website and Mobile Settings"
CONTENT = "Website Content"
CONTACT = "Contact Information"
SERVICE = "Website Service"
GROUP_ITEM = "Website Service Group Item"  # Website Service → Grouped Services
DOCTOR = "Website Doctor"
BEFORE_AFTER = "Website Before After"
CMS_DOCTYPES = (SETTINGS, CONTENT, CONTACT, SERVICE, DOCTOR, BEFORE_AFTER)
MANAGER, EDITOR = "Clinic Content Manager", "Clinic Content Editor"

PLATFORMS = ("web", "mobile")
LANGS = ("ar", "en")
CACHE_PREFIX = "clinic_portal:cms:v1"
INVISIBLE = re.compile("[​⁠﻿]")  # zero-width space, word joiner, BOM (not RLM/LRM marks)
CACHE_TTL = 10 * 60  # also bounds how stale "bookable doctor" links can get (booking catalog is hourly)

SECTIONS = ("hero", "about", "vision", "mission", "values", "highlights", "services", "doctors",
            "before_after", "booking_steps", "contact")
# A page is shown only when its page switch is on AND its main section is visible on the website.
PAGES = {"about": "about", "services": "services", "doctors": "doctors", "contact": "contact"}
PLATFORM_NAMES = {"X": "X", "WhatsApp": "واتساب", "Instagram": "إنستغرام", "TikTok": "تيك توك", "Snapchat": "سناب شات",
                  "Facebook": "فيسبوك", "LinkedIn": "لينكدإن", "YouTube": "يوتيوب"}
DERMA_GROUP = "خدمات الجلدية"
MAX_IMAGE_SIDE = 1600
MAX_IMAGE_BYTES = 350 * 1024


# ---------------------------------------------------------------------------------------------
# cache
# ---------------------------------------------------------------------------------------------
def clear_cache(*args, **kwargs):
	# Rendered website pages (Frappe page cache) and remembered 404s (a hidden page must come back as
	# soon as it is switched on). Also hooked to Clinic Portal Settings and the booking catalog refresh.
	frappe.cache().delete_value("website_page")
	frappe.cache().delete_value("website_404")
	for platform in PLATFORMS:
		for lang in LANGS:
			for absolute in (0, 1):
				frappe.cache().delete_value(f"{CACHE_PREFIX}:{platform}:{lang}:{absolute}")


def get_content(platform: str = "web", lang: str = "ar", absolute: bool = False) -> dict:
	platform = platform if platform in PLATFORMS else "web"
	lang = lang if lang in LANGS else "ar"
	key = f"{CACHE_PREFIX}:{platform}:{lang}:{int(bool(absolute))}"
	data = frappe.cache().get_value(key)
	if data is None:
		data = _build(platform, lang, absolute)
		frappe.cache().set_value(key, data, expires_in_sec=CACHE_TTL)
	return data


# ---------------------------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------------------------
def _build(platform: str, lang: str, absolute: bool) -> dict:
	settings = frappe.get_cached_doc(SETTINGS)
	content = frappe.get_cached_doc(CONTENT)
	contact = frappe.get_cached_doc(CONTACT)
	url = (lambda u: get_url(u) if u and u.startswith("/") else u) if absolute else (lambda u: u)
	tr = _translator(lang)

	site = {
		"enabled": bool(cint(settings.website_enabled if platform == "web" else settings.mobile_enabled)),
		"name": tr(settings, "clinic_name") or "مجمع توكير الطبي",
		"name_ar": settings.clinic_name_ar or "مجمع توكير الطبي",
		"name_en": settings.clinic_name_en or "2Care Medical Complex",
		"logo": url(settings.logo) or None,
		"favicon": url(settings.favicon) or None,
		"colors": {"primary": settings.primary_color or None, "secondary": settings.secondary_color or None},
		# Public address of the website (canonical / hreflang / sitemap); the ERP host_name is a fallback.
		"url": (settings.get("website_url") or get_url()).strip().rstrip("/"),
	}
	flag = "show_on_website" if platform == "web" else "show_on_mobile"
	visible = {s: False for s in SECTIONS}
	sections = []
	for row in settings.sections or []:
		if row.section in visible and cint(row.get(flag)) and not visible[row.section]:
			visible[row.section] = True
			sections.append({"key": row.section, "label": row.label or row.section})
	if not site["enabled"]:
		visible = {s: False for s in SECTIONS}
		sections = []

	data = {"platform": platform, "lang": lang, "site": site, "sections": sections, "visible": visible,
	        "contact": _contact(contact, tr, url, visible), "social": _social(contact, url, lang) if site["enabled"] else []}
	if platform == "web":
		data["pages"] = {p: bool(cint(settings.get(f"show_{p}_page"))) and visible[s] for p, s in PAGES.items()}

	data["homepage"] = _homepage(content, tr, url, visible)
	services, doctors = _services_and_doctors(tr, url, flag, visible)
	data["services"], data["doctors"] = services, doctors
	data["before_after"] = _before_after(tr, url, flag, services) if visible["before_after"] else []
	data["version"] = hashlib.md5(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()[:12]
	return data


def plain(value) -> str:
	"""Frappe stores text fields HTML-sanitized (`&` → `&amp;`). The API returns plain text; the website
	escapes it again when rendering (website.py). Invisible characters pasted with the text (word joiner,
	zero-width space, BOM) are dropped: they break search and matching."""
	return INVISIBLE.sub("", html.unescape(value or "")).strip()


def _translator(lang):
	def tr(doc, base):
		value = doc.get(f"{base}_en") if lang == "en" else None
		return plain(value or doc.get(f"{base}_ar"))
	return tr


def _items(rows, tr):
	return [{"title": tr(r, "title"), "text": tr(r, "text"), "icon": r.icon or None}
	        for r in rows or [] if cint(r.enabled) and tr(r, "title")]


def _homepage(c, tr, url, visible):
	block = lambda key, fields: ({k: v for k, v in fields.items()} if visible[key] else None)  # noqa: E731
	return {
		"hero": block("hero", {
			"tagline": tr(c, "hero_tagline"), "title": tr(c, "hero_title"), "subtitle": tr(c, "hero_subtitle"),
			"description": tr(c, "hero_description"), "button_text": tr(c, "hero_button_text"),
			"button_link": plain(c.hero_button_link) or "/book", "image": url(c.hero_image) or None,
			"points": _items(c.hero_points, tr),
		}),
		"about": block("about", {"title": tr(c, "about_title"), "description": tr(c, "about_description"), "image": url(c.about_image) or None}),
		"vision": block("vision", {"title": tr(c, "vision_title"), "text": tr(c, "vision_text"), "image": url(c.vision_image) or None}),
		"mission": block("mission", {"title": tr(c, "mission_title"), "text": tr(c, "mission_text"), "image": url(c.mission_image) or None}),
		"values": _items(c.get("values"), tr) if visible["values"] else [],
		"highlights": _items(c.highlights, tr) if visible["highlights"] else [],
		"booking_steps": _items(c.booking_steps, tr) if visible["booking_steps"] else [],
	}


def doctor_whatsapp(number=None) -> str:
	"""WhatsApp number (digits only) for a "booking via WhatsApp only" doctor: the doctor's own number,
	else the clinic's (Contact Information, then the legacy Clinic Portal Settings value)."""
	return (
		_digits(number)
		or _digits(frappe.db.get_single_value("Contact Information", "whatsapp"))
		or _digits(frappe.db.get_single_value("Clinic Portal Settings", "whatsapp_number"))
	)


def _digits(value):
	return "".join(ch for ch in (value or "") if ch.isdigit())


def pretty_phone(phone: str) -> str:
	digits = _digits(phone)
	return f"{digits[:3]} {digits[3:6]} {digits[6:]}" if len(digits) == 10 else (phone or "")


def _contact(c, tr, url, visible):
	wa = _digits(c.whatsapp)
	# Contact details are needed by the header/footer and booking even when the Contact block is hidden.
	return {
		"phone": plain(c.phone) or None, "phone_display": pretty_phone(plain(c.phone)) or None,
		"whatsapp": wa or None, "whatsapp_url": f"https://wa.me/{wa}" if wa else None,
		"email": plain(c.email) or None, "emergency_phone": plain(c.emergency_phone) or None,
		"address": tr(c, "address") or None, "maps_url": plain(c.maps_url) or None,
		"working_hours": tr(c, "working_hours") or None,
	}


def _social(c, url, lang="ar"):
	out = []
	for r in c.social_links or []:
		if cint(r.enabled) and r.url:
			default = PLATFORM_NAMES.get(r.platform, r.platform) if lang == "ar" else r.platform
			out.append({"platform": r.platform, "label": plain(r.label) or default,
			            "url": plain(r.url), "icon": url(r.icon) or None})
	return out


def _book_url(**params) -> str:
	params = {k: v for k, v in params.items() if v}
	return "/portal/book" + (f"?{urlencode(params)}" if params else "")


def _published(doctype, flag, fields):
	return frappe.get_all(doctype, filters={"enabled": 1, flag: 1}, fields=fields, order_by="display_order asc, creation asc")


def _services_and_doctors(tr, url, flag, visible):
	from clinic_portal import catalog

	want_services = visible["services"] or visible["before_after"]
	if not (want_services or visible["doctors"]):
		return [], []
	try:
		cat = catalog.get_catalog()
	except Exception:
		frappe.log_error(title="Clinic Website: booking catalog unavailable")
		cat = {"providers": {}, "services": {}}

	svc_rows = _published(SERVICE, flag, ["name", "slug", "title_ar", "title_en", "category", "icon", "image",
	                                      "short_description_ar", "short_description_en", "full_description_ar",
	                                      "full_description_en", "booking_group", "booking_search"])
	links = _children("Website Service Link", [r.name for r in svc_rows], "service")
	# Care Navigator: categories with bookable Booking Items link to their default item (item=…);
	# q/group stay in the link as the fallback for the patient portal.
	channel = "web" if flag == "show_on_website" else "mobile"
	try:
		from clinic_portal import navigator

		bookable = {c["name"]: c for c in navigator.categories(channel)}
		only_doctors = navigator.category_doctors()  # services limited to chosen doctors
	except Exception:
		frappe.log_error(title="Clinic Website: booking categories unavailable")
		bookable, only_doctors = {}, {}
	derma = sorted((s for s in cat["services"].values() if s.get("group") == DERMA_GROUP), key=lambda s: -s["visits"])
	services, by_name = [], {}
	for r in svc_rows:
		linked = [plain(cat["services"].get(s, {}).get("label") or s) for s in links.get(r.name, [])]
		examples, count = linked, len(linked)
		if not linked and r.booking_group == "derma":
			examples, count = [plain(s["label"]) for s in derma[:8]], len(derma)
		cat_items = bookable.get(r.name, {}).get("items", [])
		default = next((i for i in cat_items if i["is_default"]), cat_items[0] if cat_items else None)
		item = {
			"id": r.slug, "slug": r.slug, "title": tr(r, "title"), "category": r.category, "icon": r.icon or "tooth",
			"image": url(r.image) or None, "short_description": tr(r, "short_description"),
			"full_description": tr(r, "full_description"),
			"booking_url": url(_book_url(item=default and default["id"], ch="web" if default and channel == "web" else None,
			                             q=plain(r.booking_search), group=r.booking_group)),
			"examples": examples, "examples_count": count, "doctor_ids": [],
			"booking_items": [{"id": i["id"], "label": tr(i, "label"), "is_default": bool(i["id"] == default["id"]),
			                   "providers": i["providers"], "doctor_ids": []} for i in cat_items],
		}
		services.append(item)
		by_name[r.name] = item
	_link_groups(by_name)

	doctors = []
	if visible["doctors"] or visible["services"]:
		doc_rows = _published(DOCTOR, flag, ["name", "slug", "full_name_ar", "full_name_en", "title_ar", "title_en",
		                                     "specialty_ar", "specialty_en", "is_consultant", "photo", "doctor",
		                                     "whatsapp_only", "whatsapp_number",
		                                     "short_description_ar", "short_description_en",
		                                     "full_description_ar", "full_description_en"])
		doc_services = _children("Website Doctor Service", [r.name for r in doc_rows], "website_service")
		slug_of_doctor = {r.doctor: r.slug for r in doc_rows if r.doctor and r.doctor in cat["providers"]}
		for s in services:
			for i in s["booking_items"]:  # website doctors who can be booked for this item
				i["doctor_ids"] = [slug_of_doctor[d] for d in i.pop("providers") if d in slug_of_doctor]
		for r in doc_rows:
			name = tr(r, "full_name")
			# "Booking via WhatsApp only": no online booking link anywhere, a WhatsApp link instead
			wa = doctor_whatsapp(r.whatsapp_number) if r.whatsapp_only else None
			wa_url = f"https://wa.me/{wa}" if wa else None
			bookable = bool(r.doctor and r.doctor in cat["providers"]) and not r.whatsapp_only
			# a service limited to chosen doctors (Website Service → Doctors) lists only them
			mine = [s for s in doc_services.get(r.name, [])
			        if s in by_name and (not only_doctors.get(s) or r.doctor in only_doctors[s])]
			item = {
				"id": r.slug, "slug": r.slug, "name": name, "title": tr(r, "title"), "specialty": tr(r, "specialty"),
				"is_consultant": bool(r.is_consultant), "photo": url(r.photo) or None,
				"initial": re.sub(r"^(د\.|dr\.?)\s*", "", name, flags=re.I)[:1],
				"short_description": tr(r, "short_description"), "full_description": tr(r, "full_description"),
				"bookable": bookable, "booking_url": wa_url or url(_book_url(doctor=r.doctor if bookable else None)),
				"whatsapp_only": bool(r.whatsapp_only), "whatsapp_number": wa, "whatsapp_url": wa_url,
				"service_ids": [by_name[s]["slug"] for s in mine],
			}
			doctors.append(item)
			for s in mine:
				by_name[s]["doctor_ids"].append(r.slug)
	for s in services:
		for i in s["booking_items"]:
			i.pop("providers", None)  # internal Doctor IDs; website doctors are in doctor_ids
	if not visible["doctors"]:
		doctors = []  # only used to fill the services' doctor lists
		for s in services:
			s["doctor_ids"] = []
	if not visible["services"]:
		services = [dict(s, doctor_ids=[]) for s in services] if visible["before_after"] else []
	by_slug = {s["slug"]: s for s in services}
	for s in services:  # a group's doctors: its own and its services', each doctor once
		ids = s["doctor_ids"] + [i for m in s["member_ids"] if m in by_slug for i in by_slug[m]["doctor_ids"]]
		s["group_doctor_ids"] = list(dict.fromkeys(ids)) if s["is_group"] else []
	return services, doctors


def _link_groups(by_name):
	"""Service groups (Website Service → Grouped Services), published services only.

	A group keeps every field of a normal service and adds `member_ids`; its services stay ordinary
	services (doctor cards, booking) and carry `group_ids`. The website lists groups and ungrouped
	services, and shows a group's services inside it. One level: a member that is a group is ignored."""
	members: dict[str, list] = {}
	if by_name and frappe.db.table_exists(GROUP_ITEM):
		for parent, child in frappe.get_all(GROUP_ITEM, filters={"parenttype": SERVICE, "parent": ("in", list(by_name))},
		                                    fields=["parent", "website_service"], order_by="idx asc", as_list=True):
			if child in by_name and child != parent and child not in members.setdefault(parent, []):
				members[parent].append(child)
	members = {g: [m for m in ms if not members.get(m)] for g, ms in members.items()}
	for name, item in by_name.items():
		item["member_ids"] = [by_name[m]["slug"] for m in members.get(name, [])]
		item["is_group"] = bool(item["member_ids"])
		item["group_ids"] = [by_name[g]["slug"] for g in by_name if name in members.get(g, [])]


def _children(doctype, parents, field):
	out = {}
	if not parents:
		return out
	for row in frappe.get_all(doctype, filters={"parent": ["in", parents]}, fields=["parent", field], order_by="idx asc"):
		out.setdefault(row.parent, []).append(row[field])
	return out


def _before_after(tr, url, flag, services):
	slugs = frappe._dict((s["slug"], s) for s in services)
	rows = _published(BEFORE_AFTER, flag, ["name", "title_ar", "title_en", "service", "media_type", "illustration",
	                                       "before_image", "after_image", "description_ar", "description_en", "patient_consent"])
	svc_slug = dict(frappe.get_all(SERVICE, filters={"name": ["in", [r.service for r in rows if r.service]]}, fields=["name", "slug"], as_list=True)) if rows else {}
	out = []
	for r in rows:
		if r.media_type == "Photo" and not (r.patient_consent and r.before_image and r.after_image):
			continue  # never publish patient photos without consent
		if r.media_type == "Illustration" and not r.illustration:
			continue
		slug = svc_slug.get(r.service)
		out.append({
			"id": r.name, "title": tr(r, "title"), "description": tr(r, "description"), "type": r.media_type.lower(),
			"illustration": r.illustration if r.media_type == "Illustration" else None,
			"before_image": url(r.before_image) if r.media_type == "Photo" else None,
			"after_image": url(r.after_image) if r.media_type == "Photo" else None,
			"service": slug if slug in slugs else None,
		})
	return out


# ---------------------------------------------------------------------------------------------
# shared by the DocType controllers
# ---------------------------------------------------------------------------------------------
def make_slug(doc, source_fields, prefix):
	if doc.slug:
		doc.slug = _slugify(doc.slug)
	else:
		base = next((_slugify(doc.get(f)) for f in source_fields if _slugify(doc.get(f))), "") or f"{prefix}-{frappe.generate_hash(length=6)}"
		slug, n = base, 2
		while frappe.db.exists(doc.doctype, {"slug": slug, "name": ["!=", doc.name]}):
			slug, n = f"{base}-{n}", n + 1
		doc.slug = slug
	if not doc.slug:
		frappe.throw(_("URL Key can only contain English letters, numbers and dashes."))


def _slugify(text):
	return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:60]


def validate_link(value, label):
	if value and not (value.startswith("/") or value.startswith("https://") or value.startswith("http://")):
		frappe.throw(_("{0} must be a site path (e.g. /book) or a full https:// link.").format(label))


def prepare_images(doc, fields):
	"""Images are shown on a public site: they must be public files, and big uploads are resized once."""
	for field in fields:
		file_url = doc.get(field)
		if not file_url:
			continue
		label = doc.meta.get_label(field)
		if file_url.startswith("/private/"):
			frappe.throw(_("{0} is a private file, so visitors could not see it. Upload it again as a public file.").format(label))
		if not file_url.startswith("/files/"):
			continue
		new_url = _shrink(doc, file_url)
		if new_url:
			doc.set(field, new_url)


def _shrink(doc, file_url):
	name = frappe.db.get_value("File", {"file_url": file_url, "is_private": 0}, "name")
	if not name:
		return None
	f = frappe.get_doc("File", name)
	if (f.file_size or 0) <= MAX_IMAGE_BYTES:
		return None
	try:
		from PIL import Image

		content = f.get_content()
		image = Image.open(io.BytesIO(content))
		fmt = (image.format or "").upper()
		if fmt not in ("JPEG", "PNG", "WEBP"):
			return None
		# Pillow < 9.1 (Frappe 13) has no Image.Resampling
		lanczos = getattr(Image, "Resampling", Image).LANCZOS
		image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE), lanczos)
		if fmt == "JPEG" and image.mode in ("RGBA", "P"):
			image = image.convert("RGB")
		out = io.BytesIO()
		image.save(out, format=fmt, optimize=True, quality=85)
		data = out.getvalue()
		if len(data) >= len(content):
			return None
		values = {"doctype": "File", "file_name": f.file_name, "is_private": 0, "content": data}
		if not doc.is_new() and not doc.get("parentfield"):
			values.update(attached_to_doctype=doc.doctype, attached_to_name=doc.name)
		new = frappe.get_doc(values).insert(ignore_permissions=True)
		return new.file_url
	except Exception:
		frappe.log_error(title="Clinic Website: image resize failed")
		return None


def is_content_user(user=None):
	roles = set(frappe.get_roles(user))
	return bool(roles & {MANAGER, EDITOR, "System Manager"})


@frappe.whitelist()
def doctor_options(txt: str | None = None, **kwargs):
	"""Search for Website Doctor → Clinic Doctor and Website Service → Doctors. Content users pick a
	clinic Doctor without read access to Doctor records (and without changing Doctor's permissions):
	only id + name are returned."""
	return [{"value": r.name, "label": f"{doctor_label(r)} · {r.name}"} for r in _search_doctors(txt)]


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def doctor_link_query(doctype, txt, searchfield, start, page_len, filters, **kwargs):
	"""The same search for a Link / Table MultiSelect field (Website Service → Doctors): link searches
	pass (doctype, txt, searchfield, start, page_len, filters) and expect (value, description) rows."""
	return [(r.name, doctor_label(r)) for r in _search_doctors(txt, start=start, limit=page_len)]


def _search_doctors(txt=None, start=0, limit=20):
	if not (is_content_user() or frappe.has_permission("Doctor", "read")):
		raise frappe.PermissionError
	like = f"%{(txt or '').strip()}%"
	return frappe.get_all(
		"Doctor", filters={"disabled": 0},
		or_filters={"name": ("like", like), "first_name": ("like", like), "last_name": ("like", like)},
		fields=["name", "first_name", "last_name"], order_by="first_name asc",
		limit_start=frappe.utils.cint(start), limit=frappe.utils.cint(limit) or 20,
	)


def doctor_label(row) -> str:
	return " ".join(filter(None, [(row.first_name or "").strip(), (row.last_name or "").strip()])) or row.name
