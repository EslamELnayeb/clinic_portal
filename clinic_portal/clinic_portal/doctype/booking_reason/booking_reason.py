"""One option in the Care Navigator ("What would you like help with?"). Navigation only: a node either
asks a follow-up question (its children) or points to service categories; it never diagnoses.

Patient-facing wording needs clinical sign-off: a node can only be enabled once Review Status is
Approved (the starter tree is seeded as Draft and disabled)."""

import frappe
from frappe import _
from frappe.utils import now_datetime
from frappe.utils.nestedset import NestedSet


class BookingReason(NestedSet):
	nsm_parent_field = "parent_booking_reason"

	def validate(self):
		if self.enabled and self.review_status != "Approved":
			frappe.throw(
				_("Clinical sign-off is required before enabling: set Review Status to Approved first."),
				title=_("Not Approved"),
			)
		if self.min_age and self.max_age and self.min_age > self.max_age:
			frappe.throw(_("Minimum Age cannot be greater than Maximum Age"))
		if self.has_value_changed("review_status"):
			approved = self.review_status == "Approved"
			self.approved_by = frappe.session.user if approved else None
			self.approved_on = now_datetime() if approved else None
