"""0.6 (Care Navigator, Phase 0): data readiness for guided booking. Idempotent; never deletes or
overwrites clinic data.

- New DocTypes (Booking Reason tree, Booking Items on Website Service, doctor coverage table,
  duplicate-service choices), the Online Booking Manager role, workspace and coverage report.
- Client Appointment CT: four read-only custom fields (channel, path, category, reason). The reason
  is permlevel 1: readable by clinical/admin roles and reception only (not customer service).
- A starter reason tree, seeded as Draft and disabled until clinical sign-off.
- Canonical record for each duplicate-named clinic service (the busiest in the last 12 months).
- Empty Portal Doctor Profiles for catalog providers that have none, so coverage can be filled in
  per doctor (empty tables = today's behaviour, see navigator.py).
- Portal appointments made before 0.6: channel Portal, path Direct (only where still empty).
"""

import os

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.modules.import_file import import_file_by_path
from frappe.permissions import add_permission

from clinic_portal import catalog, cms

MANAGER = "Online Booking Manager"
APPOINTMENT = "Client Appointment CT"
SETTINGS = "Clinic Portal Settings"
PORTAL_NOTE = "حجز عبر البوابة الإلكترونية"  # booking.lock_and_book
# Who may read the (sensitive) booking reason on an appointment.
REASON_READERS = ("System Manager", "Healthcare Administrator", "Doctor", "Physician", "طبيب", "موظف استقبال")

CUSTOM_FIELDS = {
	APPOINTMENT: [
		{"fieldname": "online_booking_section", "fieldtype": "Section Break", "label": "Online Booking", "collapsible": 1},
		{"fieldname": "booking_channel", "fieldtype": "Select", "label": "Booking Channel",
		 "options": "\nWebsite\nPortal\nDesk\nWhatsApp", "read_only": 1, "no_copy": 1, "in_standard_filter": 1},
		{"fieldname": "booking_path", "fieldtype": "Select", "label": "Booking Path", "options": "\nDirect\nGuided",
		 "read_only": 1, "no_copy": 1},
		{"fieldname": "online_booking_col", "fieldtype": "Column Break"},
		{"fieldname": "website_service", "fieldtype": "Link", "label": "Service Category", "options": "Website Service",
		 "read_only": 1, "no_copy": 1},
		{"fieldname": "booking_reason", "fieldtype": "Link", "label": "Booking Reason", "options": "Booking Reason",
		 "read_only": 1, "no_copy": 1, "permlevel": 1, "print_hide": 1, "report_hide": 1},
	]
}

# (key, parent key, label ar, label en, intent, action, icon, question ar, question en, synonyms ar, synonyms en, targets)
# targets: [(Website Service slug, recommended)]. Placeholder wording for clinical review.
STARTER_TREE = [
	("dental", None, "الأسنان", "Teeth", "", "Show children", "tooth",
	 "بماذا نساعدك في أسنانك؟", "What would you like help with for your teeth?", "", "", []),
	("dental-pain", "dental", "ألم أو حساسية في الأسنان", "Tooth pain or sensitivity", "Problem", "Show categories", "tooth",
	 "", "", "وجع, ألم ضرس, حساسية, تسوس", "toothache, sensitive teeth, cavity",
	 [("general-dentistry", 1), ("root-canal", 0)]),
	("dental-checkup", "dental", "فحص دوري أو تنظيف", "Checkup or cleaning", "Checkup", "Show categories", "sparkle",
	 "", "", "كشف, تنظيف, جير, تلميع", "check-up, cleaning, scaling, polishing",
	 [("teeth-cleaning", 1), ("general-dentistry", 0)]),
	("dental-cosmetic", "dental", "تجميل الأسنان", "Cosmetic dentistry", "Consultation", "Show categories", "veneer",
	 "", "", "فينير, ابتسامة هوليود, تبييض, لومينير", "veneers, smile makeover, whitening",
	 [("veneers", 1), ("prosthodontics", 0)]),
	("dental-braces", "dental", "تقويم الأسنان", "Braces or straightening", "Consultation", "Show categories", "ortho",
	 "", "", "تقويم, اعوجاج, تقويم شفاف", "braces, aligners, crooked teeth",
	 [("orthodontics", 1)]),
	("dental-missing", "dental", "تعويض سن مفقود", "Replacing a missing tooth", "Consultation", "Show categories", "implant",
	 "", "", "زراعة, جسر, تركيبة, طقم", "implant, bridge, denture",
	 [("dental-implants", 1), ("prosthodontics", 0)]),
	("derma", None, "البشرة والشعر", "Skin and hair", "", "Show children", "leaf",
	 "بماذا نساعدك في بشرتك أو شعرك؟", "What would you like help with for your skin or hair?", "", "", []),
	("derma-skin", "derma", "مشكلة في البشرة", "A skin concern", "Problem", "Show categories", "leaf",
	 "", "", "حكة, بقع, تصبغات, جفاف", "itching, spots, pigmentation, dry skin", [("dermatology", 1)]),
	("derma-acne", "derma", "حب الشباب", "Acne", "Problem", "Show categories", "leaf",
	 "", "", "حبوب, آثار حب الشباب, رؤوس سوداء", "pimples, acne scars, blackheads", [("dermatology", 1)]),
	("derma-hair", "derma", "الشعر", "Hair", "Problem", "Show categories", "leaf",
	 "", "", "تساقط الشعر, قشرة, فراغات", "hair loss, dandruff, thinning", [("dermatology", 1)]),
	("derma-laser", "derma", "الليزر والتجميل", "Laser and cosmetic", "Specific service", "Show categories", "sparkle",
	 "", "", "ليزر, إزالة الشعر, بوتوكس, فيلر, تقشير", "laser, hair removal, botox, filler, peeling", [("dermatology", 1)]),
	("derma-checkup", "derma", "فحص جلدي", "Skin checkup", "Checkup", "Show categories", "check",
	 "", "", "كشف جلدية, فحص شامات", "skin check, mole check", [("dermatology", 1)]),
]


def execute():
	reload_doctypes()
	setup_role_and_desk()
	setup_appointment_fields()
	backfill_booking_items()
	seed_starter_tree()
	seed_settings()
	seed_duplicates()
	created = seed_doctor_profiles()
	backfill_portal_appointments()
	if created:
		catalog.refresh()
	cms.clear_cache()


def reload_doctypes():
	for module, folder in (
		("clinic_portal", "booking_reason_target"), ("clinic_portal", "portal_doctor_website_service"),
		("clinic_portal", "portal_service_duplicate"), ("clinic_website", "website_service_booking_item"),
		("clinic_portal", "booking_reason"), ("clinic_website", "website_service"),
		("clinic_portal", "portal_doctor_profile"), ("clinic_portal", "clinic_portal_settings"),
	):
		frappe.reload_doc(module, "doctype", folder, force=True)


def setup_role_and_desk():
	if not frappe.db.exists("Role", MANAGER):
		frappe.get_doc({"doctype": "Role", "role_name": MANAGER, "desk_access": 1}).insert(ignore_permissions=True)
	base = frappe.get_app_path("clinic_portal", "clinic_portal")
	import_file_by_path(os.path.join(base, "report", "online_booking_coverage", "online_booking_coverage.json"), force=True)
	import_file_by_path(os.path.join(base, "workspace", "online_booking", "online_booking.json"), force=True)
	# Booking Items and doctor coverage link to the clinic's Services / Doctor: the manager needs to read them.
	for doctype in ("Services", "Doctor"):
		_ensure_perm(doctype, MANAGER, 0)


def setup_appointment_fields():
	meta = frappe.get_meta(APPOINTMENT)
	fields = [dict(f, module="Clinic Portal") for f in CUSTOM_FIELDS[APPOINTMENT]]
	if not meta.has_field("online_booking_section"):
		fields[0]["insert_after"] = meta.fields[-1].fieldname  # own section at the end of the form
	for prev, f in zip(fields, fields[1:]):
		f["insert_after"] = prev["fieldname"]
	create_custom_fields({APPOINTMENT: fields}, update=True)
	for role in REASON_READERS:
		if frappe.db.exists("Role", role):
			_ensure_perm(APPOINTMENT, role, 1)


def _ensure_perm(doctype, role, permlevel):
	"""Additive read rule (the DocType already uses Custom DocPerm, so standard rules are untouched)."""
	if not frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": permlevel, "if_owner": 0}):
		add_permission(doctype, role, permlevel)


def backfill_booking_items():
	"""linked_services (0.4) → Booking Items, only for categories that have no Booking Items yet."""
	for name in frappe.get_all("Website Service", pluck="name"):
		doc = frappe.get_doc("Website Service", name)
		if doc.booking_items or not doc.linked_services:
			continue
		for i, row in enumerate(doc.linked_services):
			doc.append("booking_items", {"service": row.service, "is_default": int(i == 0), "enabled": 1})
		doc.save(ignore_permissions=True)


def seed_starter_tree():
	if frappe.db.count("Booking Reason"):
		return
	slugs = dict(frappe.get_all("Website Service", fields=["slug", "name"], as_list=True))
	names = {}
	for order, (key, parent, ar, en, intent, action, icon, q_ar, q_en, syn_ar, syn_en, targets) in enumerate(STARTER_TREE, 1):
		doc = frappe.get_doc({
			"doctype": "Booking Reason", "label_ar": ar, "label_en": en, "intent_type": intent, "action": action,
			"icon": icon, "question_ar": q_ar, "question_en": q_en,
			"synonyms_ar": syn_ar.replace(", ", "\n"), "synonyms_en": syn_en.replace(", ", "\n"),
			"parent_booking_reason": names.get(parent), "is_group": int(action == "Show children"),
			"enabled": 0, "review_status": "Draft", "sort_order": order * 10, "gender": "Any",
			"show_on_website": 1, "show_on_mobile": 1,
			"targets": [{"website_service": slugs[slug], "rank": rank, "is_recommended": rec}
			            for rank, (slug, rec) in enumerate(targets, 1) if slug in slugs],
		})
		doc.insert(ignore_permissions=True)
		names[key] = doc.name


def seed_settings():
	if not frappe.db.get_single_value(SETTINGS, "doctor_service_source"):
		frappe.db.set_single_value(SETTINGS, "doctor_service_source", "Curated then History")


def seed_duplicates():
	"""Canonical = busiest in the last 12 months (then all-time, then the cleaner spelling). This is
	also what the booking catalog already shows today, so nothing changes for patients."""
	from clinic_portal.clinic_portal.report.online_booking_coverage.online_booking_coverage import duplicate_groups

	settings = frappe.get_single(SETTINGS)
	known = {r.duplicate_service for r in settings.duplicate_services} | {r.canonical_service for r in settings.duplicate_services}
	changed = False
	for group in duplicate_groups():
		if known & {s["name"] for s in group["services"]}:
			continue  # already decided (possibly edited by the clinic)
		canonical = group["services"][0]
		for dup in group["services"][1:]:
			settings.append("duplicate_services", {
				"duplicate_service": dup["name"], "canonical_service": canonical["name"],
				"reason": f"Canonical has {canonical['last_year']} bookings in the last 12 months "
				          f"({canonical['total']} in total) vs {dup['last_year']} ({dup['total']}).",
			})
			changed = True
	if changed:
		settings.flags.ignore_mandatory = True
		settings.save(ignore_permissions=True)


def seed_doctor_profiles() -> int:
	providers = catalog.get_catalog().get("providers", {})
	created = 0
	for doctor, p in providers.items():
		if frappe.db.exists("Portal Doctor Profile", {"doctor": doctor}):
			continue
		# display_name_ar is required: use the name patients already see (catalog.py's fallback).
		doc = frappe.get_doc({"doctype": "Portal Doctor Profile", "doctor": doctor, "is_bookable": 1,
		                      "display_name_ar": p["name_ar"]})
		doc.flags.ignore_validate = True  # same fallbacks as having no profile (catalog.py)
		doc.insert(ignore_permissions=True)
		created += 1
	return created


def backfill_portal_appointments():
	for name in frappe.get_all(APPOINTMENT, filters={"notes": PORTAL_NOTE, "booking_channel": ("is", "not set")}, pluck="name"):
		frappe.db.set_value(APPOINTMENT, name, {"booking_channel": "Portal", "booking_path": "Direct"}, update_modified=False)
