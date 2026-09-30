"""Race test for lock_and_book — STAGING ONLY (creates real appointments).

    bench --site clinic-staging.syncorehq.com execute clinic_portal.tests.concurrency.run \
        --kwargs "{'doctor': 'DOC0104', 'service': '<Services name>', 'date': '2026-10-05', \
                   'time': '17:00', 'customer': '<Customer name>', 'workers': 10, 'cleanup': 1}"

Expected: exactly one "booked", the rest "taken".
"""

import threading

import frappe


def _worker(site: str, kwargs: dict, results: list):
	frappe.init(site=site)
	frappe.connect()
	try:
		from clinic_portal import booking

		frappe.set_user("Administrator")
		doc = booking.lock_and_book(booked_by="concurrency-test", **kwargs)
		frappe.db.commit()
		results.append(("booked", doc.name))
	except Exception as e:
		frappe.db.rollback()
		results.append(("taken" if e.__class__.__name__ == "SlotTaken" else f"error:{e!r}", None))
	finally:
		frappe.destroy()


def run(doctor: str, service: str, date: str, time: str, customer: str, workers: int = 10, cleanup: int = 1):
	site = frappe.local.site
	frappe.db.commit()
	results: list = []
	kwargs = {"customer": customer, "doctor": doctor, "service": service, "date": date, "time": time}
	threads = [threading.Thread(target=_worker, args=(site, kwargs, results)) for _ in range(int(workers))]
	for t in threads:
		t.start()
	for t in threads:
		t.join()

	booked = [name for outcome, name in results if outcome == "booked"]
	summary = {
		"booked": len(booked),
		"taken": sum(1 for o, _ in results if o == "taken"),
		"errors": [o for o, _ in results if o.startswith("error")],
		"appointments": booked,
		"passed": len(booked) == 1,
	}
	if int(cleanup):
		for name in booked:
			frappe.delete_doc("Client Appointment CT", name, force=True, ignore_permissions=True)
		frappe.db.commit()
	print(summary)
	return summary


def _register_worker(site: str, args: tuple, results: list):
	frappe.init(site=site)
	frappe.connect()
	try:
		from clinic_portal import registration

		res = registration.register(*args)
		results.append(("registered", res["customer"]))
	except Exception as e:
		frappe.db.rollback()
		results.append((e.__class__.__name__, None))
	finally:
		frappe.destroy()


def run_registration(id_no: str, mobile: str, workers: int = 8, cleanup: int = 1):
	"""N simultaneous registrations of the SAME new ID. Expected: 1 registered, N-1 AlreadyRegistered,
	exactly one Customer with that ID and one Portal Patient Link.

	    bench --site <site> execute clinic_portal.tests.concurrency.run_registration \
	        --kwargs "{'id_no': '<valid unused ID>', 'mobile': '0598199999'}"
	"""
	from clinic_portal import registration

	site = frappe.local.site
	profile = {
		"full_name": "_Test Race Patient",
		"gender": "Female",
		"date_of_birth": "1990-01-01",
		"city": frappe.get_all("City", limit=1, pluck="name")[0],
		"district": frappe.get_all("District", limit=1, pluck="name")[0],
	}
	frappe.db.commit()
	results: list = []
	threads = [
		threading.Thread(target=_register_worker, args=(site, (id_no, mobile, "482915", profile), results))
		for _ in range(int(workers))
	]
	for t in threads:
		t.start()
	for t in threads:
		t.join()

	customers = [c.name for c in registration.customers_by_id(id_no)]
	links = frappe.get_all("Portal Patient Link", filters={"id_no": id_no}, fields=["name", "user"])
	summary = {
		"outcomes": [o for o, _ in results],
		"customers_with_id": len(customers),
		"links": len(links),
		"passed": len(customers) == 1 and len(links) == 1,
	}
	if int(cleanup):
		for link in links:
			frappe.delete_doc("Portal Patient Link", link.name, force=True, ignore_permissions=True)
			frappe.delete_doc("User", link.user, force=True, ignore_permissions=True)
		for name in customers:
			frappe.delete_doc("Customer", name, force=True, ignore_permissions=True)
		frappe.db.commit()
	print(summary)
	return summary
