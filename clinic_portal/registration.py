"""ID-first patient registration and National ID + mobile + password login (no SMS).

Rules (see README "Registration"):
- One portal account (Website User) per National ID / Iqama, enforced by a unique key on
  Portal Patient Link.id_no and serialised per ID with a MariaDB named lock.
- An existing Customer is reused whenever the ID (or, for legacy files without a valid ID, the
  mobile + date of birth / name) matches; a new Customer is created only after that lookup.
- Existing data is never revealed before the caller proved ID + mobile (+ date of birth if on file).
"""

from __future__ import annotations

import hashlib
import re
from contextlib import contextmanager

import frappe
from frappe import _
from frappe.utils import cint, cstr, date_diff, getdate, nowdate, validate_email_address
from frappe.utils.password import check_password, update_password

from clinic_portal.clinic_portal.doctype.clinic_portal_settings.clinic_portal_settings import get_settings
from clinic_portal.install import PATIENT_ROLE
from clinic_portal.utils.national_id import is_valid_saudi_id, normalize_id
from clinic_portal.utils.phone import mobile_variants, normalize_mobile
from clinic_portal.utils.throttle import throttle

LINK = "Portal Patient Link"
GENDERS = ("Male", "Female")
MIN_PASSWORD_LENGTH = 6
COMMON_PASSWORDS = {"password", "passw0rd", "qwerty", "qwerty123", "abc123", "abcdef", "12345678", "11223344"}
MAX_FAILURES = 5
LOCK_SECONDS = 15 * 60

# Customer fields a patient may fill in (only while empty — filled values are owned by reception).
PROFILE_FIELDS = ("customer_name", "gender", "date_of_birth", "city", "district", "email", "english_name")
REQUIRED_PROFILE_FIELDS = ("customer_name", "gender", "date_of_birth", "city", "district")


class RegistrationClosed(frappe.ValidationError):
	pass


class AlreadyRegistered(frappe.ValidationError):
	http_status_code = 409


class ContactReception(frappe.ValidationError):
	http_status_code = 409


class DetailsMismatch(frappe.ValidationError):
	pass


class InvalidLogin(frappe.AuthenticationError):
	pass


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------


def clean_id_and_mobile(id_no, mobile) -> tuple[str, str]:
	id_no = normalize_id(id_no)
	if not is_valid_saudi_id(id_no):
		frappe.throw(_("Enter a valid National ID or Iqama number (10 digits)."))
	mobile = normalize_mobile(mobile)
	if not mobile:
		frappe.throw(_("Enter a valid Saudi mobile number (05XXXXXXXX)."))
	return id_no, mobile


def validate_password(password, id_no: str = "", mobile: str = "") -> str:
	"""Patient password: at least 6 characters, not trivially guessable, not the ID or mobile."""
	password = cstr(password)
	if len(password) < MIN_PASSWORD_LENGTH or len(password) > 64:
		frappe.throw(_("The password must be at least {0} characters.").format(MIN_PASSWORD_LENGTH))
	digits = normalize_id(password)
	weak = (
		len(set(password)) == 1
		or password in "0123456789" or password in "9876543210"
		or password.lower() in COMMON_PASSWORDS
		or (digits and digits in (id_no, mobile, mobile[1:]))
	)
	if weak:
		frappe.throw(_("This password is too easy to guess. Choose a stronger one."))
	return password


def _clean_profile(data: dict, require_all: bool) -> dict:
	out = {}
	name = re.sub(r"\s+", " ", cstr(data.get("full_name") or data.get("customer_name"))).strip()[:140]
	if name:
		if len(name) < 3 or re.search(r"[0-9<>{}]", name):
			frappe.throw(_("Enter your full name."))
		out["customer_name"] = name
	if data.get("gender"):
		if data["gender"] not in GENDERS:
			frappe.throw(_("Choose a gender."))
		out["gender"] = data["gender"]
	if data.get("date_of_birth"):
		dob = getdate(data["date_of_birth"])
		if dob > getdate(nowdate()) or date_diff(nowdate(), dob) > 120 * 366:
			frappe.throw(_("Enter a valid date of birth."))
		out["date_of_birth"] = dob
	for field, doctype in (("city", "City"), ("district", "District")):
		if data.get(field):
			if not frappe.db.exists(doctype, data[field]):
				frappe.throw(_("Choose a {0} from the list.").format(_(doctype)))
			out[field] = data[field]
	if data.get("email"):
		email = cstr(data["email"]).strip().lower()
		if not validate_email_address(email):
			frappe.throw(_("Enter a valid email address."))
		out["email"] = email
	if data.get("english_name"):
		out["english_name"] = cstr(data["english_name"]).strip()[:140]

	if require_all:
		missing = [f for f in REQUIRED_PROFILE_FIELDS if not out.get(f)]
		if missing:
			frappe.throw(_("Please complete: {0}").format(", ".join(_(label(f)) for f in missing)))
	return out


def label(fieldname: str) -> str:
	return frappe.get_meta("Customer").get_label(fieldname) or fieldname


# ---------------------------------------------------------------------------
# Locking and throttling
# ---------------------------------------------------------------------------


@contextmanager
def id_lock(id_no: str, timeout: int = 10):
	"""Serialise registrations of one ID across all web workers (MariaDB named lock).

	Commit after acquiring so our reads see rows committed by whoever held the lock before us,
	and commit before releasing so the next holder sees ours.
	"""
	name = "cpreg:" + hashlib.sha1(f"{frappe.local.site}:{id_no}".encode()).hexdigest()[:40]
	if cint(frappe.db.sql("SELECT GET_LOCK(%s, %s)", (name, timeout))[0][0]) != 1:
		frappe.throw(_("The system is busy. Please try again."))
	try:
		frappe.db.commit()
		yield
		frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		raise
	finally:
		frappe.db.sql("SELECT RELEASE_LOCK(%s)", name)


def _fail_key(id_no: str) -> str:
	return f"clinic_portal:auth_fail:{id_no}"


def assert_not_locked(id_no: str):
	if cint(frappe.cache().get_value(_fail_key(id_no))) >= MAX_FAILURES:
		frappe.throw(_("Too many attempts. Please try again in 15 minutes or contact reception."), InvalidLogin)


def record_failure(id_no: str):
	count = cint(frappe.cache().get_value(_fail_key(id_no))) + 1
	frappe.cache().set_value(_fail_key(id_no), count, expires_in_sec=LOCK_SECONDS)


def clear_failures(id_no: str):
	frappe.cache().delete_value(_fail_key(id_no))


# ---------------------------------------------------------------------------
# Customer lookup
# ---------------------------------------------------------------------------

_CUSTOMER_COLS = "name, customer_name, cell_phone, date_of_birth, id_no, creation"


def customers_by_id(id_no: str) -> list[dict]:
	# Stored IDs may carry spaces/dashes; compare on the normalized form.
	return frappe.db.sql(
		f"""SELECT {_CUSTOMER_COLS} FROM `tabCustomer`
		WHERE disabled=0 AND REPLACE(REPLACE(TRIM(id_no), ' ', ''), '-', '') = %s""",
		id_no,
		as_dict=True,
	)


def customers_by_mobile(mobile: str) -> list[dict]:
	return frappe.db.sql(
		f"""SELECT {_CUSTOMER_COLS} FROM `tabCustomer`
		WHERE disabled=0 AND TRIM(cell_phone) IN %s""",
		(tuple(mobile_variants(mobile)),),
		as_dict=True,
	)


def _same_mobile(customer, mobile: str) -> bool:
	return normalize_mobile(customer.cell_phone) == mobile


def _latest_first(customers: list[dict]) -> list[dict]:
	"""Most recently visited first (then newest file) — used to break ties between duplicates."""
	if len(customers) < 2:
		return customers
	last = dict(
		frappe.db.sql(
			"""SELECT client, MAX(appointment_date) FROM `tabClient Appointment CT`
			WHERE client IN %s GROUP BY client""",
			(tuple(c.name for c in customers),),
		)
	)
	return sorted(customers, key=lambda c: (str(last.get(c.name) or ""), str(c.creation)), reverse=True)


def _norm_name(value) -> str:
	s = re.sub(r"[ً-ْـ]", "", cstr(value))  # harakat, tatweel
	s = s.translate(str.maketrans("أإآىة", "ااايه"))
	return re.sub(r"\s+", " ", s).strip().lower()


def missing_profile_fields(customer: str) -> list[str]:
	values = frappe.db.get_value("Customer", customer, list(REQUIRED_PROFILE_FIELDS), as_dict=True) or {}
	return [f for f in REQUIRED_PROFILE_FIELDS if not values.get(f)]


# ---------------------------------------------------------------------------
# Step 1: ID-first check
# ---------------------------------------------------------------------------


def check_id(id_no, mobile) -> dict:
	"""Tell the UI which form to show. Reveals no personal data."""
	id_no, mobile = clean_id_and_mobile(id_no, mobile)
	if frappe.db.exists(LINK, {"id_no": id_no}):
		return {"status": "registered"}

	matches = customers_by_id(id_no)
	if matches:
		same = [c for c in matches if _same_mobile(c, mobile)]
		if not same:
			frappe.throw(_contact_reception_message(), ContactReception)
		chosen = _latest_first(same)[0]
		return {"status": "existing", "needs_dob": bool(chosen.date_of_birth)}
	return {"status": "new"}


def _contact_reception_message():
	return _(
		"We could not match these details to a patient file. Please contact reception to register your mobile number."
	)


# ---------------------------------------------------------------------------
# Step 2: register (upsert Customer, create Website User, link)
# ---------------------------------------------------------------------------


def register(id_no, mobile, password, data: dict) -> dict:
	settings = get_settings()
	if not cint(settings.enable_registration):
		frappe.throw(_("Online registration is closed. Please contact reception."), RegistrationClosed)
	id_no, mobile = clean_id_and_mobile(id_no, mobile)
	password = validate_password(password, id_no, mobile)
	assert_not_locked(id_no)

	with id_lock(id_no):
		if frappe.db.exists(LINK, {"id_no": id_no}):
			frappe.throw(_("This ID already has an account. Please sign in."), AlreadyRegistered)

		customer, matched_by, review = resolve_customer(id_no, mobile, data)
		user = create_website_user(customer["customer_name"], mobile)
		update_password(user, password, logout_all_sessions=False)
		_link_contact(user, customer["name"])
		try:
			frappe.get_doc(
				{
					"doctype": LINK,
					"id_no": id_no,
					"customer": customer["name"],
					"user": user,
					"mobile_no": mobile,
					"matched_by": matched_by,
					"needs_review": 1 if review else 0,
					"review_note": review,
				}
			).insert(ignore_permissions=True)
		except (frappe.UniqueValidationError, frappe.DuplicateEntryError):
			# Lost a race that bypassed the named lock: undo everything and send them to login.
			frappe.db.rollback()
			frappe.throw(_("This ID already has an account. Please sign in."), AlreadyRegistered)

	clear_failures(id_no)
	_login(user)
	return {"customer": customer["name"], "matched_by": matched_by, "missing": missing_profile_fields(customer["name"])}


def resolve_customer(id_no: str, mobile: str, data: dict) -> tuple[dict, str, str | None]:
	"""Return (customer, matched_by, review_note). Creates a Customer only when nothing matches."""
	# 1) ID match — the normal case for returning patients.
	by_id = customers_by_id(id_no)
	if by_id:
		same = _latest_first([c for c in by_id if _same_mobile(c, mobile)])
		if not same:
			frappe.throw(_contact_reception_message(), ContactReception)
		chosen = same[0]
		if chosen.date_of_birth:
			if not data.get("date_of_birth") or getdate(data["date_of_birth"]) != getdate(chosen.date_of_birth):
				record_failure(id_no)
				frappe.throw(
					_("These details do not match our records. Check your date of birth or contact reception."),
					DetailsMismatch,
				)
		review = None
		if len(by_id) > 1:
			review = _("ID {0} is on {1} Customer files: {2}. Linked to {3}; please merge.").format(
				id_no, len(by_id), ", ".join(c.name for c in by_id), chosen.name
			)
		return chosen, "ID", review

	# 2) Legacy file under this mobile without a (valid) ID: match on date of birth, else exact name.
	legacy = [c for c in customers_by_mobile(mobile) if not is_valid_saudi_id(normalize_id(c.id_no))]
	profile = _clean_profile(data, require_all=False)
	hits, matched_by = [], None
	if profile.get("date_of_birth"):
		hits = [c for c in legacy if c.date_of_birth and getdate(c.date_of_birth) == profile["date_of_birth"]]
		matched_by = "Mobile + Date of Birth"
	if not hits and profile.get("customer_name"):
		wanted = _norm_name(profile["customer_name"])
		hits = [c for c in legacy if not c.date_of_birth and _norm_name(c.customer_name) == wanted]
		matched_by = "Mobile + Name"
	if hits:
		chosen = _latest_first(hits)[0]
		old = cstr(chosen.id_no).strip()
		frappe.db.set_value("Customer", chosen.name, "id_no", id_no)
		frappe.get_doc("Customer", chosen.name).add_comment(
			"Info",
			_("ID {0} added by the patient portal (previous value: {1}). Verify at reception.").format(
				id_no, old or "-"
			),
		)
		note = _("Matched by {0}; ID written to the file — verify the ID card at the next visit.").format(
			matched_by
		)
		if len(hits) > 1:
			note += " " + _("Other candidates: {0}").format(", ".join(c.name for c in hits[1:]))
		return chosen, matched_by, note

	# 3) Nobody matches: new Customer (all required profile fields must be supplied).
	customer = create_customer(id_no, mobile, _clean_profile(data, require_all=True))
	review = None
	if legacy:
		review = _("Same mobile as {0} (no valid ID on those files). Check for a duplicate.").format(
			", ".join(c.name for c in legacy)
		)
	return customer, "New Customer", review


def create_customer(id_no: str, mobile: str, profile: dict) -> dict:
	settings = get_settings()
	series = (frappe.get_meta("Customer").get_field("naming_series").options or "").split("\n")
	doc = frappe.get_doc(
		{
			"doctype": "Customer",
			"naming_series": next((s for s in series if s.strip()), None),
			"customer_type": "Individual",
			"customer_group": settings.customer_group
			or frappe.db.get_single_value("Selling Settings", "customer_group"),
			"territory": settings.territory or frappe.db.get_single_value("Selling Settings", "territory"),
			"country": settings.default_country or "Saudi Arabia",
			"lead_source": settings.default_lead_source,
			"id_no": id_no,
			"cell_phone": mobile,
			"age": str(date_diff(nowdate(), profile["date_of_birth"]) // 365),
			**profile,
		}
	)
	doc.insert(ignore_permissions=True)
	doc.add_comment("Info", _("Registered through the patient portal (National ID / Iqama {0}).").format(id_no))
	return {"name": doc.name, "customer_name": doc.customer_name}


def create_website_user(full_name: str, mobile: str) -> str:
	# Opaque login name: the ID is not exposed in User names, comments or realtime rooms.
	email = f"p{frappe.generate_hash(length=12).lower()}@portal.{frappe.local.site}"
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": full_name,
			"user_type": "Website User",
			"send_welcome_email": 0,
			"enabled": 1,
			"language": "ar",
			"roles": [{"role": PATIENT_ROLE}],
		}
	)
	if not frappe.db.exists("User", {"mobile_no": mobile}):  # User.mobile_no is unique
		user.mobile_no = mobile
	user.flags.ignore_password_policy = True
	user.insert(ignore_permissions=True)
	if frappe.db.get_value("User", email, "user_type") != "Website User":
		frappe.throw(_("Portal accounts must be Website Users."))  # rolls back the whole registration
	return email


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


def login(id_no, mobile, password) -> None:
	id_no, mobile = clean_id_and_mobile(id_no, mobile)
	assert_not_locked(id_no)
	throttle("portal_login", id_no, limit=20, seconds=60 * 60)

	link = frappe.db.get_value(LINK, {"id_no": id_no}, ["name", "user", "customer", "mobile_no"], as_dict=True)
	ok = False
	if link and frappe.db.get_value("User", link.user, "enabled"):
		# The Customer's phone is the source of truth (reception may have corrected it).
		current = normalize_mobile(frappe.db.get_value("Customer", link.customer, "cell_phone")) or link.mobile_no
		if current == mobile:
			try:
				check_password(link.user, cstr(password), delete_tracker_cache=False)
				ok = True
			except frappe.AuthenticationError:
				ok = False
	if not ok:
		record_failure(id_no)
		frappe.throw(_("The ID, mobile number or password is incorrect."), InvalidLogin)

	clear_failures(id_no)
	if link.mobile_no != mobile:
		frappe.db.set_value(LINK, link.name, "mobile_no", mobile)
	_login(link.user)


def _login(user: str):
	"""Start a session for a portal patient.

	Same steps as LoginManager.post_login() except setup_boot_cache(): that rebuilds desk-only
	caches (table counts over information_schema, ~6 s on this database after any cache clear)
	which a Website User never uses. It made every first login after registration feel frozen.
	"""
	frappe.flags.clinic_portal_login = True
	lm = getattr(frappe.local, "login_manager", None)
	if not lm:  # absent outside HTTP requests (tests, console)
		return
	from frappe.auth import validate_ip_address

	lm.user = user
	lm.run_trigger("on_login")
	validate_ip_address(user)
	lm.validate_hour()
	lm.get_user_info()
	lm.make_session()
	# Not lm.set_user_info(): for Website Users it only sets these cookies plus a desk "home_page",
	# and computing that (get_default_path → workspace sidebar) costs ~4.5 s for a brand-new user.
	lm.full_name = " ".join(filter(None, [lm.info.first_name, lm.info.last_name]))
	cookies = frappe.local.cookie_manager
	cookies.init_cookies()
	cookies.set_cookie("system_user", "no")
	cookies.set_cookie("full_name", lm.full_name)
	cookies.set_cookie("user_id", user)
	cookies.set_cookie("user_image", lm.info.user_image or "")


def _link_contact(user: str, customer: str):
	"""Frappe creates a Contact for every new User; attach it to the patient's Customer."""
	contact = frappe.db.get_value("Contact", {"user": user}) or frappe.db.get_value("Contact", {"email_id": user})
	if contact and not frappe.db.exists(
		"Dynamic Link", {"parenttype": "Contact", "parent": contact, "link_doctype": "Customer", "link_name": customer}
	):
		doc = frappe.get_doc("Contact", contact)
		doc.append("links", {"link_doctype": "Customer", "link_name": customer})
		doc.flags.ignore_mandatory = True
		doc.save(ignore_permissions=True)


def block_standard_login(login_manager=None):
	"""on_login hook: portal patients may only sign in through the portal (ID + mobile + password),
	never through /login with their synthetic e-mail."""
	if frappe.flags.clinic_portal_login or not login_manager:
		return
	# Desk staff impersonating a patient (User → Impersonate) is allowed.
	if frappe.session and frappe.db.get_value("User", frappe.session.user, "user_type") == "System User":
		return
	user = login_manager.user
	if user and user != "Administrator" and frappe.db.exists(LINK, {"user": user}):
		frappe.throw(_("Please sign in from the patient portal."), frappe.AuthenticationError)


# ---------------------------------------------------------------------------
# Profile completion (after login)
# ---------------------------------------------------------------------------


def get_profile(customer: str) -> dict:
	values = frappe.db.get_value("Customer", customer, list(PROFILE_FIELDS), as_dict=True)
	return {
		"customer": customer,
		"values": values,
		"missing": [f for f in REQUIRED_PROFILE_FIELDS if not values.get(f)],
		"editable": [f for f in PROFILE_FIELDS if not values.get(f) or f == "email"],
	}


def complete_profile(customer: str, data: dict) -> dict:
	current = frappe.db.get_value("Customer", customer, list(PROFILE_FIELDS), as_dict=True)
	updates = {
		k: v
		for k, v in _clean_profile(data, require_all=False).items()
		if not current.get(k) or k == "email"  # filled clinical identity fields stay with reception
	}
	if updates:
		doc = frappe.get_doc("Customer", customer)
		doc.update(updates)
		if updates.get("date_of_birth"):
			doc.age = str(date_diff(nowdate(), updates["date_of_birth"]) // 365)
		settings = get_settings()
		if not doc.get("country"):
			doc.country = settings.default_country or "Saudi Arabia"
		if not doc.get("lead_source"):
			doc.lead_source = settings.default_lead_source
		if not doc.get("age") and doc.get("date_of_birth"):
			doc.age = str(date_diff(nowdate(), doc.date_of_birth) // 365)
		# Legacy files often miss other mandatory fields; our own values are validated above,
		# so don't let unrelated gaps block the patient.
		doc.flags.ignore_mandatory = True
		doc.save(ignore_permissions=True)
		doc.add_comment("Info", _("Profile completed by the patient via the portal: {0}").format(", ".join(updates)))
	return get_profile(customer)
