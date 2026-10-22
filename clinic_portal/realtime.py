"""Socket.io notifications for the PWA.

- `clinic_portal:slots_changed` {doctor, date}   -> site room (every socket, guests included). No PII.
- `clinic_portal:appointment`   {name, status, date, doctor} -> the patient's portal users and
  the doctor's user only.
"""

import frappe
from frappe.realtime import get_site_room
from frappe.utils import getdate

SLOTS_EVENT = "clinic_portal:slots_changed"
APPOINTMENT_EVENT = "clinic_portal:appointment"


def on_appointment_change(doc, method=None):
	"""doc_events hook for Client Appointment CT (normal inserts/saves)."""
	try:
		extra = []
		before = doc.get_doc_before_save() if method == "on_update" else None
		if before and before.appointment_date != doc.appointment_date:
			extra.append(before.appointment_date)
		_publish(doc.name, doc.physician, doc.client, doc.status, doc.appointment_date, extra)
	except Exception:
		# Never break a clinic save because of a notification.
		frappe.log_error(title="clinic_portal realtime")


def notify_appointment(name: str, extra_dates=None):
	"""Explicit publish for changes that bypass doc hooks (db.set_value paths)."""
	row = frappe.db.get_value(
		"Client Appointment CT", name, ["physician", "client", "status", "appointment_date"], as_dict=True
	)
	if row:
		_publish(name, row.physician, row.client, row.status, row.appointment_date, extra_dates or [])


def _publish(name, doctor, client, status, date, extra_dates):
	if not doctor:
		return
	dates = {str(getdate(d)) for d in [date, *extra_dates] if d}
	for d in dates:
		frappe.publish_realtime(
			SLOTS_EVENT, {"doctor": doctor, "date": d}, room=get_site_room(), after_commit=True
		)

	payload = {"name": name, "status": status, "date": str(getdate(date)) if date else None, "doctor": doctor}
	recipients = set(frappe.get_all("Portal Patient Link", filters={"customer": client}, pluck="user"))
	doctor_user = frappe.db.get_value("Doctor", doctor, "user_id")
	if doctor_user:
		recipients.add(doctor_user)
	for user in recipients:
		frappe.publish_realtime(APPOINTMENT_EVENT, payload, user=user, after_commit=True)
