"""Endpoints for logged-in patients. Every call is scoped to the Customers linked to the
session user through Portal Patient Link."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import getdate, nowdate

from clinic_portal import booking, catalog, registration
from clinic_portal.install import PATIENT_ROLE

APPOINTMENT_FIELDS = [
	"name",
	"client",
	"patient_name",
	"physician",
	"doctor_name",
	"appointment_date",
	"appointment_time",
	"duration",
	"service",
	"service_name",
	"status",
]


def _linked_customers() -> dict[str, str]:
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Please sign in first."), frappe.AuthenticationError)
	if PATIENT_ROLE not in frappe.get_roles(user):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	rows = frappe.get_all(
		"Portal Patient Link", filters={"user": user}, fields=["customer", "customer_name"]
	)
	if not rows:
		frappe.throw(_("No patient file is linked to this account."), frappe.PermissionError)
	return {r.customer: r.customer_name for r in rows}


def _own_customer(customer: str) -> str:
	if customer not in _linked_customers():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return customer


def _own_appointment(appointment: str) -> str:
	client = frappe.db.get_value(booking.APPOINTMENT, appointment, "client")
	if not client or client not in _linked_customers():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return appointment


def _doctor_labels(doctors) -> dict[str, dict]:
	providers = catalog.get_catalog()["providers"]
	return {d: providers[d] for d in doctors if d in providers}


@frappe.whitelist(methods=["GET"])
def get_appointments(scope: str = "upcoming", customer: str | None = None):
	customers = [_own_customer(customer)] if customer else list(_linked_customers())
	today = getdate(nowdate())
	filters = {"client": ("in", customers)}
	if scope == "past":
		or_filters = {"appointment_date": ("<", today), "status": "Cancelled"}
		order, limit = "appointment_date desc, appointment_time desc", 50
	else:
		filters.update({"appointment_date": (">=", today), "status": ("!=", "Cancelled")})
		or_filters, order, limit = None, "appointment_date asc, appointment_time asc", 100

	rows = frappe.get_all(
		booking.APPOINTMENT,
		filters=filters,
		or_filters=or_filters,
		fields=APPOINTMENT_FIELDS,
		order_by=order,
		limit=limit,
	)
	labels = _doctor_labels({r.physician for r in rows})
	for r in rows:
		label = labels.get(r.physician) or {}
		r.doctor_display_ar = label.get("name_ar") or r.doctor_name
		r.doctor_display_en = label.get("name_en") or r.doctor_name
		r.doctor_photo = label.get("photo")
		r.appointment_time = str(r.appointment_time)[:5] if r.appointment_time else None
		reason = booking.change_block_reason(r) if scope != "past" else _("Past appointment")
		r.can_change = reason is None
		r.change_block_reason = reason
	return rows


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=60 * 60)
def book(
	customer: str, doctor: str, service: str, date: str, time: str, booking_item: str | None = None,
	booking_reason: str | None = None, channel: str | None = None,
):
	_own_customer(customer)
	doc = booking.lock_and_book(
		customer, doctor, service, date, time, booked_by=frappe.session.user,
		booking_item=booking_item, booking_reason=booking_reason, channel=channel,
	)
	return {
		"name": doc.name,
		"date": str(doc.appointment_date),
		"time": str(doc.appointment_time)[:5],
		"duration": doc.duration,
	}


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def cancel(appointment: str):
	booking.cancel(_own_appointment(appointment), by_user=frappe.session.user)
	return {"name": appointment, "status": "Cancelled"}


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def reschedule(appointment: str, date: str, time: str, booking_item: str | None = None):
	booking.reschedule(_own_appointment(appointment), date, time, by_user=frappe.session.user, booking_item=booking_item)
	return {"name": appointment, "date": str(getdate(date)), "time": time}


@frappe.whitelist(methods=["GET"])
def get_profile():
	return registration.get_profile(_self_customer())


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def complete_profile(
	full_name: str | None = None,
	gender: str | None = None,
	date_of_birth: str | None = None,
	city: str | None = None,
	district: str | None = None,
	email: str | None = None,
	english_name: str | None = None,
):
	"""Fill the missing fields of the patient's own Customer (values already on file are kept)."""
	return registration.complete_profile(
		_self_customer(),
		{
			"full_name": full_name,
			"gender": gender,
			"date_of_birth": date_of_birth,
			"city": city,
			"district": district,
			"email": email,
			"english_name": english_name,
		},
	)


def _self_customer() -> str:
	return next(iter(_linked_customers()))
