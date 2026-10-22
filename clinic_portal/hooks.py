app_name = "clinic_portal"
app_title = "Clinic Portal"
app_publisher = "SyncoreHQ"
app_description = "Patient & doctor booking portal (PWA) for the Clinic app"
app_email = "ahmedemamhatem@gmail.com"
app_license = "MIT"
required_apps = ["frappe", "erpnext", "clinic"]

# Installation
# ------------

after_install = "clinic_portal.install.after_install"
before_uninstall = "clinic_portal.install.before_uninstall"

# Website
# -------

# The PWA is a single-page app served from www/portal.html; every sub-route
# (/portal/book, /portal/appointments, /portal/doctor/today, ...) renders the same shell.
website_route_rules = [
	{"from_route": "/portal/<path:app_path>", "to_route": "portal"},
	# Clinic website pages whose routes frappe already uses for its own www pages.
	{"from_route": "/about", "to_route": "clinic_about"},
	{"from_route": "/contact", "to_route": "clinic_contact"},
	# English website: the same pages under /en (language taken from the URL, see website_i18n).
	{"from_route": "/en", "to_route": "clinic_home"},
	{"from_route": "/en/about", "to_route": "clinic_about"},
	{"from_route": "/en/services", "to_route": "services"},
	{"from_route": "/en/doctors", "to_route": "doctors"},
	{"from_route": "/en/book", "to_route": "book"},
	{"from_route": "/en/contact", "to_route": "clinic_contact"},
	{"from_route": "/en/staff", "to_route": "staff"},
]

# Website pages: language from the URL (/en/… = English). Frappe 13 has no before_request hook, so
# website.build_context sets frappe.local.lang and the pages skip the page cache (no_cache = 1).

# "/" is the public clinic website (www/clinic_home.html: erpnext 13 has its own "home" page); the patient
# portal lives at /portal.
home_page = "clinic_home"

# Portal patients sign in only via the portal (ID + mobile + password), never via /login.
on_login = "clinic_portal.registration.block_standard_login"

# Doctor form (clinic app): an "Online Booking Coverage" button that opens the Portal Doctor Profile.
doctype_js = {"Doctor": "public/js/doctor.js"}

# Document Events
# ---------------
# Only fires for normal inserts/saves. The clinic app changes status/time with
# db.set_value (update_status, ClientAppointmentCT.save on existing docs), which skips
# hooks — so our own API publishes explicitly (booking.py) and the PWA also polls.

doc_events = {
	# "Online booking on/off" is shown on the website pages (served from the page cache).
	"Clinic Portal Settings": {
		"on_update": ["clinic_portal.cms.clear_cache", "clinic_portal.navigator.on_coverage_change"],
	},
	# Care Navigator: categories / booking items / reasons are cached (navigator.py, catalog.py).
	"Website Service": {
		"on_update": "clinic_portal.navigator.on_coverage_change",
		"on_trash": "clinic_portal.navigator.on_coverage_change",
	},
	"Booking Reason": {
		"on_update": "clinic_portal.navigator.clear_cache",
		"on_trash": "clinic_portal.navigator.clear_cache",
	},
	"Services": {"on_update": "clinic_portal.catalog.schedule_refresh"},
	"Doctor": {"on_update": "clinic_portal.catalog.schedule_refresh"},
	"Client Appointment CT": {
		"after_insert": "clinic_portal.realtime.on_appointment_change",
		"on_update": "clinic_portal.realtime.on_appointment_change",
	},
}

# Rebuild the booking catalog (services ↔ providers) outside patient requests; see catalog.py.
scheduler_events = {
	"hourly": ["clinic_portal.catalog.refresh"],
}
