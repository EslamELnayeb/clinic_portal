"""Endpoints for doctors (existing desk users with the Doctor role and Doctor.user_id set)."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint, getdate, nowdate

from clinic.clinic.doctype.client_appointment_ct.client_appointment_ct import update_status
from clinic_portal.booking import APPOINTMENT
from clinic_portal.clinic_portal.doctype.clinic_portal_settings.clinic_portal_settings import get_settings
from clinic_portal.realtime import notify_appointment

# Status values exactly as used by the clinic desk.
DOCTOR_STATUSES = ("waiting attend", "Attended", "لم يحضر")


def _my_doctor() -> dict:
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Please sign in first."), frappe.AuthenticationError)
	if "Doctor" not in frappe.get_roles(user):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	doctor = frappe.db.get_value(
		"Doctor", {"user_id": user, "disabled": 0}, ["name", "first_name"], as_dict=True
	)
	if not doctor:
		frappe.throw(_("Your user is not linked to a Doctor record."), frappe.PermissionError)
	return doctor


@frappe.whitelist(methods=["GET"])
def my_day(date: str | None = None):
	doctor = _my_doctor()
	date = getdate(date or nowdate())
	rows = frappe.get_all(
		APPOINTMENT,
		filters={"physician": doctor.name, "appointment_date": date},
		fields=[
			"name",
			"appointment_time",
			"duration",
			"status",
			"client",
			"patient_name",
			"service",
			"service_name",
			"notes",
			"lead_source",
		],
		order_by="appointment_time asc",
	)
	missing = {r.service for r in rows if r.service and not r.service_name}
	if missing:
		names = dict(frappe.get_all("Services", filters={"name": ("in", list(missing))}, fields=["name", "service"], as_list=True))
		for r in rows:
			r.service_name = r.service_name or names.get(r.service)
	for r in rows:
		r.appointment_time = str(r.appointment_time)[:5] if r.appointment_time else None
	return {
		"doctor": doctor.name,
		"doctor_name": doctor.first_name,
		"date": str(date),
		"can_set_status": bool(cint(get_settings().doctor_can_set_status)),
		"statuses": DOCTOR_STATUSES,
		"appointments": rows,
	}


@frappe.whitelist(methods=["POST"])
def set_status(appointment: str, status: str):
	doctor = _my_doctor()
	if not cint(get_settings().doctor_can_set_status):
		frappe.throw(_("Status changes from the portal are disabled."), frappe.PermissionError)
	if status not in DOCTOR_STATUSES:
		frappe.throw(_("Invalid status"))
	if frappe.db.get_value(APPOINTMENT, appointment, "physician") != doctor.name:
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	update_status(appointment, status)
	notify_appointment(appointment)
	return {"name": appointment, "status": status}
