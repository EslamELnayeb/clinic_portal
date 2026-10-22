"""Public, read-only content API for the website and the mobile app (Website & Mobile CMS).

GET /api/method/clinic_portal.api.content.<endpoint>?platform=web|mobile&lang=ar|en

Only published content for the requested platform is returned, image links are absolute, and the
shape is the same for every client. `get_site_content` returns everything in one call plus a
`version`; pass it back as `if_version` to get `{"not_modified": true}` when nothing changed.
"""

from __future__ import annotations

import frappe

from clinic_portal import cms


def _content(platform, lang):
	return cms.get_content(platform or "web", lang or "ar", absolute=True)


def _meta(data):
	return {"version": data["version"], "platform": data["platform"], "lang": data["lang"]}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_site_content(platform: str = "web", lang: str = "ar", if_version: str | None = None):
	data = _content(platform, lang)
	if if_version and if_version == data["version"]:
		return {**_meta(data), "not_modified": True}
	return data


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_settings(platform: str = "web", lang: str = "ar"):
	data = _content(platform, lang)
	return {**_meta(data), "site": data["site"], "sections": data["sections"], "pages": data.get("pages")}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_homepage(platform: str = "web", lang: str = "ar"):
	data = _content(platform, lang)
	return {**_meta(data), "sections": data["sections"], **data["homepage"]}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_contact(platform: str = "web", lang: str = "ar"):
	data = _content(platform, lang)
	return {**_meta(data), "contact": data["contact"], "social": data["social"]}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_services(platform: str = "web", lang: str = "ar", category: str | None = None):
	data = _content(platform, lang)
	items = [s for s in data["services"] if not category or s["category"] == category] if data["visible"]["services"] else []
	return {**_meta(data), "services": items}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_service(slug: str, platform: str = "web", lang: str = "ar"):
	return _one(_content(platform, lang), "services", slug, "services")


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_doctors(platform: str = "web", lang: str = "ar", service: str | None = None):
	data = _content(platform, lang)
	items = [d for d in data["doctors"] if not service or service in d["service_ids"]]
	return {**_meta(data), "doctors": items}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_doctor(slug: str, platform: str = "web", lang: str = "ar"):
	return _one(_content(platform, lang), "doctors", slug, "doctors")


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_before_after(platform: str = "web", lang: str = "ar"):
	data = _content(platform, lang)
	return {**_meta(data), "before_after": data["before_after"]}


def _one(data, key, slug, section):
	item = next((x for x in data[key] if x["slug"] == slug), None) if data["visible"][section] else None
	if not item:
		frappe.local.response["http_status_code"] = 404
		return {**_meta(data), "error": "not_found"}
	return {**_meta(data), key[:-1]: item}
