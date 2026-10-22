"""Integration tests for ID-first registration and ID + mobile + PIN login.

    bench --site <site> run-tests --module clinic_portal.tests.test_registration

registration.register() commits (named lock), so every record created here is tracked and
deleted in tearDown.
"""

import frappe
from clinic_portal.tests import FrappeTestCase
from frappe.utils import add_days, nowdate

from clinic_portal import registration as reg
from clinic_portal.tests.test_national_id import make_id

LINK = "Portal Patient Link"


class TestRegistration(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.city = frappe.get_all("City", limit=1, pluck="name")[0]
		self.district = frappe.get_all("District", limit=1, pluck="name")[0]
		settings = frappe.get_single("Clinic Portal Settings")
		settings.enable_registration = 1
		settings.default_lead_source = settings.default_lead_source or frappe.get_all(
			"Lead Source", limit=1, pluck="name"
		)[0]
		settings.flags.ignore_mandatory = True
		settings.save()
		self.ids = []
		self.customers = []
		frappe.db.commit()

	def tearDown(self):
		frappe.set_user("Administrator")
		for id_no in self.ids:
			frappe.cache().delete_value(reg._fail_key(id_no))
			frappe.cache().delete(frappe.cache().make_key(f"clinic_portal:rl:portal_login:{id_no}"))
			for link in frappe.get_all(LINK, filters={"id_no": id_no}, fields=["name", "user", "customer"]):
				frappe.delete_doc(LINK, link.name, force=True, ignore_permissions=True)
				frappe.delete_doc("User", link.user, force=True, ignore_permissions=True)
				self.customers.append(link.customer)
			self.customers += [c.name for c in reg.customers_by_id(id_no)]
		for name in set(self.customers):
			for appt in frappe.get_all("Client Appointment CT", filters={"client": name}, pluck="name"):
				frappe.delete_doc("Client Appointment CT", appt, force=True, ignore_permissions=True)
			if frappe.db.exists("Customer", name):
				frappe.delete_doc("Customer", name, force=True, ignore_permissions=True)
		frappe.db.commit()

	# -- helpers ---------------------------------------------------------------
	def new_id(self, n: int) -> str:
		id_no = make_id(f"1990001{n:02d}")
		self.ids.append(id_no)
		return id_no

	def customer(self, mobile, id_no=None, dob=None, name="_Test Reg Patient"):
		c = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": name,
				"customer_type": "Individual",
				"customer_group": frappe.db.get_single_value("Selling Settings", "customer_group"),
				"territory": frappe.db.get_single_value("Selling Settings", "territory"),
				"cell_phone": mobile,
				"id_no": id_no,
				"date_of_birth": dob,
			}
		)
		c.flags.ignore_mandatory = True
		c.insert(ignore_permissions=True)
		self.customers.append(c.name)
		frappe.db.commit()
		return c.name

	def full_profile(self, **extra):
		return {
			"full_name": "_Test Reg Patient",
			"gender": "Female",
			"date_of_birth": "1990-05-01",
			"city": self.city,
			"district": self.district,
			**extra,
		}

	# -- tests -----------------------------------------------------------------
	def test_new_patient_creates_one_customer_and_website_user(self):
		id_no, mobile = self.new_id(1), "0598100001"
		self.assertEqual(reg.check_id(id_no, mobile)["status"], "new")
		res = reg.register(id_no, mobile, "482915", self.full_profile())

		self.assertEqual(res["matched_by"], "New Customer")
		self.assertEqual(res["missing"], [])
		self.assertEqual(len(reg.customers_by_id(id_no)), 1)
		link = frappe.get_doc(LINK, {"id_no": id_no})
		self.assertEqual(link.customer, res["customer"])
		self.assertEqual(frappe.db.get_value("User", link.user, "user_type"), "Website User")
		self.assertEqual(reg.check_id(id_no, mobile)["status"], "registered")

		with self.assertRaises(reg.AlreadyRegistered):
			reg.register(id_no, mobile, "482915", self.full_profile())
		self.assertEqual(len(reg.customers_by_id(id_no)), 1, "no duplicate Customer")

	def test_new_patient_must_complete_required_fields(self):
		id_no = self.new_id(2)
		with self.assertRaises(frappe.ValidationError):
			reg.register(id_no, "0598100002", "482915", {"full_name": "Only Name"})
		self.assertFalse(reg.customers_by_id(id_no))

	def test_existing_customer_is_reused_and_dob_checked(self):
		id_no, mobile = self.new_id(3), "0598100003"
		existing = self.customer(mobile, id_no=f" {id_no} ", dob="1985-02-03")  # messy stored ID
		self.assertEqual(reg.check_id(id_no, mobile), {"status": "existing", "needs_dob": True})

		with self.assertRaises(reg.DetailsMismatch):
			reg.register(id_no, mobile, "482915", {"date_of_birth": "1985-02-04"})
		res = reg.register(id_no, mobile, "482915", {"date_of_birth": "1985-02-03"})
		self.assertEqual(res["customer"], existing)
		self.assertEqual(res["matched_by"], "ID")
		self.assertEqual(len(reg.customers_by_id(id_no)), 1)
		# missing fields are reported (pre-fill + completion happens after login)
		self.assertIn("city", res["missing"])
		profile = reg.get_profile(existing)
		self.assertEqual(str(profile["values"].date_of_birth), "1985-02-03")
		self.assertNotIn("date_of_birth", profile["editable"])

	def test_existing_id_with_other_mobile_is_refused(self):
		id_no = self.new_id(4)
		self.customer("0598100004", id_no=id_no)
		with self.assertRaises(reg.ContactReception):
			reg.check_id(id_no, "0598100099")
		with self.assertRaises(reg.ContactReception):
			reg.register(id_no, "0598100099", "482915", self.full_profile())
		self.assertFalse(frappe.db.exists(LINK, {"id_no": id_no}))

	def test_duplicate_customers_pick_latest_visit_and_flag(self):
		id_no, mobile = self.new_id(5), "0598100005"
		old = self.customer(mobile, id_no=id_no, name="_Test Dup Old")
		recent = self.customer(mobile, id_no=id_no, name="_Test Dup Recent")
		frappe.db.sql(
			"""INSERT INTO `tabClient Appointment CT` (name, client, appointment_date, status, creation, modified)
			VALUES (%s, %s, %s, 'Attended', NOW(), NOW())""",
			(f"_TEST-CP-{id_no}", recent, add_days(nowdate(), -3)),
		)
		frappe.db.commit()
		res = reg.register(id_no, mobile, "482915", {})
		self.assertEqual(res["customer"], recent)
		link = frappe.get_doc(LINK, {"id_no": id_no})
		self.assertTrue(link.needs_review)
		self.assertIn(old, link.review_note)

	def test_legacy_file_without_id_matched_by_mobile_and_dob(self):
		id_no, mobile = self.new_id(6), "0598100006"
		legacy = self.customer(mobile, id_no=None, dob="1979-09-09")
		res = reg.register(id_no, mobile, "482915", self.full_profile(date_of_birth="1979-09-09"))
		self.assertEqual(res["customer"], legacy)
		self.assertEqual(res["matched_by"], "Mobile + Date of Birth")
		self.assertEqual(frappe.db.get_value("Customer", legacy, "id_no"), id_no)
		self.assertTrue(frappe.db.get_value(LINK, {"id_no": id_no}, "needs_review"))

	def test_login_and_lockout(self):
		id_no, mobile = self.new_id(7), "0598100007"
		reg.register(id_no, mobile, "482915", self.full_profile())
		reg.login(id_no, "+966 59 810 0007", "482915")  # any mobile spelling works
		with self.assertRaises(reg.InvalidLogin):
			reg.login(id_no, mobile, "111222")
		with self.assertRaises(reg.InvalidLogin):
			reg.login(id_no, "0598100070", "482915")  # right PIN, wrong mobile
		for _ in range(reg.MAX_FAILURES):
			try:
				reg.login(id_no, mobile, "000001")
			except reg.InvalidLogin:
				pass
		with self.assertRaises(reg.InvalidLogin):
			reg.login(id_no, mobile, "482915")  # locked even with the right PIN

	def test_input_rules(self):
		mobile = "0598100008"
		with self.assertRaises(frappe.ValidationError):
			reg.check_id("1234567890", mobile)  # bad checksum
		id_no = self.new_id(8)
		for weak in ("111111", "123456", "654321", "12345", "abcdef"):
			with self.assertRaises(frappe.ValidationError):
				reg.register(id_no, mobile, weak, self.full_profile())

	def test_standard_login_blocked_for_portal_users(self):
		id_no = self.new_id(9)
		reg.register(id_no, "0598100009", "482915", self.full_profile())
		user = frappe.db.get_value(LINK, {"id_no": id_no}, "user")
		frappe.flags.clinic_portal_login = False
		frappe.set_user("Guest")
		try:
			with self.assertRaises(frappe.AuthenticationError):
				reg.block_standard_login(frappe._dict(user=user))
		finally:
			frappe.set_user("Administrator")
