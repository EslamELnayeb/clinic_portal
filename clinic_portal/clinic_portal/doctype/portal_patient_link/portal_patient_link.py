import frappe
from frappe import _
from frappe.model.document import Document

from clinic_portal.utils.national_id import is_valid_saudi_id, normalize_id
from clinic_portal.utils.phone import normalize_mobile


class PortalPatientLink(Document):
	def validate(self):
		self.id_no = normalize_id(self.id_no)
		if not is_valid_saudi_id(self.id_no):
			frappe.throw(_("Invalid National ID / Iqama number"))
		mobile = normalize_mobile(self.mobile_no)
		if not mobile:
			frappe.throw(_("Invalid mobile number"))
		self.mobile_no = mobile
		if frappe.db.get_value("User", self.user, "user_type") != "Website User":
			frappe.throw(_("Portal accounts must be Website Users"))
