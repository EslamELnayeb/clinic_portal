"""Care Navigator, Phase 0: data model, sign-off guard, booking_reason privacy, setup idempotency,
coverage report. Nothing here commits; every change is rolled back."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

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
