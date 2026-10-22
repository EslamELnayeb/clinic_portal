"""Slot computation and race-safe booking on top of the clinic app's scheduling data.

Reuses clinic's `get_availability_data` (schedule, Ramadan schedule, existing appointments)
and never modifies the clinic app.
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, now_datetime, nowdate

from clinic.clinic.doctype.client_appointment_ct.client_appointment_ct import (
	get_availability_data,
	update_status,
)
from clinic_portal import catalog
from clinic_portal.clinic_portal.doctype.clinic_portal_settings.clinic_portal_settings import get_settings
from clinic_portal.utils.slots import fmt, free_slots, overlaps, to_minutes

APPOINTMENT = "Client Appointment CT"
# Statuses that release the slot. Everything else (Scheduled, Waiting, Attended, no-show, ...)
# occupies it — same rule as clinic's check_time_availability (status != "Cancelled").
FREE_STATUSES = ("Cancelled",)
# Only appointments still in this state may be cancelled/rescheduled by a patient.
PATIENT_MUTABLE_STATUSES = ("Scheduled",)
DAY_MINUTES = 24 * 60


class SlotTaken(frappe.ValidationError):
	http_status_code = 409


class BookingNotAllowed(frappe.ValidationError):
	pass


# ---------------------------------------------------------------------------
# Provider / service lookups (see catalog.py)
# ---------------------------------------------------------------------------


def get_bookable_provider(doctor: str) -> dict:
	provider = catalog.get_provider(doctor)
	if not provider:
		frappe.throw(_("This doctor is not available for online booking."), BookingNotAllowed)
	return provider


def assert_online_booking(provider: dict):
	"""A "Booking via WhatsApp only" doctor (Website Doctor) cannot be booked or rescheduled online."""
	if provider.get("whatsapp_only"):
		frappe.throw(_("This doctor accepts bookings via WhatsApp only."), BookingNotAllowed)


def check_service(provider: dict, service: str | None):
	# A duplicate spelling counts as its canonical record (Clinic Portal Settings → Duplicates).
	if service and service not in provider["services"] and catalog.canonical_service(service) not in provider["services"]:
		frappe.throw(_("This doctor does not offer the selected service online."), BookingNotAllowed)


# ---------------------------------------------------------------------------
# Availability
# ---------------------------------------------------------------------------


def booking_window(settings=None):
	settings = settings or get_settings()
	today = getdate(nowdate())
	return today, add_days(today, cint(settings.booking_window_days) or 30)


def _schedule(date, doctor: str, duration: int):
	"""clinic's get_availability_data throws when the doctor has no schedule or doesn't work
	that weekday; for the portal that simply means "no slots"."""
	try:
		return get_availability_data(date, doctor, duration)
	except frappe.ValidationError:
		frappe.clear_last_message()
		return None


def _time_off(date, doctor: str) -> list[tuple[int, int]]:
	# Not clinic's get_time_off(): it uses get_list (permission checked), which fails for guests.
	rows = frappe.get_all(
		"Day off Schedule",
		filters={"doctor": doctor, "date": date, "disabled": 0},
		fields=["from_time", "to_time"],
	)
	return [(to_minutes(r.from_time), to_minutes(r.to_time)) for r in rows if r.from_time and r.to_time]


def _busy_from_appointments(appointments, default_duration: int, exclude: str | None = None):
	busy = []
	for a in appointments:
		if a.get("status") in FREE_STATUSES or a.get("name") == exclude or a.get("appointment_time") is None:
			continue
		start = to_minutes(a["appointment_time"])
		busy.append((start, start + (cint(a.get("duration")) or default_duration)))
	return busy


def _working_blocks(available_slots) -> list[tuple[int, int]]:
	"""The doctor's schedule slots merged into continuous working blocks."""
	blocks: list[list[int]] = []
	for start, end in sorted((to_minutes(s["from_time"]), to_minutes(s["to_time"])) for s in available_slots):
		if blocks and start <= blocks[-1][1]:
			blocks[-1][1] = max(blocks[-1][1], end)
		else:
			blocks.append([start, end])
	return [tuple(b) for b in blocks]


def compute_free_slots(
	doctor: str, date, service: str | None = None, exclude_appointment: str | None = None, duration: int | None = None
):
	"""Free slots for `doctor` on `date`.

	Slots start on the doctor's own grid (slot length); `duration` (a Booking Item's length) only
	changes how much continuous free working time each start needs.

	:returns: (slots, duration) where slots is [{"time": "16:00", "end": "16:30"}, ...]
	"""
	settings = get_settings()
	provider = get_bookable_provider(doctor)
	check_service(provider, service)

	date = getdate(date)
	first_day, last_day = booking_window(settings)
	grid = provider["slot_minutes"]
	duration = cint(duration) or grid
	if provider.get("whatsapp_only"):
		return [], duration  # booked via WhatsApp only: never any online slots
	if date < first_day or date > last_day:
		return [], duration

	data = _schedule(date, doctor, grid)
	if not data:
		return [], duration

	blocks = _working_blocks(data["available_slots"])
	candidates = []
	for slot in data["available_slots"]:
		start = to_minutes(slot["from_time"])
		end = start + duration
		if end <= DAY_MINUTES and any(b_start <= start and end <= b_end for b_start, b_end in blocks):
			candidates.append((start, end))

	busy = _busy_from_appointments(data["appointments"], duration, exclude_appointment)
	busy += _time_off(date, doctor)

	not_before = None
	if date == first_day:
		now = now_datetime()  # system timezone (Asia/Riyadh)
		not_before = now.hour * 60 + now.minute + cint(settings.min_lead_minutes)

	return free_slots(candidates, busy, not_before), duration


# ---------------------------------------------------------------------------
# Locking
# ---------------------------------------------------------------------------


def _lock_doctor(doctor: str):
	"""Serialise all portal bookings of one doctor.

	Commit first so the transaction's consistent-read snapshot is taken *after* the lock is
	acquired (MariaDB REPEATABLE READ); otherwise a booking committed while we waited would be
	invisible to the availability query below.
	"""
	frappe.db.commit()
	frappe.db.sql("SELECT name FROM `tabDoctor` WHERE name=%s FOR UPDATE", doctor)


def _assert_no_conflict_locked(doctor, date, start: int, end: int, exclude: str | None = None):
	"""Authoritative overlap check with a locking read (always sees the latest committed rows)."""
	rows = frappe.db.sql(
		f"""SELECT name, appointment_time, duration, status FROM `tab{APPOINTMENT}`
		WHERE physician=%s AND appointment_date=%s AND status!='Cancelled' FOR UPDATE""",
		(doctor, date),
		as_dict=True,
	)
	for b_start, b_end in _busy_from_appointments(rows, end - start, exclude):
		if overlaps(start, end, b_start, b_end):
			frappe.throw(_("This time was just booked. Please choose another time."), SlotTaken)


def _requested_slot(doctor, date, time: str, service=None, exclude_appointment=None, duration=None):
	assert_online_booking(get_bookable_provider(doctor))
	slots, duration = compute_free_slots(doctor, date, service, exclude_appointment, duration)
	wanted = fmt(to_minutes(time))
	if wanted not in {s["time"] for s in slots}:
		frappe.throw(_("This time is no longer available. Please choose another time."), SlotTaken)
	start = to_minutes(wanted)
	_assert_no_conflict_locked(doctor, getdate(date), start, start + duration, exclude_appointment)
	return wanted, duration


# ---------------------------------------------------------------------------
# Mutations
# ---------------------------------------------------------------------------


def lock_and_book(
	customer: str, doctor: str, service: str, date, time: str, booked_by: str, *,
	booking_item: str | None = None, booking_reason: str | None = None, channel: str | None = None,
):
	"""Book one slot. With a Booking Item (Care Navigator) the item decides service and length and
	the appointment records its category, channel and path."""
	settings = get_settings()
	if not cint(settings.enable_booking):
		frappe.throw(_("Online booking is currently closed. Please call the clinic."), BookingNotAllowed)
	if not settings.default_lead_source:
		frappe.throw(_("Clinic Portal Settings: Lead Source for Portal Bookings is not set."))
	if not service:
		frappe.throw(_("Please choose a service."), BookingNotAllowed)

	channel = channel if channel in CHANNELS else "Portal"
	item = None
	if booking_item:
		from clinic_portal import navigator

		item = navigator.resolve_item(booking_item, service=service, doctor=doctor, channel=channel)
		service = item["service"]
	reason = _valid_reason(booking_reason)

	date = getdate(date)
	_lock_doctor(doctor)
	slot, duration = _requested_slot(doctor, date, time, service, duration=item and item["duration"])

	patient = frappe.db.get_value("Customer", customer, ["customer_name", "cell_phone"], as_dict=True)
	svc = frappe.db.get_value("Services", service, ["service", "service_group"], as_dict=True)
	doc = frappe.get_doc(
		{
			"doctype": APPOINTMENT,
			"client": customer,
			"patient_name": patient.customer_name,
			"patient_phone": patient.cell_phone,
			"physician": doctor,
			"doctor_name": frappe.db.get_value("Doctor", doctor, "first_name"),
			"appointment_date": date,
			"appointment_time": f"{slot}:00",
			"appointment_datetime": f"{date} {slot}:00",
			"duration": duration,
			"service": service,
			"service_name": svc.service,
			"service_group": svc.service_group,
			"status": "Scheduled",
			"lead_source": settings.default_lead_source,
			"company": settings.company or frappe.defaults.get_global_default("company"),
			"notes": "حجز عبر البوابة الإلكترونية",
			"booking_channel": channel,
			"booking_path": "Guided" if reason else "Direct",
			"website_service": item and item["category"],
			"booking_reason": reason,
		}
	)
	doc.flags.portal_booking = True
	doc.insert(ignore_permissions=True)
	doc.add_comment("Info", _("Booked online via the patient portal by {0}").format(booked_by))
	return doc


CHANNELS = ("Website", "Portal")


def _valid_reason(reason: str | None) -> str | None:
	if not reason:
		return None
	if not frappe.db.get_value("Booking Reason", reason, "enabled"):
		frappe.throw(_("This option is no longer available. Please start again."), BookingNotAllowed)
	return reason


def change_block_reason(appt) -> str | None:
	"""Why a patient may not cancel/reschedule `appt` (doc or dict), or None if allowed."""
	cutoff = cint(get_settings().cancel_cutoff_hours)
	if appt.get("status") not in PATIENT_MUTABLE_STATUSES:
		return _("This appointment can no longer be changed online.")
	if not appt.get("appointment_time"):
		return _("This appointment has no time set. Please call the clinic.")
	start = frappe.utils.get_datetime(f"{appt.get('appointment_date')} {appt.get('appointment_time')}")
	if (start - now_datetime()).total_seconds() / 3600 < cutoff:
		return _("Changes are allowed up to {0} hours before the appointment. Please call the clinic.").format(
			cutoff
		)
	return None


def assert_patient_can_change(doc):
	reason = change_block_reason(doc)
	if reason:
		frappe.throw(reason, BookingNotAllowed)


def cancel(appointment: str, by_user: str):
	doc = frappe.get_doc(APPOINTMENT, appointment)
	assert_patient_can_change(doc)
	update_status(appointment, "Cancelled")  # clinic's own path (fee validity handling)
	doc.add_comment("Info", _("Cancelled online via the patient portal by {0}").format(by_user))
	from clinic_portal.realtime import notify_appointment

	notify_appointment(appointment, extra_dates=[doc.appointment_date])


def reschedule(appointment: str, date, time: str, by_user: str, booking_item: str | None = None):
	doc = frappe.get_doc(APPOINTMENT, appointment)
	assert_patient_can_change(doc)
	old_date, old_time = doc.appointment_date, doc.appointment_time

	date = getdate(date)
	_lock_doctor(doc.physician)
	doc.reload()
	assert_patient_can_change(doc)
	# Keep the booked length for Care Navigator bookings (a Booking Item may be longer than one slot);
	# other appointments get the doctor's slot length, as before.
	length = None
	if booking_item:
		from clinic_portal import navigator

		length = navigator.resolve_item(booking_item, service=doc.service, doctor=doc.physician)["duration"]
	elif doc.get("website_service"):
		length = cint(doc.duration) or None
	slot, duration = _requested_slot(doc.physician, date, time, doc.service, exclude_appointment=doc.name, duration=length)

	# clinic's ClientAppointmentCT.save() on existing docs only db_sets a subset of fields
	# (and skips appointment_datetime), so write the fields directly, as clinic itself does.
	frappe.db.set_value(
		APPOINTMENT,
		doc.name,
		{
			"appointment_date": date,
			"appointment_time": f"{slot}:00",
			"appointment_datetime": f"{date} {slot}:00",
			"duration": duration,
		},
	)
	doc.add_comment(
		"Info",
		_("Rescheduled online by {0}: {1} {2} → {3} {4}").format(by_user, old_date, old_time, date, slot),
	)
	from clinic_portal.realtime import notify_appointment

	notify_appointment(doc.name, extra_dates=[old_date, date])
