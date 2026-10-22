"""Guest endpoints used by the booking wizard. They never return patient data."""

from __future__ import annotations

import frappe
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, cint, getdate

from clinic_portal import booking, catalog, navigator
from clinic_portal.clinic_portal.doctype.clinic_portal_settings.clinic_portal_settings import get_settings


PUBLIC_PROVIDER_FIELDS = (
	"doctor", "kind", "name_ar", "name_en", "title_ar", "title_en", "bio_ar", "bio_en", "photo", "service_group", "slot_minutes",
	"whatsapp_only", "whatsapp_number",
)


def _public_provider(p: dict) -> dict:
	return {k: p.get(k) for k in PUBLIC_PROVIDER_FIELDS}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_booking_catalog(channel: str | None = None):
	"""Everything the booking wizard needs in one call: services (grouped, most booked first),
	the providers offering each of them, and the Care Navigator categories (Website Service →
	Booking Items → eligible providers; `channel` = web / mobile keeps only what is shown there)."""
	cat = catalog.get_catalog()
	groups: dict[str, list] = {}
	for s in sorted(cat["services"].values(), key=lambda s: -s["visits"]):
		groups.setdefault(s["group"], []).append(
			{"name": s["name"], "label": s["label"], "providers": s["providers"], "popular": False}
		)
	for services in groups.values():
		for s in services[:6]:
			s["popular"] = True
	return {
		"groups": [{"group": g, "services": sv} for g, sv in groups.items()],
		"providers": {d: _public_provider(p) for d, p in cat["providers"].items()},
		"categories": navigator.categories(channel),
		# booked through its categories: clients leave it out of the plain service list
		"default_service": navigator.default_service(),
		"booking_enabled": bool(cint(get_settings().enable_booking)),
	}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_services():
	return [{"group": g["group"], "services": [{"name": s["name"], "label": s["label"]} for s in g["services"]]} for g in get_booking_catalog()["groups"]]


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_doctors(service: str | None = None):
	cat = catalog.get_catalog()
	names = cat["services"][service]["providers"] if service in cat["services"] else list(cat["providers"])
	return [_public_provider(cat["providers"][n]) for n in names]


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=60, seconds=60)
def get_available_dates(
	doctor: str, service: str, from_date: str | None = None, days: int = 14, booking_item: str | None = None,
	channel: str | None = None,
):
	"""Dates (within the booking window) that have at least one free slot."""
	duration = _item_duration(booking_item, service, doctor, channel)
	first_day, last_day = booking.booking_window()
	start = max(getdate(from_date) if from_date else first_day, first_day)
	days = min(max(cint(days), 1), 31)
	result = []
	for i in range(days):
		d = add_days(start, i)
		if d > last_day:
			break
		slots, _duration = booking.compute_free_slots(doctor, d, service, duration=duration)
		if slots:
			result.append({"date": str(d), "count": len(slots)})
	return {"dates": result, "window_end": str(last_day)}


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=120, seconds=60)
def get_slots(doctor: str, service: str, date: str, booking_item: str | None = None, channel: str | None = None):
	duration = _item_duration(booking_item, service, doctor, channel)
	slots, duration = booking.compute_free_slots(doctor, date, service, duration=duration)
	return {"date": str(getdate(date)), "duration": duration, "slots": slots}


def _item_duration(booking_item, service, doctor, channel) -> int | None:
	if not booking_item:
		return None
	return navigator.resolve_item(booking_item, service=service, doctor=doctor, channel=channel)["duration"]


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_registration_options():
	"""Choices for the registration / profile form (Customer requires city and district)."""
	return {
		"cities": frappe.get_all("City", pluck="name", order_by="name asc"),
		"districts": frappe.get_all("District", pluck="name", order_by="name asc"),
		"genders": ["Female", "Male"],
	}
