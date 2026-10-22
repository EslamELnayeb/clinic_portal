"""/book — pick a service (and optionally a doctor), then continue in the live booking flow (/portal/book)."""

from clinic_portal import website

no_cache = 1  # Frappe 13 keys the page cache by browser language, not URL: /en/… and /… would mix
sitemap = 0  # listed by www/sitemap.py (Arabic + English)


def get_context(context):
	website.build_context(
		context, "book", title="احجز موعدك", scripts=("book.js",),
		description="احجز موعدك في مجمع توكير الطبي إلكترونياً: اختر الخدمة والطبيب لترى الأوقات المتاحة فعلياً وتؤكد موعدك فوراً.",
		description_en="Book online at 2Care Medical Complex: choose the service and doctor to see the real available times and confirm instantly.",
	)
	# Quick booking: service → its booking link and doctors; doctor → "book with" link (bookable only).
	raw = context.raw  # tojson needs the unescaped text
	services = raw["services"] if raw["visible"]["services"] else []
	context.book_data = {
		"services": {
			s["slug"]: {
				"title": s["title"], "url": s["booking_url"], "doctors": s["doctor_ids"],
				# Care Navigator Booking Items (empty until the clinic sets them up → legacy search link)
				"items": [{"id": i["id"], "label": i["label"], "default": i["is_default"], "doctors": i["doctor_ids"]}
				          for i in s.get("booking_items", [])],
			}
			for s in services
		},
		"doctors": {d["slug"]: d["booking_url"] for d in raw["doctors"] if d["bookable"]},
	}
	return context
