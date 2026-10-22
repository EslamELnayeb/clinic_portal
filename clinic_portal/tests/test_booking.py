"""Integration tests — run on the staging site only:

    bench --site clinic-staging.syncorehq.com run-tests --app clinic_portal

lock_and_book() commits (see booking._lock_doctor), so fixtures are created and removed
explicitly instead of relying on the test-case rollback.
"""

import frappe
from clinic_portal.tests import FrappeTestCase
from frappe.utils import add_days, nowdate

from clinic_portal import booking
from clinic_portal.api import patient as patient_api
from clinic_portal.registration import create_website_user
from clinic_portal.tests.test_national_id import make_id

SCHEDULE = "_Test Portal Schedule"
DAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")


class TestBooking(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		if not frappe.db.exists("Physician Schedule CT", SCHEDULE):
			frappe.get_doc(
				{
					"doctype": "Physician Schedule CT",
					"schedule_name": SCHEDULE,
					"time_slots": [{"day": d, "from_time": "09:00:00", "to_time": "12:00:00"} for d in DAYS],
				}
			).insert()
		cls.doctor = frappe.get_doc(
			{
				"doctype": "Doctor",
				"first_name": "_Test Portal Doctor",
				"physician_schedule": SCHEDULE,
				"time_per_appointment": "30",
				"allowed_late_time": "0",
			}
		).insert().name
		cls.service = frappe.get_all("Services", limit=1, pluck="name")[0]
		frappe.get_doc(
			{
				"doctype": "Portal Doctor Profile",
				"doctor": cls.doctor,
				"display_name_ar": "د. اختبار",
				"is_bookable": 1,
				"services": [{"service": cls.service}],
			}
		).insert()

		settings = frappe.get_single("Clinic Portal Settings")
		cls._old_settings = settings.as_dict()
		settings.update(
			{
				"enable_booking": 1,
				"booking_window_days": 30,
				"min_lead_minutes": 0,
				"cancel_cutoff_hours": 4,
				"default_lead_source": settings.default_lead_source
				or frappe.get_all("Lead Source", limit=1, pluck="name")[0],
			}
		)
		settings.save()

		cls.customers = []
		for i, mobile in enumerate(("0599000001", "0599000002")):
			id_no = make_id(f"19900000{i}")
			c = frappe.get_doc(
				{
					"doctype": "Customer",
					"customer_name": f"_Test Portal Patient {i}",
					"customer_group": settings.customer_group
					or frappe.db.get_single_value("Selling Settings", "customer_group"),
					"territory": settings.territory or frappe.db.get_single_value("Selling Settings", "territory"),
					"cell_phone": mobile,
					"id_no": id_no,
				}
			)
			c.flags.ignore_mandatory = True
			c.insert()
			user = create_website_user(c.customer_name, mobile)
			frappe.get_doc(
				{"doctype": "Portal Patient Link", "id_no": id_no, "customer": c.name, "user": user, "mobile_no": mobile}
			).insert(ignore_permissions=True)
			cls.customers.append((c.name, user))
		cls.day = add_days(nowdate(), 3)
		frappe.db.commit()

	@classmethod
	def tearDownClass(cls):
		frappe.set_user("Administrator")
		for name in frappe.get_all(booking.APPOINTMENT, filters={"physician": cls.doctor}, pluck="name"):
			frappe.delete_doc(booking.APPOINTMENT, name, force=True, ignore_permissions=True)
		for customer, user in cls.customers:
			frappe.db.delete("Portal Patient Link", {"user": user})
			frappe.delete_doc("User", user, force=True, ignore_permissions=True)
			frappe.delete_doc("Customer", customer, force=True, ignore_permissions=True)
		frappe.delete_doc("Portal Doctor Profile", cls.doctor, force=True)
		frappe.delete_doc("Doctor", cls.doctor, force=True)
		frappe.db.delete("Day off Schedule", {"doctor": cls.doctor})
		settings = frappe.get_single("Clinic Portal Settings")
		for f in ("enable_booking", "booking_window_days", "min_lead_minutes", "cancel_cutoff_hours", "default_lead_source"):
			settings.set(f, cls._old_settings.get(f))
		settings.flags.ignore_mandatory = True
		settings.save()
		frappe.db.commit()
		super().tearDownClass()

	def slots(self, day=None):
		return [s["time"] for s in booking.compute_free_slots(self.doctor, day or self.day, self.service)[0]]

	def test_01_schedule_slots(self):
		self.assertEqual(self.slots(), ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30"])

	def test_02_outside_window(self):
		self.assertEqual(self.slots(add_days(nowdate(), -1)), [])
		self.assertEqual(self.slots(add_days(nowdate(), 45)), [])

	def test_03_book_removes_slot_and_blocks_double_booking(self):
		customer, user = self.customers[0]
		doc = booking.lock_and_book(customer, self.doctor, self.service, self.day, "10:00", booked_by=user)
		self.assertEqual(doc.status, "Scheduled")
		self.assertEqual(str(doc.appointment_time), "10:00:00")
		self.assertNotIn("10:00", self.slots())
		with self.assertRaises(booking.SlotTaken):
			booking.lock_and_book(self.customers[1][0], self.doctor, self.service, self.day, "10:00", booked_by=user)

	def test_04_day_off_blocks(self):
		day = add_days(nowdate(), 4)
		frappe.get_doc(
			{"doctype": "Day off Schedule", "doctor": self.doctor, "date": day, "from_time": "09:00:00", "to_time": "11:00:00"}
		).insert(ignore_permissions=True)
		self.assertEqual(self.slots(day), ["11:00", "11:30"])

	def test_05_unknown_service_rejected(self):
		other = frappe.get_all("Services", filters={"name": ("!=", self.service)}, limit=1, pluck="name")[0]
		with self.assertRaises(booking.BookingNotAllowed):
			booking.compute_free_slots(self.doctor, self.day, other)

	def test_06_reschedule_and_cancel(self):
		customer, user = self.customers[0]
		doc = booking.lock_and_book(customer, self.doctor, self.service, self.day, "11:00", booked_by=user)
		booking.reschedule(doc.name, self.day, "11:30", by_user=user)
		self.assertEqual(str(frappe.db.get_value(booking.APPOINTMENT, doc.name, "appointment_time")), "11:30:00")
		self.assertIn("11:00", self.slots())
		booking.cancel(doc.name, by_user=user)
		self.assertEqual(frappe.db.get_value(booking.APPOINTMENT, doc.name, "status"), "Cancelled")
		self.assertIn("11:30", self.slots())

	def test_07_cutoff(self):
		customer, user = self.customers[0]
		settings = frappe.get_single("Clinic Portal Settings")
		settings.cancel_cutoff_hours = 24 * 10
		settings.save()
		try:
			doc = booking.lock_and_book(customer, self.doctor, self.service, self.day, "09:00", booked_by=user)
			with self.assertRaises(booking.BookingNotAllowed):
				booking.cancel(doc.name, by_user=user)
		finally:
			settings.cancel_cutoff_hours = 4
			settings.save()

	def test_08_patient_cannot_touch_other_patients(self):
		(c0, u0), (c1, u1) = self.customers
		doc = booking.lock_and_book(c0, self.doctor, self.service, self.day, "09:30", booked_by=u0)
		frappe.set_user(u1)
		try:
			with self.assertRaises(frappe.PermissionError):
				patient_api.cancel(doc.name)
			with self.assertRaises(frappe.PermissionError):
				patient_api.book(c0, self.doctor, self.service, self.day, "11:30")
			self.assertNotIn(doc.name, [a.name for a in patient_api.get_appointments("upcoming")])
		finally:
			frappe.set_user("Administrator")
