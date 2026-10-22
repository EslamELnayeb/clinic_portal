"""0.7: website services without Booking Items are booked as a default clinic service (navigator.py).
Sets that default to the dental consultation when it is still empty. Idempotent; changes nothing else."""

import frappe

SETTINGS = "Clinic Portal Settings"
CONSULTATION = "625ab1fb02"  # استشارة (خدمات الاسنان)


def execute():
	frappe.reload_doc("clinic_portal", "doctype", "clinic_portal_settings")
	if frappe.db.get_single_value(SETTINGS, "default_booking_service") or not frappe.db.exists("Services", CONSULTATION):
		return
	frappe.db.set_single_value(SETTINGS, "default_booking_service", CONSULTATION)
