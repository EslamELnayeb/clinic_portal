"""Care Navigator, Phase 1: Booking Item rules (slot length on the doctor's grid, server-side item
checks, curated coverage in the catalog). Nothing here commits; changes are rolled back."""

from datetime import timedelta
from unittest.mock import patch

import frappe
from clinic_portal.tests import FrappeTestCase

from clinic_portal import booking, catalog, navigator


def slot(h, m, minutes=30):
	start = timedelta(hours=h, minutes=m)
	return {"from_time": start, "to_time": start + timedelta(minutes=minutes)}


# Doctor works 16:00–18:00 and 20:00–21:00 on a 30-minute grid.
SCHEDULE = {"available_slots": [slot(16, 0), slot(16, 30), slot(17, 0), slot(17, 30), slot(20, 0), slot(20, 30)],
            "appointments": []}
PROVIDER = {"slot_minutes": 30, "services": ["SVC-A"]}


class TestItemDuration(FrappeTestCase):
	def free(self, duration=None, appointments=()):
		data = dict(SCHEDULE, appointments=list(appointments))
		date = frappe.utils.add_days(frappe.utils.nowdate(), 2)
		with patch.object(booking, "get_bookable_provider", return_value=PROVIDER), \
				patch.object(booking, "_schedule", return_value=data), patch.object(booking, "_time_off", return_value=[]):
			slots, length = booking.compute_free_slots("DOC-X", date, "SVC-A", duration=duration)
		return [s["time"] for s in slots], length

	def test_default_is_unchanged(self):
		self.assertEqual(self.free(), (["16:00", "16:30", "17:00", "17:30", "20:00", "20:30"], 30))

	def test_longer_item_stays_on_grid_and_inside_working_time(self):
		# 60 min: starts stay on the 30-min grid; 17:30 and 20:30 would run past the end of a block.
		self.assertEqual(self.free(60), (["16:00", "16:30", "17:00", "20:00"], 60))

	def test_longer_item_needs_continuous_free_time(self):
		busy = [{"name": "X", "status": "Scheduled", "appointment_time": timedelta(hours=17), "duration": 30}]
		self.assertEqual(self.free(60, busy)[0], ["16:00", "20:00"])

	def test_working_blocks(self):
		self.assertEqual(booking._working_blocks(SCHEDULE["available_slots"]), [(960, 1080), (1200, 1260)])


CATEGORIES = {"categories": [{
	"name": "CAT-1", "web": 1, "mobile": 0,
	"items": [{"id": "IT-1", "service": "SVC-A", "duration": 60, "web": 1, "mobile": 1, "providers": ["DOC-1"]}],
}]}


class TestResolveItem(FrappeTestCase):
	def resolve(self, item="IT-1", **kw):
		with patch.object(navigator, "get_data", return_value=CATEGORIES), \
				patch.object(catalog, "canonical_service", side_effect=lambda s: {"SVC-DUP": "SVC-A"}.get(s, s)):
			return navigator.resolve_item(item, **kw)

	def test_valid(self):
		r = self.resolve(service="SVC-A", doctor="DOC-1", channel="Website")
		self.assertEqual((r["category"], r["service"], r["duration"]), ("CAT-1", "SVC-A", 60))

	def test_duplicate_spelling_matches(self):
		self.assertEqual(self.resolve(service="SVC-DUP")["service"], "SVC-A")

	def test_rejections_are_417(self):
		for kw in ({"item": "missing"}, {"channel": "Portal"}, {"service": "SVC-B"}, {"doctor": "DOC-2"}):
			with self.assertRaises(navigator.ItemNotAvailable) as ctx:
				self.resolve(**kw)
			self.assertEqual(getattr(ctx.exception, "http_status_code", 417), 417, kw)

	def test_disabled_reason_rejected(self):
		self.assertRaises(booking.BookingNotAllowed, booking._valid_reason, "BR-0002")  # starter tree: disabled
		self.assertIsNone(booking._valid_reason(None))


class TestCuratedCoverage(FrappeTestCase):
	"""A doctor's Service Categories Covered replace the learned services (Curated then History)."""

	def test_curated_categories_replace_history(self):
		providers = catalog._build()["providers"]
		doctor = next(d for d, p in providers.items() if len(p["services"]) > 1 and frappe.db.exists("Portal Doctor Profile", d))
		other = next(d for d in providers if d != doctor)
		service = providers[doctor]["services"][-1]
		category = frappe.get_all("Website Service", filters={"enabled": 1}, pluck="name", limit=1)[0]
		ws = frappe.get_doc("Website Service", category)
		ws.append("booking_items", {"service": service, "is_default": 1, "enabled": 1})
		ws.save()
		profile = frappe.get_doc("Portal Doctor Profile", doctor)
		profile.set("website_services", [{"website_service": category}])
		profile.flags.ignore_validate = True
		profile.save()

		built = catalog._build()["providers"]
		self.assertEqual(built[doctor]["services"], [catalog.canonical_service(service)])
		self.assertEqual(built[other]["services"], providers[other]["services"])  # untouched

		frappe.db.set_value("Clinic Portal Settings", None, "doctor_service_source", navigator.HISTORY)
		self.assertEqual(set(catalog._build()["providers"][doctor]["services"]), set(providers[doctor]["services"]))
		frappe.db.set_value("Clinic Portal Settings", None, "doctor_service_source", navigator.CURATED)
		self.assertEqual(list(catalog._build()["providers"]), [doctor])


class TestWhatsAppOnly(FrappeTestCase):
	"""Website Doctor → "Booking via WhatsApp only": listed, but no online slots and no online booking."""

	def provider(self, **extra):
		return patch.object(booking, "get_bookable_provider", return_value={**PROVIDER, **extra})

	def test_no_slots(self):
		date = frappe.utils.add_days(frappe.utils.nowdate(), 2)
		with patch.object(booking, "_schedule", return_value=SCHEDULE), patch.object(booking, "_time_off", return_value=[]):
			with self.provider():
				self.assertTrue(booking.compute_free_slots("DOC-X", date, "SVC-A")[0])
			with self.provider(whatsapp_only=True, whatsapp_number="966500000000"):
				self.assertEqual(booking.compute_free_slots("DOC-X", date, "SVC-A")[0], [])

	def test_booking_and_reschedule_rejected(self):
		date = frappe.utils.add_days(frappe.utils.nowdate(), 2)
		with self.provider(whatsapp_only=True):
			self.assertRaises(booking.BookingNotAllowed, booking._requested_slot, "DOC-X", date, "16:00", "SVC-A")

	def test_number_falls_back_to_clinic(self):
		from clinic_portal import cms

		self.assertEqual(cms.doctor_whatsapp("+966 50 000 0000"), "966500000000")
		self.assertEqual(cms.doctor_whatsapp(None), cms.doctor_whatsapp(""))

	def test_private_photo_is_skipped(self):
		self.assertEqual(catalog._public_photo("/private/files/a.jpg", None, "/files/b.jpg"), "/files/b.jpg")
		self.assertIsNone(catalog._public_photo("/private/files/a.jpg", None))

	def test_doctors_field_link_query(self):
		from frappe.desk.search import search_link

		# Frappe 13: search_link puts the rows in frappe.response instead of returning them.
		search_link("Doctor", "", query="clinic_portal.cms.doctor_link_query")
		rows = frappe.response.get("results")
		self.assertTrue(rows and all("value" in r and "description" in r for r in rows))
