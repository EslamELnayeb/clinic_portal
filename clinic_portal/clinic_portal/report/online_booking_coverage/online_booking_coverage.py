"""Online Booking Coverage: what is missing before guided booking can go live.

One row per finding. Problem = patients would hit a dead end; Warning = likely a setup mistake;
Info = needs a clinic decision or is shown for review. Read-only: it never changes data.

The Services master has no enabled/disabled flag, so "disabled services still linked" is reported as
booking items whose service had no appointment in the last year (probably retired)."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import add_days, cint, nowdate

from clinic_portal import navigator
from clinic_portal.catalog import _clean_label, _norm_label

PROBLEM, WARNING, INFO = "Problem", "Warning", "Info"
SERVICE, REASON, PROFILE = "Website Service", "Booking Reason", "Portal Doctor Profile"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows = get_rows()
	if filters.severity:
		rows = [r for r in rows if r["severity"] == filters.severity]
	if filters.check:
		rows = [r for r in rows if filters.check.lower() in r["check"].lower()]
	order = {PROBLEM: 0, WARNING: 1, INFO: 2}
	rows.sort(key=lambda r: (order[r["severity"]], r["check"]))
	return columns(), rows


def columns():
	return [
		{"fieldname": "severity", "label": _("Severity"), "fieldtype": "Data", "width": 100},
		{"fieldname": "check", "label": _("Check"), "fieldtype": "Data", "width": 230},
		{"fieldname": "record_type", "label": _("Record Type"), "fieldtype": "Data", "width": 150},
		{"fieldname": "record", "label": _("Record"), "fieldtype": "Dynamic Link", "options": "record_type", "width": 130},
		{"fieldname": "record_label", "label": _("Name"), "fieldtype": "Data", "width": 220},
		{"fieldname": "detail", "label": _("Detail"), "fieldtype": "Data", "width": 460},
	]


def get_rows() -> list[dict]:
	ctx = navigator.context()
	rows: list[dict] = []

	def add(severity, check, record_type, record, label, detail):
		rows.append({"severity": severity, "check": check, "record_type": record_type, "record": record,
		             "record_label": label, "detail": detail})

	service_labels = dict(frappe.get_all("Services", fields=["name", "service"], as_list=True))
	used_last_year = set(frappe.db.sql_list(
		"""SELECT DISTINCT service FROM `tabClient Appointment CT`
		WHERE appointment_date >= %s AND status != 'Cancelled' AND IFNULL(service, '') != ''""",
		add_days(nowdate(), -365),
	))
	dups = ctx["duplicates"]

	# --- categories and their booking items ------------------------------------------------
	categories = frappe.get_all(SERVICE, fields=["name", "title_ar", "enabled"], order_by="display_order asc")
	items = frappe.get_all("Website Service Booking Item", filters={"parenttype": SERVICE},
	                       fields=["name", "parent", "service", "label_ar", "is_default", "enabled"], order_by="idx asc")
	by_category: dict[str, list] = {}
	for it in items:
		by_category.setdefault(it.parent, []).append(it)
	covered_services = set()
	for c in categories:
		enabled_items = [i for i in by_category.get(c.name, []) if cint(i.enabled)]
		if not cint(c.enabled):
			continue
		if not enabled_items:
			add(PROBLEM, "Category without bookable item", SERVICE, c.name, c.title_ar,
			    "No enabled Booking Item: patients choosing this category cannot book.")
			continue
		defaults = sum(cint(i.is_default) for i in enabled_items)
		if defaults != 1:
			add(WARNING, "Default item", SERVICE, c.name, c.title_ar,
			    f"{defaults} enabled items are marked default; exactly one is needed.")
		only = ctx["category_doctors"].get(c.name, set())  # the category's own Doctors list
		bookable_doctors = set()
		for it in enabled_items:
			label = it.label_ar or _clean_label(service_labels.get(it.service))
			covered_services.add(dups.get(it.service, it.service))
			eligible = navigator.eligible_doctors(c.name, it.service, ctx=ctx)
			bookable_doctors.update(eligible)
			if not eligible:
				add(PROBLEM, "Item without doctor", SERVICE, c.name, f"{c.title_ar} → {label}",
				    f"No doctor is eligible for {it.service} under the current source ({ctx['source']})"
				    + (" among the doctors selected in this category's Doctors field." if only else "."))
			if it.service in dups:
				add(WARNING, "Item uses duplicate service", SERVICE, c.name, f"{c.title_ar} → {label}",
				    f"{it.service} is a duplicate; use the canonical {dups[it.service]} ({service_labels.get(dups[it.service])}).")
			if it.service not in used_last_year:
				add(WARNING, "Service not booked in a year", SERVICE, c.name, f"{c.title_ar} → {label}",
				    f"{it.service} had no appointment in the last 365 days (retired?). Services has no disabled flag to check.")

		for doctor in sorted(only - bookable_doctors):
			add(WARNING, "Selected doctor not bookable", SERVICE, c.name, c.title_ar,
			    f"{doctor} is selected in Doctors but is not eligible for any of this category's Booking Items, "
			    "so patients will not see them. Check the doctor's coverage, schedule and Portal Doctor Profile.")

	# --- reason tree -----------------------------------------------------------------------
	reasons = frappe.get_all(REASON, fields=["name", "label_ar", "action", "is_group", "enabled", "review_status",
	                                         "parent_booking_reason"])
	children = {}
	for r in reasons:
		children.setdefault(r.parent_booking_reason or "", []).append(r)
	targets = {}
	for t in frappe.get_all("Booking Reason Target", filters={"parenttype": REASON}, fields=["parent", "website_service"]):
		targets.setdefault(t.parent, []).append(t.website_service)
	category_ok = {c.name for c in categories if cint(c.enabled) and any(cint(i.enabled) for i in by_category.get(c.name, []))}
	for r in reasons:
		if r.action == "Show categories" and not targets.get(r.name):
			add(PROBLEM, "Reason without targets", REASON, r.name, r.label_ar, "Action is Show categories but no targets are set.")
		if r.action == "Show children" and not children.get(r.name):
			add(PROBLEM, "Reason without targets", REASON, r.name, r.label_ar, "Action is Show children but it has no sub-options.")
		for t in targets.get(r.name, []):
			if t not in category_ok:
				add(WARNING, "Reason target not bookable", REASON, r.name, r.label_ar,
				    f"Target {t} is disabled or has no enabled Booking Item.")
		if r.review_status != "Approved":
			add(INFO, "Awaiting clinical sign-off", REASON, r.name, r.label_ar,
			    "Draft wording: cannot be enabled until approved.")

	# --- doctors ---------------------------------------------------------------------------
	for doctor, p in sorted(ctx["providers"].items(), key=lambda kv: -cint(kv[1].get("visits"))):
		cur = ctx["curated"].get(doctor)
		if not (cur and (cur["categories"] or cur["services"])):
			add(INFO, "Doctor coverage not filled in", PROFILE if cur else "Doctor", doctor, p.get("name_ar"),
			    f"Using appointment history ({len(p.get('services') or [])} services). Fill in Service Categories Covered.")

	# --- services bookable today that no category offers --------------------------------------
	for name, s in ctx.get("catalog_services", {}).items():
		if dups.get(name, name) not in covered_services:
			add(INFO, "Bookable today, not in any category", "Services", name, s.get("label"),
			    f"{len(s.get('providers') or [])} doctors, {cint(s.get('visits'))} visits in a year. Add it to a category's Booking Items or leave it out.")

	# --- duplicate clinic services ---------------------------------------------------------------
	for group in duplicate_groups():
		chosen = next((s["name"] for s in group["services"] if s["name"] in dups.values()), None)
		others = ", ".join(f"{s['name']} ({s['label']})" for s in group["services"] if s["name"] != chosen)
		if chosen:
			add(INFO, "Duplicate service", "Services", chosen, service_labels.get(chosen),
			    f"Canonical for {group['group']} “{group['key']}”. Others: {others}.")
		else:
			add(WARNING, "Duplicate service", "Services", group["services"][0]["name"], group["key"],
			    f"No canonical chosen in Clinic Portal Settings: {others}.")
	return rows


def duplicate_groups() -> list[dict]:
	"""Services with the same normalised name in the same service group, busiest (last 12 months) first."""
	since = add_days(nowdate(), -365)
	counts = {
		r.service: r
		for r in frappe.db.sql(
			"""SELECT service, COUNT(*) AS total, SUM(appointment_date >= %s) AS last_year,
				MAX(appointment_date) AS last_date
			FROM `tabClient Appointment CT` WHERE status != 'Cancelled' AND IFNULL(service, '') != ''
			GROUP BY service""",
			since,
			as_dict=True,
		)
	}
	groups: dict[tuple, list] = {}
	for s in frappe.get_all("Services", fields=["name", "service", "service_group"]):
		groups.setdefault((s.service_group or "", _norm_label(s.service)), []).append(s)
	out = []
	for (group, key), services in groups.items():
		if len(services) < 2:
			continue
		rows = []
		for s in services:
			c = counts.get(s.name) or {}
			rows.append({"name": s.name, "label": s.service, "clean": _clean_label(s.service) == s.service,
			             "total": cint(c.get("total")), "last_year": cint(c.get("last_year")), "last_date": c.get("last_date")})
		rows.sort(key=lambda r: (-r["last_year"], -r["total"], not r["clean"]))
		out.append({"group": group, "key": key, "services": rows})
	return out
