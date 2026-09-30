"""0.4: Website & Mobile CMS — roles, workspace, and a one-time copy of the website's existing content.

Idempotent: every block only fills what is still empty, so re-running never overwrites edits made
in the CMS. Contact details are copied from Clinic Portal Settings (whose old fields stay, hidden).
"""

import os

import frappe
from frappe.modules.import_file import import_file_by_path

from clinic_portal import cms

ROLES = (cms.MANAGER, cms.EDITOR)

SECTION_ORDER = [
	("hero", "Hero"), ("values", "Our Values"), ("services", "Services"), ("doctors", "Doctors"),
	("highlights", "Why Us"), ("booking_steps", "How to Book"), ("before_after", "Before & After"),
	("about", "About Us"), ("vision", "Our Vision"), ("mission", "Our Mission"), ("contact", "Contact"),
]

HERO = {
	"hero_tagline_ar": "طب الأسنان · الجلدية · الليزر — شمال الرياض",
	"hero_tagline_en": "Dentistry · Dermatology · Laser — North Riyadh",
	"hero_title_ar": "ابتسامتك تستحق", "hero_title_en": "Your smile deserves",
	"hero_subtitle_ar": "رعاية بمعايير عالمية", "hero_subtitle_en": "world-class care",
	"hero_description_ar": "خبرة وابتكار في بيئة راقية تمنحك الخصوصية والراحة، مع ستة أطباء أسنان بشهادات البورد السعودي والزمالة البريطانية.",
	"hero_button_text_ar": "احجز موعدك", "hero_button_text_en": "Book an appointment", "hero_button_link": "/book",
	"about_title_ar": "مجمع طبي بمعايير عالمية.", "about_title_en": "A medical complex with world-class standards.",
	"about_description_ar": "مجمع توكير الطبي في شمال الرياض لطب وتجميل الأسنان والجلدية والليزر، يجمع بين الخبرة والابتكار في بيئة راقية توفر الخصوصية والراحة.",
	"vision_title_ar": "رؤيتنا", "vision_title_en": "Our Vision",
	"vision_text_ar": "رؤيتنا أن نكون الوجهة الأولى في تقديم الرعاية الطبية المتخصصة في مجالات الأسنان، والجلدية، والتجميل.",
	"mission_title_ar": "رسالتنا", "mission_title_en": "Our Mission",
	"mission_text_ar": "نسعى لتقديم رعاية طبية وتجميلية متكاملة بمعايير عالمية محورها تجربة المستفيد، وتجمع بين الخبرة والابتكار، "
	"في بيئة راقية توفر الخصوصية والراحة، وتضمن رضا عملائنا وثقتهم بنا.",
}
HERO_POINTS = [("bolt", "حجز إلكتروني فوري ومؤكد", "Instant, confirmed online booking"),
               ("cal", "أوقات متاحة مباشرة من جدول الطبيب", "Live availability from each doctor's schedule"),
               ("lock", "خصوصية تامة", "Complete privacy")]
VALUES = [("التميز", "Excellence"), ("الموثوقية", "Reliability"), ("الاحترام", "Respect"), ("الوضوح", "Clarity"),
          ("الشفافية", "Transparency"), ("التطور المستمر", "Continuous improvement")]
HIGHLIGHTS = [
	("award", "خبرة معتمدة", "Certified expertise", "أطباء بشهادات البورد السعودي والزمالة البريطانية، منهم ثلاثة استشاريين، كلٌّ في تخصصه."),
	("shield", "خصوصية وراحة", "Privacy and comfort", "بيئة راقية وهادئة تمنحك الخصوصية، وتضع تجربتك في محور الرعاية."),
	("cal", "أوقات حقيقية", "Real availability", "الأوقات المعروضة للحجز تأتي مباشرة من جدول كل طبيب، وتتحدّث لحظياً عند حجز غيرك."),
	("mobile", "مواعيدك على جوالك", "Your appointments on your phone", "تابع مواعيدك وعدّلها أو ألغها من بوابة المرضى، وثبّتها كتطبيق دون متجر تطبيقات."),
]
STEPS = [
	("user", "ادخل بوابة المرضى", "Sign in to the patient portal", "برقم الهوية أو الإقامة ورقم جوالك. التسجيل الأول يستغرق دقيقة، ونسترجع ملفك إن كنت مراجعاً لدينا."),
	("tooth", "اختر الخدمة والطبيب", "Choose the service and doctor", "نعرض لك الأطباء المتاحين والأوقات الفارغة مباشرة من جدول المجمع."),
	("check", "أكّد موعدك", "Confirm your appointment", "يُؤكَّد الحجز فوراً، ويمكنك تعديله أو إلغاؤه لاحقاً من البوابة."),
]
# slug, ar, en, icon, search, group, short ar, short en
SERVICES = [
	("general-dentistry", "طب الأسنان العام", "General Dentistry", "check", "استشارة", "dental",
	 "فحص شامل وتشخيص دقيق وخطة علاج واضحة منذ الزيارة الأولى، لتعرف حالتك وخياراتك بكل شفافية.",
	 "A thorough exam, accurate diagnosis and a clear treatment plan from your first visit."),
	("oral-surgery", "جراحة الفم", "Oral Surgery", "surgery", "خلع", "dental",
	 "إجراءات جراحية دقيقة للفم والفكين، من خلع ضروس العقل المدفونة إلى الجراحات الأكثر تعقيداً.",
	 "Precise oral and jaw surgery, from impacted wisdom teeth to more complex procedures."),
	("root-canal", "علاج الجذور", "Root Canal Treatment", "root", "عصب", "dental",
	 "علاج العصب بعناية للتخلص من الألم والحفاظ على سنّك الطبيعي قدر الإمكان.",
	 "Careful root canal treatment to relieve pain and keep your natural tooth."),
	("orthodontics", "تقويم الأسنان", "Orthodontics", "ortho", "تقويم", "dental",
	 "تقويم الأسنان وعظام الوجه والفكين للأطفال والبالغين، لابتسامة متناسقة وإطباق صحيح.",
	 "Orthodontics for children and adults, for an even smile and a correct bite."),
	("dental-implants", "زراعة الأسنان", "Dental Implants", "implant", "زراع", "dental",
	 "تعويض الأسنان المفقودة بزراعات ثابتة تعيد لك الثقة في الأكل والابتسام بمظهر طبيعي.",
	 "Fixed implants that replace missing teeth with a natural look."),
	("prosthodontics", "التعويضات السنية", "Crowns & Bridges", "crown", "تلبيس", "dental",
	 "تيجان وجسور وتركيبات مصممة بدقة لتعيد للابتسامة وظيفتها وجمالها.",
	 "Precisely made crowns, bridges and prostheses that restore function and beauty."),
	("teeth-cleaning", "تنظيف الأسنان", "Teeth Cleaning", "sparkle", "تنظيف اسنان", "dental",
	 "تنظيف احترافي وإزالة الجير والتصبغات للحفاظ على صحة اللثة ونضارة الابتسامة.",
	 "Professional cleaning that removes tartar and stains for healthy gums."),
	("veneers", "الفينير", "Veneers", "veneer", "", "dental",
	 "قشور تجميلية رقيقة مصممة بعناية لتصحيح اللون والشكل والمسافات بين الأسنان.",
	 "Thin cosmetic veneers that correct colour, shape and gaps."),
	("pediatric-dentistry", "طب أسنان الأطفال", "Pediatric Dentistry", "kids", "", "dental",
	 "رعاية لطيفة تبني علاقة مطمئنة بين طفلك وطبيب الأسنان منذ سنواته الأولى.",
	 "Gentle care that builds your child's trust in the dentist from an early age."),
	("dermatology", "الجلدية والتجميل والليزر", "Dermatology, Cosmetics & Laser", "leaf", "", "derma",
	 "إلى جانب طب الأسنان، يقدّم المجمع خدمات جلدية وتجميلية متاحة للحجز الإلكتروني.",
	 "Alongside dentistry, the complex offers dermatology and cosmetic services you can book online."),
]
# slug, ar, en, consultant, Doctor, specialty ar, specialty en, services
DOCTORS = [
	("sara-alsuwaid", "د. ساره السويد", "Dr. Sara Alsuwaid", 0, "DOC0070", "البورد السعودي في إصلاح وتجميل الأسنان",
	 "Saudi Board in Restorative & Cosmetic Dentistry", ["general-dentistry", "root-canal", "prosthodontics", "veneers"]),
	("ali-almutrafi", "د. علي المطرفي", "Dr. Ali Almutrafi", 1, "DOC0062", "الزمالة البريطانية في تركيبات وتجميل الأسنان",
	 "British Fellowship in Prosthodontics & Cosmetic Dentistry", ["dental-implants", "prosthodontics", "veneers"]),
	("rakan-alosaimi", "د. راكان العصيمي", "Dr. Rakan Alosaimi", 0, "DOC0090", "البورد السعودي في طب أسنان الأسرة",
	 "Saudi Board in Family Dentistry", ["general-dentistry", "root-canal", "teeth-cleaning", "pediatric-dentistry"]),
	("zeina-sambawa", "د. زينة سمباوه", "Dr. Zeina Sambawa", 1, "DOC0056", "البورد السعودي في جراحة اللثة وزراعة الأسنان",
	 "Saudi Board in Periodontics & Dental Implants", ["oral-surgery", "dental-implants", "teeth-cleaning"]),
	("mohammed-alsaleh", "د. محمد الصالح", "Dr. Mohammed Alsaleh", 0, "DOC0088", "البورد السعودي في جراحة الوجه والفكين",
	 "Saudi Board in Oral & Maxillofacial Surgery", ["oral-surgery"]),
	("hessa-almuhaimeed", "د. حصة المحيميد", "Dr. Hessa Almuhaimeed", 1, "DOC0022", "تقويم الأسنان وعظام الوجه والفكين",
	 "Orthodontics & Dentofacial Orthopedics", ["orthodontics"]),
]
BEFORE_AFTER = [
	("veneers", "الفينير", "Veneers", "veneers", "تصحيح اللون والشكل والمسافات بقشور تجميلية رقيقة."),
	("ortho", "تقويم الأسنان", "Orthodontics", "orthodontics", "أسنان متراصة ومتناسقة بعد رحلة التقويم."),
	("implant", "زراعة الأسنان", "Dental Implants", "dental-implants", "تعويض السن المفقود بزراعة ثابتة بمظهر طبيعي."),
	("clean", "تنظيف وتلميع", "Cleaning & Polishing", "teeth-cleaning", "إزالة الجير والتصبغات لابتسامة أنظف."),
]
SOCIAL = [("Instagram", "https://www.instagram.com/2care_sa"), ("TikTok", "https://www.tiktok.com/@2care_sa"),
          ("Snapchat", "https://www.snapchat.com/add/c2care2030")]


def execute():
	setup_module()
	setup_roles()
	seed_settings()
	seed_contact()
	seed_content()
	service_names = seed_services()
	seed_doctors(service_names)
	seed_before_after(service_names)
	cms.clear_cache()


def setup_module():
	if not frappe.db.exists("Module Def", "Clinic Website"):
		frappe.get_doc({"doctype": "Module Def", "module_name": "Clinic Website", "app_name": "clinic_portal"}).insert(ignore_permissions=True)
	base = frappe.get_app_path("clinic_portal", "clinic_website")
	children = ["website_section", "website_content_item", "website_social_link", "website_doctor_service", "website_service_link"]
	parents = ["website_and_mobile_settings", "website_content", "contact_information", "website_service", "website_doctor", "website_before_after"]
	for folder in children + parents:
		frappe.reload_doc("clinic_website", "doctype", folder, force=True)
	for folder in os.listdir(os.path.join(base, "workspace")):
		import_file_by_path(os.path.join(base, "workspace", folder, f"{folder}.json"), force=True)


def setup_roles():
	for role in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)


def seed_settings():
	s = frappe.get_single(cms.SETTINGS)
	if s.sections:
		return
	old = frappe.get_single("Clinic Portal Settings")
	s.update({"website_enabled": 1, "mobile_enabled": 1,
	          "clinic_name_ar": old.get("clinic_name_ar") or "مجمع توكير الطبي",
	          "clinic_name_en": old.get("clinic_name_en") or "2Care Medical Complex",
	          "show_about_page": 1, "show_services_page": 1, "show_doctors_page": 1, "show_contact_page": 1})
	if os.path.exists(frappe.get_app_path("clinic_portal", "public", "website", "img", "logo-mark.webp")):
		s.logo = "/assets/clinic_portal/website/img/logo-mark.webp"
		s.favicon = "/assets/clinic_portal/website/img/favicon.png"
	for key, label in SECTION_ORDER:
		s.append("sections", {"section": key, "label": label, "show_on_website": 1, "show_on_mobile": 1})
	s.save(ignore_permissions=True)


def seed_contact():
	c = frappe.get_single(cms.CONTACT)
	if c.phone or c.whatsapp or c.social_links:
		return
	old = frappe.get_single("Clinic Portal Settings")
	c.update({"phone": old.get("clinic_phone"), "whatsapp": old.get("whatsapp_number"), "address_ar": old.get("address_ar"),
	          "maps_url": old.get("maps_url"), "working_hours_ar": old.get("working_hours_ar")})
	for platform, url in SOCIAL:
		c.append("social_links", {"platform": platform, "url": url, "enabled": 1})
	c.flags.ignore_validate = True  # copy the existing values as they are
	c.save(ignore_permissions=True)


def seed_content():
	c = frappe.get_single(cms.CONTENT)
	if c.hero_title_ar:
		return
	c.update(HERO)
	for icon, ar, en in HERO_POINTS:
		c.append("hero_points", {"icon": icon, "title_ar": ar, "title_en": en, "enabled": 1})
	for ar, en in VALUES:
		c.append("values", {"title_ar": ar, "title_en": en, "enabled": 1})
	for icon, ar, en, text in HIGHLIGHTS:
		c.append("highlights", {"icon": icon, "title_ar": ar, "title_en": en, "text_ar": text, "enabled": 1})
	for icon, ar, en, text in STEPS:
		c.append("booking_steps", {"icon": icon, "title_ar": ar, "title_en": en, "text_ar": text, "enabled": 1})
	c.save(ignore_permissions=True)


def seed_services():
	names = dict(frappe.get_all(cms.SERVICE, fields=["slug", "name"], as_list=True))
	if names:
		return names
	for order, (slug, ar, en, icon, search, group, short_ar, short_en) in enumerate(SERVICES, start=1):
		doc = frappe.get_doc({
			"doctype": cms.SERVICE, "slug": slug, "title_ar": ar, "title_en": en, "icon": icon,
			"category": "Dermatology" if group == "derma" else "Dental", "booking_search": search, "booking_group": group,
			"short_description_ar": short_ar, "short_description_en": short_en,
			"enabled": 1, "show_on_website": 1, "show_on_mobile": 1, "display_order": order * 10,
		}).insert(ignore_permissions=True)
		names[slug] = doc.name
	return names


def seed_doctors(service_names):
	if frappe.db.count(cms.DOCTOR):
		return
	for order, (slug, ar, en, consultant, doctor, spec_ar, spec_en, services) in enumerate(DOCTORS, start=1):
		frappe.get_doc({
			"doctype": cms.DOCTOR, "slug": slug, "full_name_ar": ar, "full_name_en": en, "is_consultant": consultant,
			"title_ar": "استشاري" if consultant else "طبيب أسنان", "title_en": "Consultant" if consultant else "Dentist",
			"specialty_ar": spec_ar, "specialty_en": spec_en,
			"doctor": doctor if frappe.db.exists("Doctor", doctor) else None,
			"photo": _existing_photo(slug),
			"services": [{"website_service": service_names[s]} for s in services if s in service_names],
			"enabled": 1, "show_on_website": 1, "show_on_mobile": 1, "display_order": order * 10,
		}).insert(ignore_permissions=True)


def _existing_photo(slug):
	path = frappe.get_app_path("clinic_portal", "public", "website", "img", f"dr-{slug}.webp")
	return f"/assets/clinic_portal/website/img/dr-{slug}.webp" if os.path.exists(path) else None


def seed_before_after(service_names):
	if frappe.db.count(cms.BEFORE_AFTER):
		return
	for order, (illustration, ar, en, service, text) in enumerate(BEFORE_AFTER, start=1):
		frappe.get_doc({
			"doctype": cms.BEFORE_AFTER, "title_ar": ar, "title_en": en, "media_type": "Illustration",
			"illustration": illustration, "service": service_names.get(service), "description_ar": text,
			"enabled": 1, "show_on_website": 1, "show_on_mobile": 1, "display_order": order * 10,
		}).insert(ignore_permissions=True)
