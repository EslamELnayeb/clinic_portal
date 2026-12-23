"""Arabic / English for the public website.

Arabic is the source language: templates call `t("…Arabic…")`, which returns the English below on /en pages
(and the Arabic itself when a string has no English yet). CMS content is translated in the CMS (English fields).
URLs: Arabic at /, /about … ; English at /en, /en/about … (website_route_rules + set_request_language).
"""

import frappe
from markupsafe import escape

LANGS = ("ar", "en")
SITE_ROUTES = ("", "about", "services", "doctors", "book", "contact", "staff")

EN = {
	# layout
	"تخطَّ إلى المحتوى": "Skip to content",
	"الرئيسية": "Home",
	"القائمة الرئيسية": "Main menu",
	"تبديل الوضع الداكن": "Toggle dark mode",
	"الوضع الداكن / الفاتح": "Dark / light mode",
	"بوابة المرضى": "Patient Portal",
	"بوابة الموظفين": "Employee Portal",
	"احجز موعدك": "Book an appointment",
	"فتح القائمة": "Open menu",
	"قائمة الجوال": "Mobile menu",
	"مواعيدي وحسابي": "My appointments & account",
	"دخول نظام المجمع": "Clinic system sign-in",
	"المظهر": "Appearance",
	"فاتح": "Light",
	"داكن": "Dark",
	"تلقائي": "Auto",
	"اللغة": "Language",
	"الموقع قيد التحديث": "The website is being updated",
	"نعمل على تحديث الموقع. للحجز والاستفسار تواصل معنا مباشرة": "We're updating the website. For bookings and questions, contact us directly",
	"على": "at",
	"روابط الموقع": "Site links",
	"روابط سريعة": "Quick links",
	"البوابات": "Portals",
	"مواعيدي": "My appointments",
	"تواصل معنا": "Contact us",
	"واتساب": "WhatsApp",
	"موقعنا على الخرائط": "Find us on the map",
	"جميع الحقوق محفوظة.": "All rights reserved.",
	"تواصل عبر واتساب": "Chat on WhatsApp",
	"لا توجد مواعيد متاحة حالياً — للحجز تواصل عبر واتساب": "No online appointments — please book via WhatsApp",
	"طب الأسنان والجلدية في شمال الرياض": "Dentistry & Dermatology in North Riyadh",
	# cookie consent banner (analytics_head.html / base.html)
	"ملفات تعريف الارتباط": "Cookies",
	"نستخدم ملفات تعريف الارتباط لقياس زيارات الموقع وتحسين خدماتنا. لا نشارك بياناتك الطبية أو الشخصية.": "We use cookies to measure site visits and improve our services. We never share your medical or personal data.",
	"سياسة الخصوصية": "Privacy policy",
	"موافق": "Accept",
	"رفض": "Decline",
	"إعدادات ملفات تعريف الارتباط": "Cookie settings",
	# navigation
	"من نحن": "About us",
	"الخدمات": "Services",
	"الأطباء": "Doctors",
	"الحجز": "Booking",
	# shared blocks
	"مسار التنقل": "Breadcrumb",
	"جاهز لحجز موعدك؟": "Ready to book your appointment?",
	"اختر الخدمة والطبيب، وستظهر لك الأوقات المتاحة فعلياً في جدول المجمع.": "Choose the service and doctor to see the real available times in the clinic's schedule.",
	"اتصل بنا": "Call us",
	"صورة": "Photo of",
	"احجز مع الطبيب": "Book with this doctor",
	# home
	"تعرّف على أطبائنا": "Meet our doctors",
	"منهم": "including",
	"، منهم": ", including",
	"قيمنا:": "Our values:",
	"، ": ", ",
	"خدماتنا": "Our services",
	"رعاية متكاملة،": "Complete care,",
	"تحت سقف واحد.": "under one roof.",
	"كل الخدمات": "All services",
	"أطباؤنا": "Our doctors",
	"أطباء تثق بخبرتهم،": "Doctors you can trust,",
	"وتطمئن لرعايتهم.": "care you can rely on.",
	"كل الأطباء": "All doctors",
	"لماذا توكير": "Why 2Care",
	"رعاية تبدأ قبل": "Care that starts before",
	"دخولك العيادة.": "you walk into the clinic.",
	"تعرّف علينا": "About us",
	"الحجز الإلكتروني": "Online booking",
	"موعدك في": "Your appointment in",
	"خطوات بسيطة.": "a few simple steps.",
	"بدون انتظار على الهاتف. يُسجَّل الحجز مباشرة في جدول المجمع.": "No waiting on the phone. Your booking goes straight into the clinic's schedule.",
	# about
	"رؤيتنا": "Our vision",
	"رسالتنا": "Our mission",
	"خدمات متخصصة للأسنان": "Specialised dental services",
	"أطباء أسنان": "Dentists",
	"مريض في سجلات المجمع": "patients in our records",
	"ألف": "K",
	"قيمنا": "Our values",
	"تعرّف على خدماتنا والأطباء المختصين بها": "Explore our services and the doctors who provide them",
	"الهاتف وواتساب والموقع": "Phone, WhatsApp and location",
	# services
	"خدماتنا،": "Our services,",
	"اختر الخدمة لتتعرّف عليها وعلى الأطباء المختصين بها، ثم احجز مباشرة من جدول المجمع.": "Choose a service to learn about it and the doctors who provide it, then book straight from the clinic's schedule.",
	"الخدمة": "Service",
	"من": "of",
	"الأطباء المختصون": "Specialist doctors",
	"الخدمات ضمن هذه المجموعة": "Services in this group",
	"احجز": "Book",
	"خدمة متاحة للحجز الإلكتروني": "services bookable online",
	"تشمل": "Includes",
	"احجز هذه الخدمة": "Book this service",
	"نحدّث قائمة خدماتنا حالياً": "We're updating our list of services",
	"تواصل معنا أو احجز موعدك وسنرتب لك الخدمة المناسبة.": "Contact us or book an appointment and we'll arrange the right service for you.",
	"قبل وبعد": "Before & after",
	"نتائج العلاج،": "Treatment results,",
	"قبل وبعد.": "before and after.",
	"اسحب المؤشر للمقارنة.": "Drag the handle to compare.",
	"الصور منشورة بموافقة المرضى، والنتائج تختلف من حالة لأخرى.": "Photos are published with the patients' consent; results vary from case to case.",
	"هذه رسوم توضيحية مبسّطة وليست صور مرضى أو نتائج مضمونة.": "These are simplified illustrations, not patient photos or guaranteed results.",
	"يحدد طبيبك الخطة المناسبة لحالتك.": "Your doctor will decide the right plan for you.",
	"مقارنة قبل وبعد": "Before and after comparison",
	"قبل": "Before",
	"بعد": "After",
	"رسم توضيحي — ليس نتيجة مريض": "Illustration — not a patient result",
	"الحالات": "Cases",
	"لست متأكداً من الخدمة المناسبة؟": "Not sure which service you need?",
	"احجز استشارة، وسيحدد طبيبك الخطة المناسبة لحالتك.": "Book a consultation and your doctor will plan the right treatment for you.",
	# doctors
	"تعرّف على أطبائنا، واختر طبيبك واحجز معه مباشرة.": "Meet our doctors, choose yours and book directly.",
	"نحدّث صفحة الأطباء حالياً": "We're updating the doctors page",
	"يمكنك الحجز الآن، وسنعرض لك الأطباء المتاحين للخدمة التي تختارها.": "You can book now — we'll show you the doctors available for the service you choose.",
	"لا تعرف أي طبيب تختار؟": "Not sure which doctor to choose?",
	"اختر الخدمة فقط، وسنعرض لك الأطباء المختصين بها والأوقات المتاحة.": "Just choose the service and we'll show you its specialists and their available times.",
	# book
	"موعدك،": "Your appointment,",
	"كما يناسبك.": "your way.",
	"اختر الخدمة والطبيب، وستظهر لك الأوقات المتاحة فعلياً في جدول المجمع لتؤكد موعدك فوراً.": "Choose the service and doctor to see the real available times and confirm your appointment instantly.",
	"ما الخدمة التي تحتاجها؟": "Which service do you need?",
	"الطبيب المفضل": "Preferred doctor",
	"نوع الزيارة": "Type of visit",
	"الأنسب لحالتي": "Best match for me",
	"يمكنك ترك الاختيار لنا، وسنعرض لك الأطباء المتاحين للخدمة.": "You can leave it to us — we'll show you the doctors available for the service.",
	"اختر الخدمة أولاً لنعرض لك الأوقات المتاحة.": "Choose a service first so we can show you the available times.",
	"اعرض الأوقات المتاحة": "Show available times",
	"تسجّل الدخول ببوابة المرضى لتأكيد الحجز. بياناتك تُستخدم لموعدك فقط.": "You'll sign in to the patient portal to confirm. Your data is used only for your appointment.",
	"تفضّل التواصل؟ أرسل طلبك عبر واتساب": "Prefer to talk? Send your request on WhatsApp",
	"الحجز الإلكتروني متوقف مؤقتاً": "Online booking is paused",
	"يسعدنا ترتيب موعدك مباشرة عبر الهاتف أو واتساب.": "We'll gladly arrange your appointment by phone or WhatsApp.",
	"تفضّل الحجز بالهاتف؟": "Prefer to book by phone?",
	"للحجز والاستفسار": "Bookings & enquiries",
	"راسلنا مباشرة": "Message us directly",
	"العنوان": "Address",
	"افتح في الخرائط": "Open in Maps",
	"لديك موعد؟": "Already booked?",
	"تابعه أو عدّله أو ألغه من بوابة المرضى.": "View, change or cancel it in the patient portal.",
	"كيف يتم الحجز": "How booking works",
	"ثلاث خطوات.": "three steps.",
	"بوابة المرضى على جوالك": "The patient portal on your phone",
	"ثبّت البوابة كتطبيق على جوالك للوصول السريع لمواعيدك — بدون متجر تطبيقات.": "Install the portal as an app for quick access to your appointments — no app store needed.",
	"افتح بوابة المرضى": "Open the patient portal",
	# contact
	"نسعد": "We're happy",
	"بخدمتك.": "to help.",
	"للحجز والاستفسار تواصل معنا بالهاتف أو واتساب، أو زرنا في المجمع بشمال الرياض.": "For bookings and questions, call or WhatsApp us, or visit us in North Riyadh.",
	"اتصال": "Call",
	"راسلنا الآن": "Message us now",
	"فتح المحادثة": "Open chat",
	"البريد الإلكتروني": "Email",
	"إرسال رسالة": "Send an email",
	"ساعات العمل": "Working hours",
	"موقعنا": "Our location",
	"الرياض": "Riyadh",
	"للحالات الطارئة": "Emergencies",
	"احجز وتابع مواعيدك وعدّلها أو ألغها.": "Book, view, change or cancel your appointments.",
	"دخول موظفي المجمع إلى نظام العمل.": "Staff sign-in to the clinic system.",
	# employee portal
	"سجّل الدخول بحسابك في نظام المجمع للوصول إلى المواعيد والفواتير وملفات المرضى حسب صلاحياتك.": "Sign in with your clinic system account to reach appointments, invoices and patient files according to your permissions.",
	"نفس اسم المستخدم وكلمة المرور في نظام": "The same username and password as in",
	"تظهر لك الوحدات المسموح بها لدورك فقط": "You only see the modules your role allows",
	"اتصال مشفّر وجلسة واحدة مع النظام": "Encrypted connection and a single session with the system",
	"مرحباً بعودتك": "Welcome back",
	"أنت مسجّل الدخول بالفعل في نظام الموظفين.": "You're already signed in to the staff system.",
	"حساب موظف نشط": "Active staff account",
	"المتابعة إلى النظام": "Continue to the system",
	"لست أنت؟": "Not you?",
	"تسجيل الخروج": "Sign out",
	"تسجيل الدخول إلى نظام الموظفين": "Sign in to the staff system",
	"انتهت جلستك. سجّل الدخول من جديد للمتابعة.": "Your session has expired. Sign in again to continue.",
	"سيتم تسجيل خروج حساب بوابة المرضى المفتوح على هذا الجهاز عند دخولك.": "The patient-portal account open on this device will be signed out when you sign in.",
	"اسم المستخدم أو البريد الإلكتروني": "Username or email",
	"كلمة المرور": "Password",
	"إظهار كلمة المرور": "Show password",
	"زر الأحرف الكبيرة (Caps Lock) مفعّل": "Caps Lock is on",
	"تسجيل الدخول": "Sign in",
	"للموظفين المصرّح لهم فقط. تُسجَّل محاولات الدخول.": "Authorised staff only. Sign-in attempts are logged.",
	"روابط": "Links",
	"الموقع الرئيسي": "Main website",
	"نسيت كلمة المرور؟": "Forgot your password?",
	# error pages (www/404, www/message, www/error)
	"الصفحة غير موجودة": "Page not found",
	"لم نجد الصفحة التي تبحث عنها. ربما نُقلت أو أن الرابط غير صحيح.": "We couldn't find the page you're looking for. It may have moved, or the link may be wrong.",
	"غير مسموح": "Access denied",
	"سجّل الدخول لفتح هذه الصفحة.": "Sign in to open this page.",
	"ليست لديك صلاحية لفتح هذه الصفحة.": "You don't have permission to open this page.",
	"رسالة": "Message",
	"حدث خطأ غير متوقع": "Something went wrong",
	"نعتذر، حدث خطأ أثناء عرض هذه الصفحة. حاول مرة أخرى بعد قليل، أو تواصل معنا.": "Sorry, something went wrong while loading this page. Please try again in a moment, or contact us.",
	"العودة إلى الرئيسية": "Back to home",
	"اتصل": "Call",
	"إعادة المحاولة": "Try again",
	"متابعة": "Continue",
	"تحتاج إلى المساعدة؟": "Need help?",
	"رمز الخطأ": "Error code",
}


def request_lang() -> str:
	path = (getattr(frappe.local, "request", None) and frappe.local.request.path or "").strip("/")
	return "en" if path == "en" or path.startswith("en/") else "ar"


def set_request_language():
	"""before_request hook. The website language comes from the URL (/en/… = English), not from the browser or
	the user record, so every visitor gets the page they asked for and each language has its own page cache."""
	request = getattr(frappe.local, "request", None)
	if not request:
		return
	path = request.path.strip("/")
	base = path[3:] if path.startswith("en/") else ("" if path == "en" else path)
	if base in SITE_ROUTES:
		frappe.local.lang = "en" if (path == "en" or path.startswith("en/")) else "ar"


def translator(lang: str):
	if lang != "en":
		return lambda s: s
	return lambda s: escape(EN.get(str(s), s))


def localized_path(path: str, lang: str) -> str:
	"""/about → /en/about on English pages (portal, desk and external links unchanged)."""
	if lang != "en" or not path or not path.startswith("/") or path.startswith(("/portal", "/app", "/api", "/login", "/files", "/assets", "/en/")):
		return path
	return "/en" if path == "/" else f"/en{path}"


def alternate_path(path: str) -> dict:
	"""{"ar": "/about", "en": "/en/about"} for the current page."""
	path = "/" + path.strip("/")
	base = (path[3:] or "/") if path == "/en" or path.startswith("/en/") else path
	return {"ar": base, "en": localized_path(base, "en")}
