"""Website Service → Grouped Services: website grouping only (doctor cards and booking unchanged).
Nothing here commits; group rows are faked in memory."""

from __future__ import annotations

from unittest.mock import patch

import frappe
from clinic_portal.tests import FrappeTestCase

from clinic_portal import cms


def fake_groups(groups: dict[str, list[str]]):
	"""Pretend these Website Services (names) group these others; other doctypes read the database."""
	rows = [frappe._dict(parent=g, website_service=m, parenttype="Website Service") for g, ms in groups.items() for m in ms]
	real = frappe.get_all

	def match(row, filters):
		for key, cond in (filters or {}).items():
			if isinstance(cond, (list, tuple)):
				op, arg = cond
				if (op == "in" and row[key] not in arg) or (op == "!=" and row[key] == arg):
					return False
			elif row[key] != cond:
				return False
		return True

	def get_all(doctype, *args, **kwargs):
		if doctype != cms.GROUP_ITEM:
			return real(doctype, *args, **kwargs)
		hits = [r for r in rows if match(r, kwargs.get("filters"))]
		if kwargs.get("pluck"):
			return [r[kwargs["pluck"]] for r in hits]
		if kwargs.get("as_list"):
			return [[r[f] for f in kwargs["fields"]] for r in hits]
		return hits

	return patch.object(frappe, "get_all", get_all)


class TestServiceGroups(FrappeTestCase):
	def setUp(self):
		published = frappe.get_all("Website Service", filters={"enabled": 1, "show_on_website": 1}, pluck="name", order_by="display_order asc")
		if len(published) < 4:
			self.skipTest("needs four published Website Services")
		self.group, self.members, self.other = published[0], published[1:3], published[3]

	def build(self, groups):
		with fake_groups(groups):
			services, doctors = cms._services_and_doctors(cms._translator("ar"), lambda u: u, "show_on_website",
			                                              {s: True for s in cms.SECTIONS})
		return {frappe.db.get_value("Website Service", {"slug": s["slug"]}): s for s in services}, doctors

	def test_no_groups_changes_nothing(self):
		services, _ = self.build({})
		self.assertFalse(any(s["is_group"] or s["group_ids"] for s in services.values()))

	def test_group_lists_members_and_deduplicated_doctors(self):
		services, _ = self.build({self.group: self.members})
		group = services[self.group]
		self.assertTrue(group["is_group"])
		self.assertEqual(group["member_ids"], [services[m]["slug"] for m in self.members])
		expected = group["doctor_ids"] + [d for m in self.members for d in services[m]["doctor_ids"]]
		self.assertEqual(group["group_doctor_ids"], list(dict.fromkeys(expected)))
		self.assertEqual(len(group["group_doctor_ids"]), len(set(group["group_doctor_ids"])))
		for m in self.members:
			self.assertEqual(services[m]["group_ids"], [group["slug"]])
		self.assertFalse(services[self.other]["group_ids"])

	def test_doctor_cards_keep_their_own_services(self):
		_, before = self.build({})
		_, after = self.build({self.group: self.members})
		self.assertEqual([d["service_ids"] for d in before], [d["service_ids"] for d in after])

	def test_unpublished_members_are_ignored(self):
		services, _ = self.build({self.group: ["_not a service_"]})
		self.assertFalse(services[self.group]["is_group"])

	def test_one_level_only(self):
		doc = frappe.get_doc("Website Service", self.group)
		doc.grouped_services = []
		doc.append("grouped_services", {"website_service": self.group})
		self.assertRaises(frappe.ValidationError, doc.validate_group)
		doc.grouped_services = []
		doc.append("grouped_services", {"website_service": self.members[0]})
		with fake_groups({self.members[0]: [self.other]}):
			self.assertRaises(frappe.ValidationError, doc.validate_group)  # member is itself a group
		with fake_groups({self.other: [self.group]}):
			self.assertRaises(frappe.ValidationError, doc.validate_group)  # this service sits in another group
