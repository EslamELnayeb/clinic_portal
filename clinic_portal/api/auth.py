"""Patient registration / login: National ID or Iqama + mobile + password. No SMS.

Staff accounts are never reachable through these endpoints (see registration.block_standard_login
and registration.create_website_user)."""

from __future__ import annotations

import frappe
from frappe.rate_limiter import rate_limit

from clinic_portal import registration
from clinic_portal.install import PATIENT_ROLE


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=30, seconds=10 * 60)
def check_id(id_no: str, mobile: str):
	"""Step 1 (ID-first): {"status": "registered" | "existing" | "new", "needs_dob": bool}."""
	return registration.check_id(id_no, mobile)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=10 * 60)
def register(
	id_no: str,
	mobile: str,
	password: str | None = None,
	pin: str | None = None,
	full_name: str | None = None,
	gender: str | None = None,
	date_of_birth: str | None = None,
	city: str | None = None,
	district: str | None = None,
	email: str | None = None,
):
	"""Step 2: reuse or create the Customer, create the Website User, sign in."""
	data = {
		"full_name": full_name,
		"gender": gender,
		"date_of_birth": date_of_birth,
		"city": city,
		"district": district,
		"email": email,
	}
	result = registration.register(id_no, mobile, password or pin, data)
	return {**session_info(), "missing": result["missing"], "csrf_token": _new_csrf()}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=10 * 60)
def login(id_no: str, mobile: str, password: str | None = None, pin: str | None = None):
	# `pin` kept for accounts/clients from the first release (6-digit PIN = their password).
	registration.login(id_no, mobile, password or pin)
	return {**session_info(), "csrf_token": _new_csrf()}


def _new_csrf():
	"""CSRF token of the session just created, so the SPA continues without a full page reload.
	Only readable by same-origin script (no CORS on this endpoint), like the token in the HTML shell."""
	return frappe.sessions.get_csrf_token() if getattr(frappe.local, "session_obj", None) else None


@frappe.whitelist(allow_guest=True, methods=["GET"])
def session_info():
	user = frappe.session.user
	if user == "Guest":
		return {"user": None}
	roles = set(frappe.get_roles(user))
	info = {
		"user": user,
		"full_name": frappe.utils.get_fullname(user),
		"is_patient": PATIENT_ROLE in roles,
		"is_doctor": bool(
			"Doctor" in roles and frappe.db.exists("Doctor", {"user_id": user, "disabled": 0})
		),
		"patients": [],
		"profile_missing": [],
	}
	if info["is_patient"]:
		info["patients"] = frappe.get_all(
			"Portal Patient Link", filters={"user": user}, fields=["customer", "customer_name"]
		)
		if info["patients"]:
			info["profile_missing"] = registration.missing_profile_fields(info["patients"][0].customer)
	return info
