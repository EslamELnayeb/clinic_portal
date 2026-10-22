"""Employee portal: sign in to the ERPNext Desk from the clinic website.

This is NOT a separate authentication system. It drives Frappe's own `LoginManager` step by step
(the same calls `/api/method/login` makes) and adds one gate between "password verified" and
"session created": the account must be an enabled **System User**.

    authenticate()        Frappe: password check, enabled check, lock-out trackers, Authentication Log
    ── System User? ──    ours: otherwise refuse (no session is ever created for that account)
    reset / 2FA           Frappe: forced password reset and two-factor are honoured, not bypassed
    post_login()          Frappe: on_login hooks, IP / hour restrictions, the normal `sid` session

The result is the standard Frappe session cookie, so ERPNext logout, session expiry, "deny multiple
sessions" and every role/permission keep working exactly as for /login. Passwords are never stored,
logged or returned; failures reach the browser only as a short error code.
"""

from __future__ import annotations

import frappe
from frappe.core.doctype.activity_log.activity_log import add_authentication_log
from frappe.sessions import delete_session
from frappe.twofactor import should_run_2fa

DESK = "/app"


IP_LIMIT = (10, 5 * 60)  # attempts per visitor IP per 5 minutes
USER_LIMIT = (8, 15 * 60)  # attempts per account per 15 minutes (brute force on one account)


def _refuse(code: str, status: int = 401) -> dict:
	"""A normal JSON reply with an HTTP error status: no exception, so no traceback is ever sent
	(this site allows error tracebacks in API responses). Frappe may already have queued technical
	messages ("User disabled or missing", lock-out seconds, IP address): the page shows only our
	wording, so they are dropped."""
	frappe.local.message_log = []
	frappe.local.response["http_status_code"] = status
	return {"error": code}


def _client_ip() -> str:
	# Behind Cloudflare, request_ip is the edge server shared by many visitors; the visitor's own
	# address is in CF-Connecting-IP. (Only used for this endpoint's throttle.)
	return (frappe.get_request_header("CF-Connecting-IP") or frappe.local.request_ip or "").strip()


def _over_limit(kind: str, key: str, limit: tuple[int, int]) -> bool:
	cache_key = frappe.cache().make_key(f"clinic_portal:staff_login:{kind}:{key.lower()}")  # per-site key
	count = frappe.cache().incr(cache_key)
	if count == 1:
		frappe.cache().expire(cache_key, limit[1])
	return count > limit[0]


@frappe.whitelist(allow_guest=True, methods=["POST"])
def login(usr: str | None = None, pwd: str | None = None):
	# Keep the password out of anything that may later be logged or echoed (error snapshots, etc.).
	frappe.form_dict.pop("pwd", None)
	usr = (usr or "").strip()
	if not usr or not pwd:
		return _refuse("missing", 400)
	if _over_limit("ip", _client_ip(), IP_LIMIT) or _over_limit("user", usr[:140], USER_LIMIT):
		return _refuse("rate", 429)
	# Frappe 13 has no "disable_user_pass_login" setting (password login is always on there)
	if frappe.get_meta("System Settings").has_field("disable_user_pass_login") and frappe.get_system_settings(
		"disable_user_pass_login"
	):
		return _refuse("password_login_disabled", 403)

	manager = frappe.local.login_manager
	frappe.clear_cache(user=usr)
	try:
		manager.authenticate(user=usr, pwd=pwd)
	except frappe.SecurityException:
		return _refuse("locked", 429)
	except frappe.AuthenticationError:
		# Frappe checks the password before `enabled`, so "disabled" is only revealed to someone
		# who already knows the password.
		disabled = frappe.local.response.get("message") == "User disabled or missing"
		return _refuse("disabled" if disabled else "invalid")

	user = manager.user
	user_type = frappe.db.get_value("User", user, "user_type")
	if user_type != "System User":
		add_authentication_log("Employee portal: not a System User", user, status="Failed")
		frappe.db.commit()
		return _refuse("not_staff", 403)

	if manager.force_user_to_reset_password():
		# Same behaviour as /login: Frappe issues a one-time reset link, no session yet.
		doc = frappe.get_doc("User", user)
		reset = getattr(doc, "_reset_password", None) or doc.reset_password  # Frappe 13: reset_password
		return {"redirect": reset(send_email=False, password_expired=True), "reset": True}

	if should_run_2fa(user):
		# The OTP step lives in Frappe's own /login page; never skip it.
		return {"redirect": "/login?redirect-to=" + DESK, "two_factor": True}

	# A patient who was signed in on this browser must not keep that session next to the staff one.
	if frappe.session.user not in ("Guest", user) and frappe.session.sid:
		delete_session(frappe.session.sid, reason="Switched to employee portal")

	try:
		manager.post_login()  # on_login hooks, IP / working-hour limits, standard `sid` session
	except frappe.AuthenticationError:
		return _refuse("not_allowed_now", 403)

	home = frappe.local.response.get("home_page") or DESK
	return {"redirect": home if home.startswith("/app") else DESK}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def session_status():
	"""Who is signed in on this browser (for the login page's "continue" state). No secrets."""
	user = frappe.session.user
	if user == "Guest":
		return {"signed_in": False}
	info = frappe.db.get_value("User", user, ["full_name", "user_type", "enabled"], as_dict=True) or {}
	return {
		"signed_in": True,
		"is_staff": info.get("user_type") == "System User" and bool(info.get("enabled")),
		"full_name": info.get("full_name") or user,
	}
