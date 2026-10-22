"""500 — branded "something went wrong" (replaces Frappe's www/error). The traceback goes to the log
(web.error.log, like Frappe's page) and never to the visitor."""

import frappe

from clinic_portal import error_pages

no_cache = 1
sitemap = 0


def get_context(context):
	if frappe.flags.in_migrate:
		return
	print(frappe.get_traceback().encode("utf-8"))
	# Bare layout: the error may be the database or the cache, which the full website layout needs.
	return error_pages.build(
		context, code=500, icon="i-alert", lang=error_pages.page_lang(), full=False,
		heading="حدث خطأ غير متوقع",
		lead="نعتذر، حدث خطأ أثناء عرض هذه الصفحة. حاول مرة أخرى بعد قليل، أو تواصل معنا.",
	)
