"""Care Navigator: shared rules for guided booking (which doctors cover a category / clinic service,
duplicate clinic services). Used by the Online Booking Coverage report now and by the navigator API
(Phase 1+), so the desk report and what patients see always agree.

Doctor coverage source (Clinic Portal Settings → Doctor Coverage Source):
- Curated: only what a Portal Doctor Profile lists (Service Categories Covered / Specific Clinic Services).
- History: what the doctor delivered in the last year (the booking catalog, see catalog.py).
- Curated then History (default): curated for doctors whose tables are filled in, history otherwise,
  so every provider stays bookable until the clinic fills coverage in.
"""

import frappe
from frappe.utils import cint

from clinic_portal import catalog

SETTINGS = "Clinic Portal Settings"
PROFILE = "Portal Doctor Profile"
CURATED, HISTORY, CURATED_THEN_HISTORY = "Curated", "History", "Curated then History"


def coverage_source() -> str:
	return frappe.db.get_single_value(SETTINGS, "doctor_service_source") or CURATED_THEN_HISTORY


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


def eligible_doctors(category: str, service: str, *, ctx: dict | None = None) -> list[str]:
	"""Doctors who can be booked for `service` (a clinic Services record) under `category` (Website Service)."""
	ctx = ctx or context()
	dups = ctx["duplicates"]
	wanted = {service, dups.get(service, service)}

	def matches(services: set) -> bool:  # a duplicate spelling counts as its canonical service
		return bool(wanted & (services | {dups.get(s, s) for s in services}))

	out = []
	for doctor in ctx["active_doctors"]:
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
		"history": {d: set(p.get("services") or []) for d, p in providers.items()},
		"providers": providers,
		"catalog_services": data.get("services", {}),
		"active_doctors": active,
	}
