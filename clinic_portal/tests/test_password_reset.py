"""Patient password reset (password_reset.py). Nothing is committed: the test account is inserted with
db_insert and rolled back, emails and jobs are captured, and update_password is mocked (Frappe's session
clean-up commits by itself)."""

from unittest.mock import patch

import frappe

from clinic_portal import password_reset as pr
from clinic_portal.install import PATIENT_ROLE
from clinic_portal.tests import FrappeTestCase
from clinic_portal.utils.national_id import is_valid_saudi_id

USER = "_test-pwreset@example.invalid"
CUSTOMER = "_TEST-PWRESET"
EMAIL = "patient.test@example.com"
STRONG = "Clinic-Test-Pass-2026"


def _free_id():
	n = 1000000000
	while not is_valid_saudi_id(str(n)) or frappe.db.exists("Portal Patient Link", {"id_no": str(n)}):
		n += 1
	frappe.cache().delete_value(f"clinic_portal:rl:pw_reset:{n}")  # no per-ID limit left over from other runs
	return str(n)


class TestPasswordReset(FrappeTestCase):
	def setUp(self):
		self.id_no = _free_id()
		frappe.get_doc({"doctype": "Customer", "name": CUSTOMER, "customer_name": "Test Reset", "email": EMAIL}).db_insert()
		frappe.get_doc({"doctype": "User", "name": USER, "email": USER, "first_name": "Test", "enabled": 1,
		                "user_type": "Website User"}).db_insert()
		frappe.get_doc({"doctype": "Has Role", "name": frappe.generate_hash(length=10), "parent": USER, "parenttype": "User",
		                "parentfield": "roles", "role": PATIENT_ROLE}).db_insert()
		frappe.get_doc({"doctype": "Portal Patient Link", "name": frappe.generate_hash(length=10), "id_no": self.id_no,
		                "user": USER, "customer": CUSTOMER, "mobile_no": "0551234567"}).db_insert()
		frappe.cache().hdel("roles", USER)

	def tearDown(self):
		frappe.db.rollback()
		cache = frappe.cache()
		digest = cache.get_value(pr._user_key(USER), expires=True)
		if digest:
			cache.delete_value(pr._token_key(digest))
		cache.delete_value([pr._user_key(USER), f"clinic_portal:rl:pw_reset:{self.id_no}"])

	def _send(self, email=EMAIL, lang="ar"):
		with patch("frappe.sendmail") as sendmail:
			pr.send_reset_email(self.id_no, email, lang)
		return sendmail

	def _token(self):
		sendmail = self._send()
		message = sendmail.call_args.kwargs["message"]
		return message.split("reset-password?token=")[1].split('"')[0]

	# request ------------------------------------------------------------------------------
	def test_request_rejects_bad_format_only(self):
		with patch("frappe.enqueue"):
			self.assertRaises(frappe.ValidationError, pr.request, "1234567890", EMAIL)
			self.assertRaises(frappe.ValidationError, pr.request, self.id_no, "not-an-email")

	def test_request_hands_off_to_job_whatever_the_account(self):
		with patch("frappe.enqueue") as enqueue:
			self.assertIsNone(pr.request(self.id_no, " Patient.Test@Example.com ", "en"))
			self.assertIsNone(pr.request(_free_id(), EMAIL))  # same for an ID nobody has
		self.assertEqual(enqueue.call_count, 2)
		# not enqueue_after_commit: the request writes nothing, so Frappe 13 never commits and would drop the job
		self.assertFalse(enqueue.call_args_list[0].kwargs.get("enqueue_after_commit"))
		self.assertEqual(enqueue.call_args_list[0].kwargs["email"], EMAIL)
		self.assertEqual(enqueue.call_args_list[0].kwargs["lang"], "en")

	def test_per_id_limit_is_silent(self):
		with patch("frappe.enqueue") as enqueue:
			for _ in range(pr.PER_ID_LIMIT[0] + 2):
				pr.request(self.id_no, EMAIL)  # never raises
		self.assertEqual(enqueue.call_count, pr.PER_ID_LIMIT[0])
		self.assertNotIn("exc_type", frappe.local.response)  # the reply must look like any other

	# email --------------------------------------------------------------------------------
	def test_email_only_to_the_address_on_file(self):
		self.assertFalse(self._send(email="someone.else@example.com").called)
		sendmail = self._send(email=EMAIL)
		self.assertEqual(sendmail.call_count, 1)
		self.assertEqual(sendmail.call_args.kwargs["recipients"], [EMAIL])
		base = frappe.db.get_single_value("Website and Mobile Settings", "website_url").rstrip("/")
		self.assertIn(f"{base}/portal/reset-password?token=", sendmail.call_args.kwargs["message"])
		self.assertNotIn(self.id_no, sendmail.call_args.kwargs["message"])

	def test_no_email_for_unknown_id_disabled_user_or_empty_email(self):
		with patch("frappe.sendmail") as sendmail:
			pr.send_reset_email(_free_id(), EMAIL, "ar")
			frappe.db.set_value("Customer", CUSTOMER, "email", None)
			pr.send_reset_email(self.id_no, EMAIL, "ar")
			frappe.db.set_value("Customer", CUSTOMER, "email", EMAIL)
			frappe.db.set_value("User", USER, "enabled", 0)
			pr.send_reset_email(self.id_no, EMAIL, "ar")
		self.assertFalse(sendmail.called)

	# token --------------------------------------------------------------------------------
	def test_token_is_hashed_time_limited_and_replaced(self):
		first = self._token()
		self.assertEqual(pr.peek(first), USER)
		key = frappe.cache().make_key(pr._token_key(pr._digest(first)))
		self.assertTrue(0 < frappe.cache().ttl(key) <= pr.TOKEN_TTL)
		self.assertIsNone(frappe.cache().get(frappe.cache().make_key(pr._token_key(first))))  # not stored in clear
		second = self._token()
		self.assertIsNone(pr.peek(first))  # one live link per account
		self.assertEqual(pr.peek(second), USER)

	# reset --------------------------------------------------------------------------------
	def test_reset_sets_password_once(self):
		token = self._token()
		with patch.object(pr, "update_password") as update:
			pr.reset(token, STRONG)
		update.assert_called_once_with(USER, STRONG, logout_all_sessions=True)
		self.assertIsNone(pr.peek(token))
		with patch.object(pr, "update_password") as update:
			self.assertRaises(pr.InvalidResetLink, pr.reset, token, STRONG)  # used link
		self.assertFalse(update.called)

	def test_weak_password_keeps_the_link(self):
		token = self._token()
		with patch.object(pr, "update_password") as update:
			self.assertRaises(frappe.ValidationError, pr.reset, token, "123456")
			self.assertRaises(frappe.ValidationError, pr.reset, token, self.id_no)
		self.assertFalse(update.called)
		self.assertEqual(pr.peek(token), USER)

	def test_expired_or_unknown_link_rejected(self):
		token = self._token()
		frappe.cache().delete_value(pr._token_key(pr._digest(token)))  # what the 30-minute expiry does
		with patch.object(pr, "update_password") as update:
			self.assertRaises(pr.InvalidResetLink, pr.reset, token, STRONG)
			self.assertRaises(pr.InvalidResetLink, pr.reset, "made-up-token", STRONG)
			self.assertRaises(pr.InvalidResetLink, pr.reset, "", STRONG)
		self.assertFalse(update.called)
