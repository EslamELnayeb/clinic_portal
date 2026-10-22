"""Care Navigator, Phase 0: data model, sign-off guard, booking_reason privacy, setup idempotency,
coverage report. Nothing here commits; every change is rolled back."""

from unittest.mock import patch

import frappe
from clinic_portal.tests import FrappeTestCase

from clinic_portal import navigator
from clinic_portal.clinic_portal.report.online_booking_coverage import online_booking_coverage as coverage
from clinic_portal.patches.v0_6 import care_navigator_setup as setup

APPOINTMENT = "Client Appointment CT"


def reason(**kw):
	return frappe.get_doc({"doctype": "Booking Reason", "label_ar": "_اختبار", "action": "Contact clinic", **kw})


class TestBookingReason(FrappeTestCase):
	def test_cannot_enable_without_sign_off(self):
		self.assertRaises(frappe.ValidationError, reason(enabled=1, review_status="Draft").insert)

	def test_approval_is_stamped(self):
		doc = reason().insert()
		self.assertFalse(doc.approved_by)
		doc.review_status = "Approved"
		doc.enabled = 1
		doc.save()
		self.assertEqual(doc.approved_by, frappe.session.user)
		self.assertTrue(doc.approved_on)

	def test_age_range(self):
		self.assertRaises(frappe.ValidationError, reason(min_age=40, max_age=18).insert)

	def test_starter_tree_is_draft_and_disabled(self):
		seeded = frappe.get_all("Booking Reason", filters={"label_ar": ("in", [r[2] for r in setup.STARTER_TREE])},
		                        fields=["enabled", "review_status"])
		self.assertTrue(seeded)
		self.assertTrue(all(not r.enabled and r.review_status == "Draft" for r in seeded))


class TestBookingReasonPrivacy(FrappeTestCase):
	def levels(self, *roles):
		with patch("frappe.get_roles", return_value=list(roles)):
			return frappe.get_meta(APPOINTMENT).get_permlevel_access("read")

	def test_field_is_permlevel_1(self):
		self.assertEqual(frappe.get_meta(APPOINTMENT).get_field("booking_reason").permlevel, 1)

	def test_clinical_admin_and_reception_can_read(self):
		for role in ("System Manager", "Healthcare Administrator", "Doctor", "Physician", "طبيب", "موظف استقبال"):
			self.assertIn(1, self.levels(role), role)

	def test_customer_service_cannot_read(self):
		self.assertNotIn(1, self.levels("خدمات عملاء"))
		self.assertIn(0, self.levels("خدمات عملاء"))  # the rest of the appointment is unchanged


class TestSetupIdempotent(FrappeTestCase):
	def counts(self):
		return {dt: frappe.db.count(dt) for dt in ("Booking Reason", "Portal Service Duplicate", "Portal Doctor Profile",
		                                            "Custom DocPerm", "Website Service Booking Item")}

	def test_rerun_changes_nothing(self):
		before = self.counts()
		setup.setup_appointment_fields()
		setup.seed_starter_tree()
		setup.seed_settings()
		setup.seed_duplicates()
		setup.backfill_booking_items()
		setup.backfill_portal_appointments()
		self.assertEqual(before, self.counts())

	def test_every_duplicate_group_has_one_canonical(self):
		dups = navigator.duplicate_map()
		for group in coverage.duplicate_groups():
			names = {s["name"] for s in group["services"]}
			canonicals = {dups.get(n, n) for n in names}
			self.assertEqual(len(canonicals), 1, group["key"])
			self.assertNotIn(canonicals.pop(), dups)  # a canonical is never itself a duplicate


class TestCoverage(FrappeTestCase):
	def test_report_runs(self):
		columns, rows = coverage.execute({})
		self.assertTrue(columns)
		checks = {r["check"] for r in rows}
		self.assertIn("Category without bookable item", checks)  # no Booking Items yet
		self.assertIn("Awaiting clinical sign-off", checks)

	def test_empty_coverage_keeps_history(self):
		"""Curated then History: a doctor with empty coverage tables is eligible for what they deliver today."""
		ctx = navigator.context()
		doctor, provider = next(iter(ctx["providers"].items()))
		service = provider["services"][0]
		ctx["curated"][doctor] = {"bookable": True, "categories": set(), "services": set()}
		ctx["source"] = navigator.CURATED_THEN_HISTORY
		self.assertIn(doctor, navigator.eligible_doctors("_none", service, ctx=ctx))
		ctx["source"] = navigator.CURATED
		self.assertNotIn(doctor, navigator.eligible_doctors("_none", service, ctx=ctx))
		ctx["curated"][doctor]["categories"] = {"_cat"}
		self.assertIn(doctor, navigator.eligible_doctors("_cat", "_any", ctx=ctx))

	def test_only_website_doctors_are_offered(self):
		"""Doctors in the booking catalog are the published Website Doctors; rooms/devices are not filtered."""
		from clinic_portal import catalog

		providers = catalog._build()["providers"]
		published = catalog.published_doctors()
		doctors = {d for d, p in providers.items() if p["kind"] == catalog.DOCTOR}
		self.assertTrue(doctors <= published)
		with patch.object(catalog, "published_doctors", return_value=set()):
			hidden = catalog._build()["providers"]
		self.assertFalse([p for p in hidden.values() if p["kind"] == catalog.DOCTOR])
		self.assertEqual({d for d in providers if d not in doctors}, set(hidden))

	def _curated_app(self):
		"""Catalog + categories as the app gets them with a default clinic service and source = Curated."""
		from clinic_portal import catalog

		service = frappe.db.get_value("Services", {}, "name")
		with patch.object(navigator, "default_service", return_value=service), \
				patch.object(navigator, "coverage_source", return_value=navigator.CURATED):
			cat = catalog._build()
			with patch.object(catalog, "get_catalog", return_value=cat):
				return service, cat, navigator._build()["categories"]

	def test_category_without_items_uses_profile_doctors(self):
		"""A website service without Booking Items is booked as the default clinic service, by exactly
		the doctors whose Portal Doctor Profile lists it."""
		service, cat, categories = self._curated_app()
		curated = navigator.curated_coverage()
		only = navigator.category_doctors()
		implicit = [(c, i) for c in categories for i in c["items"] if i["id"].startswith(navigator.IMPLICIT)]
		for c, item in implicit:
			self.assertEqual(item["service"], service)
			expected = {
				d for d, cur in curated.items()
				if cur["bookable"] and c["name"] in cur["categories"] and d in cat["providers"]
				and (not only.get(c["name"]) or d in only[c["name"]])
			}
			self.assertEqual(set(item["providers"]), expected)
		if not implicit:
			return
		c, item = implicit[0]
		with patch.object(navigator, "get_data", return_value={"categories": categories}):
			navigator.resolve_item(item["id"], service=service, doctor=item["providers"][0])
			self.assertRaises(navigator.ItemNotAvailable, navigator.resolve_item, item["id"], doctor="_not_covering")

	def test_curated_app_has_no_rooms_derma_or_private_photos(self):
		from clinic_portal import catalog, cms

		_service, cat, _categories = self._curated_app()
		curated = {d for d, cur in navigator.curated_coverage().items() if cur["categories"] or cur["services"]}
		self.assertTrue(set(cat["providers"]) <= curated)  # nobody is offered from appointment history
		if not frappe.db.exists("Website Service", {"enabled": 1, "booking_group": "derma"}):
			self.assertFalse([s for s in cat["services"].values() if s["group"] == cms.DERMA_GROUP])
		self.assertFalse([p for p in cat["providers"].values() if (p["photo"] or "").startswith("/private/")])

	def test_category_doctors_limit(self):
		"""Website Service → Doctors: empty = every eligible doctor, filled = only the chosen ones."""
		ctx = navigator.context()
		doctor, provider = next(iter(ctx["providers"].items()))
		service = provider["services"][0]
		ctx["source"] = navigator.HISTORY
		ctx["curated"].pop(doctor, None)
		ctx["category_doctors"] = {}
		self.assertIn(doctor, navigator.eligible_doctors("_cat", service, ctx=ctx))
		ctx["category_doctors"] = {"_cat": {"_someone_else"}}
		self.assertNotIn(doctor, navigator.eligible_doctors("_cat", service, ctx=ctx))
		self.assertIn(doctor, navigator.eligible_doctors("_other", service, ctx=ctx))  # other categories unaffected
		ctx["category_doctors"]["_cat"].add(doctor)
		self.assertEqual(navigator.eligible_doctors("_cat", service, ctx=ctx), [doctor])
