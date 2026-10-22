"""What can be booked online: services and the providers (doctors, rooms, devices) offering them.

Default (no setup needed): learned from the last LOOKBACK_DAYS of Client Appointment CT — a provider
offers a service it delivered at least MIN_VISITS times — limited to enabled Doctor records that
have a Physician Schedule.

Doctors: Website Doctor (Website & Mobile CMS) decides which doctors are shown. A provider of kind
Doctor is offered only if an enabled Website Doctor with "Show on Mobile App" links to it; adding,
enabling, disabling or deleting a Website Doctor rebuilds the catalog. Rooms and devices are not
doctors and are not affected.

Portal Doctor Profile overrides per provider: `is_bookable = 0` hides it; its coverage (Service
Categories Covered → their Booking Items, plus Specific Clinic Services) replaces the learned list,
depending on Clinic Portal Settings → Doctor Coverage Source (see navigator.py); display names,
title, photo and provider type come from the profile. A category without Booking Items counts as the
default clinic service (Clinic Portal Settings → Default Clinic Service for Website Services).

"Booking via WhatsApp only" (Website Doctor): the doctor stays listed but has no online slots and
cannot be booked online (booking.py); `whatsapp_only` / `whatsapp_number` tell the app to show a
WhatsApp button instead.

Duplicate clinic services: the canonical record chosen in Clinic Portal Settings stands for its
duplicates (remaining same-name variants: the busiest wins). `duplicates` maps each one.

Building it scans a year of appointments (~7 s on this database), so patients never wait for it:
the last build is kept in redis AND in Clinic Portal Settings (survives `bench clear-cache`), an
hourly scheduler job rebuilds it, and a stale copy (> STALE_SECONDS) triggers a background refresh
while still being served. Only a profile change (or the very first request) builds inline.
"""

from __future__ import annotations

import json
import re

import frappe
from frappe.utils import add_days, cint, get_datetime, now_datetime, nowdate

CACHE_KEY = "clinic_portal:catalog:v4"
STALE_SECONDS = 60 * 60
SETTINGS = "Clinic Portal Settings"
LOOKBACK_DAYS = 365
MIN_VISITS = 3
DOCTOR = "Doctor"
RESOURCE = "Room / Device"


def clear_cache(*args, **kwargs):
	"""Drop every copy (a profile changed) and rebuild in the background."""
	frappe.cache().delete_value(CACHE_KEY)
	frappe.db.set_value(SETTINGS, None, {"catalog_json": None, "catalog_built_on": None})
	_enqueue_refresh()


def refresh() -> dict:
	"""Rebuild and store the catalog. Hourly scheduler job; also called in the background."""
	data = _build()
	built_on = now_datetime()
	frappe.db.set_value(
		SETTINGS, None, {"catalog_json": json.dumps(data, default=str), "catalog_built_on": built_on}
	)
	frappe.cache().set_value(CACHE_KEY, {"data": data, "built_on": str(built_on)})
	# Website pages show which doctors can be booked online: re-render them from the new catalog.
	from clinic_portal import cms

	cms.clear_cache()
	from clinic_portal import navigator

	navigator.clear_cache()
	return data


def get_catalog() -> dict:
	entry = frappe.cache().get_value(CACHE_KEY)
	if entry is None:
		# as_dict: Frappe 13 returns a Single's values in table order, not in the order asked for
		row = frappe.db.get_value(SETTINGS, SETTINGS, ["catalog_json", "catalog_built_on"], as_dict=True) or {}
		if not row.get("catalog_json"):
			return refresh()  # first request ever / right after a profile change
		entry = {"data": json.loads(row["catalog_json"]), "built_on": str(row["catalog_built_on"])}
		frappe.cache().set_value(CACHE_KEY, entry)
	if (now_datetime() - get_datetime(entry["built_on"])).total_seconds() > STALE_SECONDS:
		_enqueue_refresh()  # serve the stale copy now, fresh one on the next request
	return entry["data"]


def schedule_refresh(*args, **kwargs):
	"""Coverage inputs changed (categories, settings, services, doctors): rebuild in the background
	and keep serving the current copy meanwhile."""
	_enqueue_refresh()


def _enqueue_refresh():
	if frappe.flags.in_test:
		return
	# Frappe 13 enqueue has no job_id / deduplicate (extra kwargs are passed on to the method)
	from frappe.utils.background_jobs import get_jobs

	method = "clinic_portal.catalog.refresh"
	if method in get_jobs(site=frappe.local.site, queue="short").get(frappe.local.site, []):
		return
	frappe.enqueue(method, queue="short", enqueue_after_commit=True)


def get_provider(doctor: str) -> dict | None:
	return get_catalog()["providers"].get(doctor)


def _clean_name(first, last) -> str:
	name = " ".join(filter(None, [(first or "").strip(), (last or "").strip()]))
	return re.sub(r"^\s*(dr|د)\s*\.?\s*", "", name, flags=re.I).strip()


def _is_doctor_name(first) -> bool:
	return bool(re.match(r"^\s*(dr|د)\s*\.", first or "", flags=re.I))


def _clean_label(label: str) -> str:
	"""Display form: no stray punctuation/whitespace from the Services master ("مراجعه ." → "مراجعه")."""
	return re.sub(r"\s+", " ", re.sub(r"^[\s.\-،,_]+|[\s.\-،,_]+$", "", label or "")).strip()


def _norm_label(label: str) -> str:
	s = re.sub(r"[ً-ْـ.،,\-_()]", " ", (label or "").lower())
	s = s.translate(str.maketrans("أإآىة", "ااايه"))
	return re.sub(r"\s+", " ", s).strip()


def _merge_duplicate_services(services: dict, providers: dict):
	"""The Services master has spelling variants of the same service ("مراجعه ." / "مراجعة").
	Show one entry per normalized name and group: the most booked record wins, providers merge.
	(Variants listed in Clinic Portal Settings were already folded into their canonical record.)"""
	by_key: dict[tuple, list] = {}
	for s in services.values():
		by_key.setdefault((s["group"], _norm_label(s["label"])), []).append(s)
	for variants in by_key.values():
		if len(variants) < 2:
			continue
		variants.sort(key=lambda s: -s["visits"])
		keep = variants[0]
		for dup in variants[1:]:
			keep["visits"] += dup["visits"]
			for p in dup["providers"]:
				if p not in keep["providers"]:
					keep["providers"].append(p)
				offered = providers[p]["services"]
				if keep["name"] not in offered:
					offered.append(keep["name"])
			del services[dup["name"]]


def _build() -> dict:
	doctors = frappe.get_all(
		"Doctor",
		filters={"disabled": 0, "physician_schedule": ("is", "set")},
		fields=["name", "first_name", "last_name", "image", "time_per_appointment"],
	)
	by_name = {d.name: d for d in doctors}
	if not by_name:
		return {"providers": {}, "services": {}, "duplicates": {}}

	profiles = {p.doctor: p for p in (frappe.get_doc("Portal Doctor Profile", n) for n in frappe.get_all("Portal Doctor Profile", pluck="name"))}

	learned = frappe.db.sql(
		"""SELECT physician, service, COUNT(*) AS visits FROM `tabClient Appointment CT`
		WHERE appointment_date >= %s AND status != 'Cancelled' AND IFNULL(service, '') != ''
			AND physician IN %s
		GROUP BY physician, service HAVING visits >= %s""",
		(add_days(nowdate(), -LOOKBACK_DAYS), tuple(by_name), MIN_VISITS),
		as_dict=True,
	)
	offered: dict[str, dict[str, int]] = {}
	for row in learned:
		offered.setdefault(row.physician, {})[row.service] = cint(row.visits)

	from clinic_portal import navigator

	source = navigator.coverage_source()
	if source != navigator.HISTORY:
		category_services = _category_services()
		category_doctors = navigator.category_doctors()
		curated_doctors = set()
		for doctor, profile in profiles.items():
			curated = {r.service for r in profile.services}
			for row in profile.get("website_services") or []:
				only = category_doctors.get(row.website_service)  # the category's own Doctors list
				if not only or doctor in only:
					curated |= category_services.get(row.website_service, set())
			if curated and doctor in by_name:
				curated_doctors.add(doctor)
				offered[doctor] = {s: offered.get(doctor, {}).get(s, 0) for s in curated}
		if source == navigator.CURATED:
			offered = {d: per for d, per in offered.items() if d in curated_doctors}

	# Chosen canonical records stand for their duplicates.
	duplicates = navigator.duplicate_map()
	for doctor, per in offered.items():
		for dup, canonical in duplicates.items():
			if dup in per:
				per[canonical] = per.get(canonical, 0) + per.pop(dup)

	service_names = {s for per in offered.values() for s in per}
	services_meta = {
		s.name: s
		for s in frappe.get_all(
			"Services", filters={"name": ("in", list(service_names) or [""])}, fields=["name", "service", "service_group"]
		)
	}

	# Photo fallback: the published photo from the Website & Mobile CMS (uploaded once, used everywhere).
	cms_photos = dict(frappe.get_all("Website Doctor", filters={"enabled": 1, "doctor": ("is", "set"), "photo": ("is", "set")},
	                                 fields=["doctor", "photo"], as_list=True)) if frappe.db.table_exists("Website Doctor") else {}
	published = published_doctors()
	whatsapp = whatsapp_only_doctors()

	providers, services = {}, {}
	for doctor, per_service in offered.items():
		d = by_name.get(doctor)
		profile = profiles.get(doctor)
		if not d or (profile and not profile.is_bookable):
			continue
		per_service = {s: n for s, n in per_service.items() if s in services_meta}
		if not per_service:
			continue
		clean = _clean_name(d.first_name, d.last_name)
		kind = (profile and profile.get("provider_type")) or (DOCTOR if _is_doctor_name(d.first_name) else RESOURCE)
		if kind == DOCTOR and doctor not in published:
			continue  # not a published Website Doctor: not shown in the app, not bookable online
		groups = [services_meta[s].service_group for s in per_service]
		providers[doctor] = {
			"doctor": doctor,
			"kind": kind,
			"name_ar": (profile and profile.display_name_ar) or (f"د. {clean}" if kind == DOCTOR else clean),
			"name_en": (profile and profile.display_name_en) or (f"Dr. {clean}" if kind == DOCTOR else clean),
			"title_ar": profile and profile.title_ar,
			"title_en": profile and profile.title_en,
			"bio_ar": profile and profile.bio_ar,
			"bio_en": profile and profile.bio_en,
			"photo": _public_photo(profile and profile.photo, cms_photos.get(doctor), d.image),
			"service_group": (profile and profile.service_group) or max(set(groups), key=groups.count),
			"slot_minutes": cint(profile and profile.slot_minutes) or cint(d.time_per_appointment) or 30,
			"visits": sum(per_service.values()),
			"services": sorted(per_service, key=per_service.get, reverse=True),
			"sort_order": cint(profile and profile.sort_order),
			"whatsapp_only": doctor in whatsapp,
			"whatsapp_number": whatsapp.get(doctor),
		}
		for s, n in per_service.items():
			meta = services_meta[s]
			entry = services.setdefault(
				s, {"name": s, "label": _clean_label(meta.service), "group": meta.service_group or "", "visits": 0, "providers": []}
			)
			entry["visits"] += n
			entry["providers"].append(doctor)

	_merge_duplicate_services(services, providers)
	for entry in services.values():
		# doctors before rooms/devices, then busiest first
		entry["providers"].sort(key=lambda p: (providers[p]["kind"] != DOCTOR, -providers[p]["visits"]))
	return {"providers": providers, "services": services, "duplicates": duplicates}


def published_doctors() -> set[str]:
	"""Clinic Doctors shown in the mobile app / online booking: the enabled Website Doctors with
	"Show on Mobile App" (the same records the website's doctors page is built from)."""
	if not frappe.db.table_exists("Website Doctor"):
		return set()
	return set(frappe.get_all(
		"Website Doctor", filters={"enabled": 1, "show_on_mobile": 1, "doctor": ("is", "set")}, pluck="doctor"
	))


def _public_photo(*candidates) -> str | None:
	"""The first photo patients can load: a private file (/private/…) is refused to them, so it is skipped."""
	return next((url for url in candidates if url and not url.startswith("/private/")), None)


def whatsapp_only_doctors() -> dict[str, str]:
	"""{clinic Doctor: WhatsApp number} for the enabled Website Doctors marked "Booking via WhatsApp only"."""
	if not frappe.db.table_exists("Website Doctor") or not frappe.db.has_column("Website Doctor", "whatsapp_only"):
		return {}
	from clinic_portal import cms

	rows = frappe.get_all(
		"Website Doctor", filters={"enabled": 1, "whatsapp_only": 1, "doctor": ("is", "set")}, fields=["doctor", "whatsapp_number"]
	)
	return {r.doctor: cms.doctor_whatsapp(r.whatsapp_number) for r in rows}


def _category_services() -> dict[str, set]:
	"""{Website Service: {clinic services of its enabled Booking Items}} for enabled categories."""
	enabled = set(frappe.get_all("Website Service", filters={"enabled": 1}, pluck="name"))
	out: dict[str, set] = {}
	for parent, service in frappe.get_all(
		"Website Service Booking Item", filters={"parenttype": "Website Service", "enabled": 1},
		fields=["parent", "service"], as_list=True,
	):
		if parent in enabled:
			out.setdefault(parent, set()).add(service)
	# A category without Booking Items is booked as the default clinic service (navigator.py).
	from clinic_portal import navigator

	fallback = navigator.default_service()
	if fallback:
		for parent in enabled - set(out):
			out[parent] = {fallback}
	return out


def canonical_service(service: str | None) -> str | None:
	return get_catalog().get("duplicates", {}).get(service, service) if service else service
