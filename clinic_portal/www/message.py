"""Messages and 403 — Frappe's generic message page (frappe.respond_as_web_page, render_403 for
"Not Permitted") in the website design. Frappe's own context logic is reused as-is; its message HTML is
trusted server text. primary_action / indicator_color arrive after get_context (frappe.local.response.context),
so the template reads them (templates/clinic/error_card.html)."""

import frappe
from frappe import _
from frappe.www.message import get_context as frappe_message_context

from clinic_portal import error_pages

no_cache = 1
sitemap = 0


def get_context(context):
	message = frappe_message_context(context) or {}
	forbidden = getattr(frappe.local, "message_title", None) == _("Not Permitted")
	guest = frappe.session.user == "Guest"
	lead = None
	if forbidden:
		lead = "سجّل الدخول لفتح هذه الصفحة." if guest else "ليست لديك صلاحية لفتح هذه الصفحة."
	error_pages.build(
		context, code=403 if forbidden else None, icon="i-lock" if forbidden else "i-info",
		lang=error_pages.page_lang(follow_frappe=True), heading="غير مسموح" if forbidden else "رسالة", lead=lead,
	)
	if message.get("title") and not forbidden:
		context.heading = message["title"]
		context.title = f"{message['title']} — {context.clinic_name}"
	generic = (_("Log in to access this page."), _("You are not permitted to access this page."),
	           _("You need to be logged in to access this page"))
	if forbidden and (message.get("message") or "") in ("", *generic):
		message.pop("message", None)  # Frappe's generic sentence: the lead says it in the page language
	message.pop("title", None)
	context.update(message)
	return context
