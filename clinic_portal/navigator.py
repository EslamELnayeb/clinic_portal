"""Care Navigator: shared rules for guided booking (which doctors cover a category / clinic service,
duplicate clinic services). Used by the Online Booking Coverage report now and by the navigator API
(Phase 1+), so the desk report and what patients see always agree.

Doctor coverage source (Clinic Portal Settings → Doctor Coverage Source):
- Curated: only what a Portal Doctor Profile lists (Service Categories Covered / Specific Clinic Services).
- History: what the doctor delivered in the last year (the booking catalog, see catalog.py).
- Curated then History (default): curated for doctors whose tables are filled in, history otherwise,
  so every provider stays bookable until the clinic fills coverage in.

Website Service → Doctors narrows a category to the chosen doctors (empty = no limit). It only ever
removes doctors: a chosen doctor must still be eligible under the rules above.

A website service without Booking Items is still bookable when a default clinic service is set: it
gets one implicit item ("cat:<Website Service>") recorded as that service, offered only by the
doctors whose Portal Doctor Profile lists the category (never by history).
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint

from clinic_portal import catalog

SETTINGS = "Clinic Portal Settings"
PROFILE = "Portal Doctor Profile"
CURATED, HISTORY, CURATED_THEN_HISTORY = "Curated", "History", "Curated then History"


def coverage_source() -> str:
	return frappe.db.get_single_value(SETTINGS, "doctor_service_source") or CURATED_THEN_HISTORY


def default_service() -> str | None:
	"""Clinic service recorded for a website service that has no Booking Items (Clinic Portal Settings
	→ Default Clinic Service for Website Services), as its canonical record. None = not set."""
	# Read straight from Singles: works before the new field is synced (then simply "not set").
	rows = frappe.db.sql("select value from tabSingles where doctype=%s and field='default_booking_service'", SETTINGS)
	service = rows and rows[0][0]
	if not service or not frappe.db.exists("Services", service):
		return None
	return duplicate_map().get(service, service)


def duplicate_map() -> dict[str, str]:
	"""{duplicate clinic service: canonical clinic service}, as chosen in Clinic Portal Settings."""
	return dict(
		frappe.get_all(
			"Portal Service Duplicate",
			filters={"parent": SETTINGS, "parenttype": SETTINGS},
			fields=["duplicate_service", "canonical_service"],
			as_list=True,
		)
	)


def curated_coverage() -> dict[str, dict]:
	"""{doctor: {"bookable": bool, "categories": set, "services": set}} from Portal Doctor Profiles."""
	out = {}
	for p in frappe.get_all(PROFILE, fields=["name", "doctor", "is_bookable"]):
		out[p.doctor] = {"bookable": bool(cint(p.is_bookable)), "categories": set(), "services": set()}
	for dt, field, key in (("Portal Doctor Website Service", "website_service", "categories"),
	                       ("Portal Doctor Service", "service", "services")):
		for parent, value in frappe.get_all(dt, filters={"parenttype": PROFILE}, fields=["parent", field], as_list=True):
			if parent in out:
				out[parent][key].add(value)
	return out


def category_doctors() -> dict[str, set]:
	"""{Website Service: {doctors}} for the categories limited to chosen doctors (Website Service →
	Doctors). A category that is not listed has no limit."""
	out: dict[str, set] = {}
	for parent, doctor in frappe.get_all(
		"Website Service Doctor", filters={"parenttype": "Website Service"}, fields=["parent", "doctor"], as_list=True
	):
		out.setdefault(parent, set()).add(doctor)
	return out


def eligible_doctors(category: str, service: str, *, ctx: dict | None = None) -> list[str]:
	"""Doctors who can be booked for `service` (a clinic Services record) under `category` (Website Service)."""
	ctx = ctx or context()
	dups = ctx["duplicates"]
	only = ctx["category_doctors"].get(category)  # the category's own Doctors list, if it has one
	wanted = {service, dups.get(service, service)}

	def matches(services: set) -> bool:  # a duplicate spelling counts as its canonical service
		return bool(wanted & (services | {dups.get(s, s) for s in services}))

	out = []
	for doctor in ctx["active_doctors"]:
		if only and doctor not in only:
			continue
		cur = ctx["curated"].get(doctor)
		if cur and not cur["bookable"]:
			continue
		has_curated = bool(cur and (cur["categories"] or cur["services"]))
		if ctx["source"] == CURATED or (ctx["source"] == CURATED_THEN_HISTORY and has_curated):
			ok = has_curated and (category in cur["categories"] or matches(cur["services"]))
		else:
			ok = matches(ctx["history"].get(doctor, set()))
		if ok:
			out.append(doctor)
	return out


def context() -> dict:
	"""Everything eligible_doctors needs, loaded once (the report checks many items)."""
	data = catalog.get_catalog()
	providers = data.get("providers", {})
	active = frappe.get_all("Doctor", filters={"disabled": 0, "physician_schedule": ("is", "set")}, pluck="name")
	return {
		"source": coverage_source(),
		"duplicates": duplicate_map(),
		"curated": curated_coverage(),
		"category_doctors": category_doctors(),
		"history": {d: set(p.get("services") or []) for d, p in providers.items()},
		"providers": providers,
		"catalog_services": data.get("services", {}),
		"active_doctors": active,
	}


# ---------------------------------------------------------------------------
# Categories (Website Service → Booking Items → eligible doctors), cached for patient requests.
# Cheap to build (< 1 s), so it is rebuilt inline after any change and whenever the catalog is.
# ---------------------------------------------------------------------------

CACHE_KEY = "clinic_portal:navigator:v1"
CACHE_TTL = 10 * 60
GROUPS = {"dental": "خدمات الاسنان", "derma": "خدمات الجلدية"}
CHANNEL_FLAG = {"Website": "web", "Portal": "mobile"}  # booking_channel → item/category flag
IMPLICIT = "cat:"  # id prefix of the implicit item of a category without Booking Items


class ItemNotAvailable(frappe.ValidationError):
	pass


def clear_cache(*args, **kwargs):
	frappe.cache().delete_value(CACHE_KEY)


def on_coverage_change(*args, **kwargs):
	"""Website Service / Settings saved: new categories now, doctor coverage after the catalog rebuild."""
	clear_cache()
	catalog.schedule_refresh()


def get_data() -> dict:
	data = frappe.cache().get_value(CACHE_KEY)
	if data is None:
		data = _build()
		frappe.cache().set_value(CACHE_KEY, data, expires_in_sec=CACHE_TTL)
	return data


def _build() -> dict:
	ctx = context()
	providers = ctx["providers"]
	dups = ctx["duplicates"]
	labels = dict(frappe.get_all("Services", fields=["name", "service"], as_list=True))
	fallback = default_service()
	items_by_category: dict[str, list] = {}
	for it in frappe.get_all(
		"Website Service Booking Item",
		filters={"parenttype": "Website Service", "enabled": 1},
		fields=["name", "parent", "service", "label_ar", "label_en", "visit_kind", "is_default", "duration_minutes",
		        "new_patients", "returning_patients", "requires_prior_visit_days", "min_age", "max_age", "gender",
		        "show_on_website", "show_on_mobile", "sort_order", "idx"],
		order_by="sort_order asc, idx asc",
	):
		items_by_category.setdefault(it.parent, []).append(it)

	categories = []
	for c in frappe.get_all(
		"Website Service", filters={"enabled": 1},
		fields=["name", "slug", "title_ar", "title_en", "icon", "booking_group", "show_on_website", "show_on_mobile"],
		order_by="display_order asc",
	):
		items = []
		for it in items_by_category.get(c.name, []):
			service = dups.get(it.service, it.service)
			doctors = [d for d in eligible_doctors(c.name, service, ctx=ctx) if d in providers]
			if not doctors:
				continue  # nobody to book: leave it out (the coverage report lists it)
			doctors.sort(key=lambda d: (providers[d]["kind"] != catalog.DOCTOR, -cint(providers[d]["visits"])))
			items.append({
				"id": it.name, "service": service,
				"label_ar": it.label_ar or catalog._clean_label(labels.get(service)), "label_en": it.label_en or "",
				"visit_kind": it.visit_kind, "is_default": cint(it.is_default), "duration": cint(it.duration_minutes) or None,
				"new_patients": cint(it.new_patients), "returning_patients": cint(it.returning_patients),
				"requires_prior_visit_days": cint(it.requires_prior_visit_days) or None,
				"min_age": cint(it.min_age) or None, "max_age": cint(it.max_age) or None, "gender": it.gender or "Any",
				"web": cint(it.show_on_website), "mobile": cint(it.show_on_mobile), "providers": doctors,
			})
		if not items and fallback and not items_by_category.get(c.name):
			# No Booking Items set up: bookable as the default clinic service with the profile's doctors.
			only = ctx["category_doctors"].get(c.name)
			doctors = [
				d for d in ctx["active_doctors"]
				if d in providers and (not only or d in only)
				and (cur := ctx["curated"].get(d)) and cur["bookable"] and c.name in cur["categories"]
			]
			if doctors:
				doctors.sort(key=lambda d: (providers[d]["kind"] != catalog.DOCTOR, -cint(providers[d]["visits"])))
				items.append({
					"id": f"{IMPLICIT}{c.name}", "service": fallback, "label_ar": c.title_ar, "label_en": c.title_en or "",
					"visit_kind": "Consultation", "is_default": 1, "duration": None,
					"new_patients": 1, "returning_patients": 1, "requires_prior_visit_days": None,
					"min_age": None, "max_age": None, "gender": "Any",
					"web": cint(c.show_on_website), "mobile": cint(c.show_on_mobile), "providers": doctors,
				})
		if not items:
			continue
		if not any(i["is_default"] for i in items):
			items[0]["is_default"] = 1
		categories.append({
			"name": c.name, "slug": c.slug, "title_ar": c.title_ar, "title_en": c.title_en or "", "icon": c.icon,
			"group": GROUPS.get(c.booking_group, ""), "web": cint(c.show_on_website), "mobile": cint(c.show_on_mobile),
			"items": items,
		})
	return {"categories": categories}


def categories(channel: str | None = None) -> list[dict]:
	"""Bookable categories; `channel` ("web"/"mobile") keeps only what is shown there."""
	cats = get_data()["categories"]
	if channel not in ("web", "mobile"):
		return cats
	out = []
	for c in cats:
		items = [i for i in c["items"] if i[channel]]
		if c[channel] and items:
			out.append({**c, "items": items})
	return out


def find_item(item_id: str) -> tuple[dict, dict] | None:
	for c in get_data()["categories"]:
		for i in c["items"]:
			if i["id"] == item_id:
				return c, i
	return None


def resolve_item(item_id: str, *, service: str | None = None, doctor: str | None = None,
                 channel: str | None = None) -> dict:
	"""Server-side check of a Booking Item request (never trust the client).

	:returns: {"category", "item", "service", "duration"}"""
	found = find_item(item_id)
	if not found:
		frappe.throw(_("This service is no longer available for online booking. Please choose another one."), ItemNotAvailable)
	category, item = found
	flag = CHANNEL_FLAG.get(channel)
	if flag and not (category[flag] and item[flag]):
		frappe.throw(_("This service cannot be booked here. Please choose another one."), ItemNotAvailable)
	if service and catalog.canonical_service(service) != item["service"]:
		frappe.throw(_("The selected service does not match. Please start again."), ItemNotAvailable)
	if doctor and doctor not in item["providers"]:
		frappe.throw(_("This doctor does not offer the selected service online."), ItemNotAvailable)
	return {"category": category["name"], "item": item, "service": item["service"], "duration": item["duration"]}


@frappe.whitelist(methods=["GET"])
def suggest_booking_items(website_service: str) -> list[dict]:
	"""Desk helper: clinic services bookable today whose name matches the category's search words.
	Suggestions only; the clinic reviews them before saving."""
	frappe.has_permission("Website Service", "write", website_service, throw=True)
	doc = frappe.get_doc("Website Service", website_service)
	words = [doc.booking_search or "", *((doc.synonyms_ar or "").replace("،", ",").replace("\n", ",").split(","))]
	words = {catalog._norm_label(w) for w in words if w.strip()}
	group = GROUPS.get(doc.booking_group)
	if not words:
		return []
	out = []
	for s in catalog.get_catalog()["services"].values():
		label = catalog._norm_label(s["label"])
		if (not group or s["group"] == group) and any(w in label for w in words):
			out.append({"service": s["name"], "label": s["label"], "visits": s["visits"], "doctors": len(s["providers"])})
	return sorted(out, key=lambda s: -s["visits"])[:15]
