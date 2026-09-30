"""0.5: English website. Fill the English CMS fields for the content seeded in 0.4 (translations of the
existing Arabic text). Only empty English fields are filled, so editors' own English is never overwritten."""

import frappe

from clinic_portal import cms

CONTENT = {
	"hero_description_en": "Expertise and innovation in a refined setting that gives you privacy and comfort, with six dentists holding Saudi Board and British Fellowship certificates.",
	"about_description_en": "2Care Medical Complex in North Riyadh offers dentistry, cosmetic dentistry, dermatology and laser care, combining expertise and innovation in a refined setting that gives you privacy and comfort.",
	"vision_text_en": "Our vision is to be the first choice for specialised medical care in dentistry, dermatology and cosmetics.",
	"mission_text_en": "We provide complete medical and cosmetic care to world-class standards, centred on the patient experience and combining expertise with innovation, in a refined setting that ensures privacy and comfort and earns our patients' satisfaction and trust.",
}
# child rows, matched by their Arabic title
ROW_TEXT = {
	"حجز إلكتروني فوري ومؤكد": "Instant confirmation",
	"خصوصية تامة": "A calm, refined setting",
	"خبرة معتمدة": "Doctors with Saudi Board and British Fellowship certificates — three of them consultants, each in their own specialty.",
	"خصوصية وراحة": "A calm, refined setting that gives you privacy and puts your experience at the centre of care.",
	"أوقات حقيقية": "The times you can book come straight from each doctor's schedule and update instantly when someone else books.",
	"مواعيدك على جوالك": "View, change or cancel your appointments in the patient portal, and install it like an app — no app store needed.",
	"ادخل بوابة المرضى": "With your ID or Iqama number and your mobile number. Registering takes a minute, and we'll find your file if you've visited before.",
	"اختر الخدمة والطبيب": "We show you the available doctors and free times straight from the clinic's schedule.",
	"أكّد موعدك": "Your booking is confirmed instantly, and you can change or cancel it later in the portal.",
}
BEFORE_AFTER = {
	"veneers": "Correcting colour, shape and gaps with thin cosmetic veneers.",
	"ortho": "Straight, even teeth after orthodontic treatment.",
	"implant": "Replacing a missing tooth with a fixed implant that looks natural.",
	"clean": "Removing tartar and stains for a cleaner smile.",
}
CONTACT = {
	"address_en": "8107 Imam Saud bin Faisal Road, 2759, Riyadh, Saudi Arabia",
	"working_hours_en": "Daily from 2:00 pm to 10:00 pm",
}


def execute():
	c = frappe.get_single(cms.CONTENT)
	changed = False
	for field, value in CONTENT.items():
		if not c.get(field):
			c.set(field, value)
			changed = True
	for table in ("hero_points", "highlights", "booking_steps"):
		for row in c.get(table) or []:
			text = ROW_TEXT.get(cms.plain(row.title_ar))
			if text and not row.text_en:
				row.text_en = text
				changed = True
	if changed:
		c.save(ignore_permissions=True)

	for name, illustration in frappe.get_all(cms.BEFORE_AFTER, filters={"media_type": "Illustration"}, fields=["name", "illustration"], as_list=True):
		if illustration in BEFORE_AFTER and not frappe.db.get_value(cms.BEFORE_AFTER, name, "description_en"):
			frappe.db.set_value(cms.BEFORE_AFTER, name, "description_en", BEFORE_AFTER[illustration])

	# Only when the Arabic is still the original text (a changed address must not get an old translation).
	contact = frappe.get_single(cms.CONTACT)
	originals = {"address_en": ("address_ar", "8107 طريق الإمام سعود بن فيصل، 2759، الرياض، المملكة العربية السعودية"),
	             "working_hours_en": ("working_hours_ar", "يومياً من 2:00 م حتى 10:00 م")}
	fill = {f: v for f, v in CONTACT.items() if not contact.get(f) and cms.plain(contact.get(originals[f][0])) == originals[f][1]}
	if fill:
		contact.update(fill)
		contact.flags.ignore_validate = True
		contact.save(ignore_permissions=True)
	cms.clear_cache()
