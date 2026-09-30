"""Serve the Workbox service worker from a path that may control /portal/.

A worker served from /assets/... could only control /assets/..., and Frappe does not serve
.js files from www/, so it is streamed through this method with a Service-Worker-Allowed header.
"""

import os

import frappe
from werkzeug.wrappers import Response


@frappe.whitelist(allow_guest=True, methods=["GET"])
def service_worker():
	path = frappe.get_app_path("clinic_portal", "public", "frontend", "sw.js")
	if not os.path.exists(path):
		raise frappe.DoesNotExistError
	with open(path, "rb") as f:
		body = f.read()
	return Response(
		body,
		mimetype="application/javascript",
		headers={"Service-Worker-Allowed": "/portal", "Cache-Control": "no-cache"},
	)


ICON = "/assets/clinic_portal/frontend/icons/{0}"


@frappe.whitelist(allow_guest=True, methods=["GET"])
def manifest():
	"""Web app manifest with the right MIME type and the clinic name from the Website & Mobile CMS."""
	name = frappe.get_cached_doc("Website and Mobile Settings").get("clinic_name_ar") or "مجمع توكير الطبي"
	body = {
		"id": "/portal",
		"name": f"بوابة المرضى — {name}",
		"short_name": name,
		"description": "احجز موعدك وتابع مواعيدك وملفك في مكان واحد",
		"lang": "ar",
		"dir": "rtl",
		"start_url": "/portal",
		"scope": "/portal",
		"display": "standalone",
		"display_override": ["standalone", "minimal-ui"],
		"prefer_related_applications": False,
		"orientation": "portrait",
		"background_color": "#ffffff",
		"theme_color": "#ffffff",
		"categories": ["medical", "health"],
		"icons": [
			{"src": ICON.format("icon-192.png"), "sizes": "192x192", "type": "image/png", "purpose": "any"},
			{"src": ICON.format("icon-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "any"},
			{"src": ICON.format("icon-512-maskable.png"), "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
		],
		"shortcuts": [
			{"name": "احجز موعداً", "url": "/portal/book", "icons": [{"src": ICON.format("icon-192.png"), "sizes": "192x192"}]},
			{"name": "مواعيدي", "url": "/portal/appointments", "icons": [{"src": ICON.format("icon-192.png"), "sizes": "192x192"}]},
		],
	}
	return Response(
		frappe.as_json(body, indent=None),
		mimetype="application/manifest+json",
		headers={"Cache-Control": "public, max-age=3600"},
	)
