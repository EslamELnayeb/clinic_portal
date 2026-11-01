"""Patient password reset by email (portal: /portal/forgot-password → email → /portal/reset-password).

Why not Frappe's own reset: patient Users have a made-up address (registration.create_website_user), and
Frappe 13 keeps User.reset_password_key in plain text with no expiry. Here:

- The patient gives their National ID / Iqama + email. The link goes only to the email already on their
  Customer file, and only when the typed email matches it. The typed email is never stored or used.
- The request reply is the same whatever happens, and the lookup + email run in a background job, so
  neither the answer nor its timing tells whether an account exists.
- Token: 32 random bytes; only its SHA-256 is kept, in redis, for 30 minutes. One live token per account
  (a new request replaces the old one); deleted atomically when used.
- The new password goes through registration.validate_password and Frappe's update_password (normal hash),
  which also signs the account out everywhere. The patient then signs in on /portal/login as usual.
"""

import hashlib
import secrets

import frappe
from frappe import _
from frappe.utils import cstr, nowdate, validate_email_address
from frappe.utils.password import update_password

from clinic_portal import cms
from clinic_portal.install import PATIENT_ROLE
from clinic_portal.registration import LINK, clear_failures, validate_password
from clinic_portal.utils.national_id import is_valid_saudi_id, normalize_id
from clinic_portal.utils.throttle import throttle

TOKEN_TTL = 30 * 60
PER_ID_LIMIT = (3, 60 * 60)  # reset emails per ID per hour (beyond it requests are silently dropped)
TEMPLATE = "clinic_portal/templates/emails/patient_password_reset.html"


class InvalidResetLink(frappe.ValidationError):
	pass


# ---------------------------------------------------------------------------------------------
# Request
# ---------------------------------------------------------------------------------------------
def request(id_no, email, lang=None):
	"""Validate the format only, then hand off to the background job. Never says whether anything matched."""
	id_no = normalize_id(id_no)
	if not is_valid_saudi_id(id_no):
		frappe.throw(_("Enter a valid National ID or Iqama number."))
	email = cstr(email).strip().lower()
	if not validate_email_address(email):
		frappe.throw(_("Enter a valid email address."))
	try:
		throttle("pw_reset", id_no, *PER_ID_LIMIT)
	except frappe.RateLimitExceededError:
		# Silently, and leave no trace in the reply: Frappe 13's msgprint also sets response["exc_type"].
		frappe.local.message_log = []
		frappe.local.response.pop("exc_type", None)
		return
	# Enqueued straight away: this request writes nothing to the database, and Frappe 13 only commits (and so
	# only releases enqueue_after_commit jobs) when a request has written something.
	frappe.enqueue(
		"clinic_portal.password_reset.send_reset_email", queue="short",
		id_no=id_no, email=email, lang="en" if lang == "en" else "ar",
	)


def send_reset_email(id_no, email, lang="ar"):
	"""Background job. Sends nothing (and logs nothing identifying) unless ID + email match a patient account."""
	link = frappe.db.get_value(LINK, {"id_no": id_no}, ["user", "customer"], as_dict=True)
	if not link or not _is_patient_user(link.user):
		return
	on_file = cstr(frappe.db.get_value("Customer", link.customer, "email")).strip().lower()
	if not on_file or on_file != email:
		return
	token = _new_token(link.user)
	site = cms.get_content("web", lang)["site"]
	base = site["url"]
	context = {
		"lang": lang,
		"clinic_name_ar": site["name_ar"],
		"clinic_name_en": site["name_en"],
		"logo": f"{base}{site['logo']}" if (site.get("logo") or "").startswith("/") else site.get("logo"),
		"reset_url": f"{base}/portal/reset-password?token={token}",
		"minutes": TOKEN_TTL // 60,
	}
	subject = (
		f"Reset your password — {site['name_en']}" if lang == "en" else f"إعادة تعيين كلمة المرور — {site['name_ar']}"
	)
	frappe.sendmail(
		recipients=[on_file], subject=subject, message=frappe.render_template(TEMPLATE, context),
		delayed=True, retry=3,
	)


def _is_patient_user(user):
	row = frappe.db.get_value("User", user, ["enabled", "user_type"], as_dict=True)
	return bool(row and row.enabled and row.user_type == "Website User" and PATIENT_ROLE in frappe.get_roles(user))


# ---------------------------------------------------------------------------------------------
# Token (redis, hashed, single use)
# ---------------------------------------------------------------------------------------------
def _digest(token):
	return hashlib.sha256(cstr(token).encode()).hexdigest()


def _token_key(digest):
	return f"clinic_portal:pwreset:{digest}"


def _user_key(user):
	return f"clinic_portal:pwreset_user:{user}"


def _new_token(user):
	cache = frappe.cache()
	previous = cache.get_value(_user_key(user), expires=True)  # expires: never the per-request copy
	if previous:
		cache.delete_value(_token_key(previous))  # one live link per account
	token = secrets.token_urlsafe(32)
	digest = _digest(token)
	cache.set_value(_token_key(digest), user, expires_in_sec=TOKEN_TTL)
	cache.set_value(_user_key(user), digest, expires_in_sec=TOKEN_TTL)
	return token


def peek(token):
	"""User the token belongs to, or None (unknown, expired or already used). Does not consume it."""
	if not token or len(cstr(token)) > 100:
		return None
	return frappe.cache().get_value(_token_key(_digest(token)), expires=True)


def _consume(token, user):
	"""Atomic: of two simultaneous uses, only the one that deletes the key wins."""
	cache = frappe.cache()
	key = _token_key(_digest(token))
	deleted = cache.delete(cache.make_key(key))
	if deleted != 1:
		return False
	if cache.get_value(_user_key(user), expires=True) == _digest(token):
		cache.delete_value(_user_key(user))
	return True


# ---------------------------------------------------------------------------------------------
# Reset
# ---------------------------------------------------------------------------------------------
def reset(token, new_password):
	user = peek(token)
	link = user and frappe.db.get_value(LINK, {"user": user}, ["id_no", "mobile_no", "customer"], as_dict=True)
	if not link or not _is_patient_user(user):
		raise_invalid()
	# Checked before the token is used, so a rejected password does not cost the patient their link.
	new_password = validate_password(new_password, link.id_no, link.mobile_no or "")
	if not _consume(token, user):
		raise_invalid()
	update_password(user, new_password, logout_all_sessions=True)  # Frappe hash; signs out every device
	clear_failures(link.id_no)  # a lock-out from forgotten-password attempts must not block the new one
	frappe.db.set_value("User", user, "last_password_reset_date", nowdate(), update_modified=False)
	frappe.get_doc("Customer", link.customer).add_comment(
		"Info", _("Portal password reset by the patient through the email link.")
	)


def raise_invalid():
	frappe.throw(_("This link is invalid or has expired. Request a new one."), InvalidResetLink)
