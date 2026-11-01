import { ref } from 'vue'
import { getBoot } from './api'

const messages = {
  ar: {
    portal: 'بوابة المرضى', language: 'English', back: 'رجوع', next: 'التالي', continue: 'متابعة', close: 'إغلاق',
    retry: 'حاول مرة أخرى', cancel: 'إلغاء', save: 'حفظ', saved: 'تم الحفظ', optional: 'اختياري', loading: 'جارٍ التحميل…',
    call_us: 'اتصل بنا', whatsapp_us: 'راسلنا واتساب', website: 'الموقع الرئيسي',
    nav: { home: 'الرئيسية', book: 'حجز موعد', appointments: 'مواعيدي', profile: 'حسابي', doctor: 'مواعيد اليوم' },

    // auth
    welcome_back: 'أهلاً بعودتك', login_sub: 'سجّل الدخول لإدارة مواعيدك وملفك الطبي',
    login: 'تسجيل الدخول', logout: 'تسجيل الخروج', register: 'تسجيل مريض جديد', no_account: 'ليس لديك حساب؟',
    have_account: 'لديك حساب بالفعل؟', id_no: 'رقم الهوية الوطنية / الإقامة', id_hint: '10 أرقام تبدأ بـ 1 أو 2',
    mobile: 'رقم الجوال', mobile_hint: 'مثال: 05XXXXXXXX', password: 'كلمة المرور', show_password: 'إظهار كلمة المرور',
    hide_password: 'إخفاء كلمة المرور', forgot_password: 'نسيت كلمة المرور؟',
    fp_title: 'استعادة كلمة المرور', fp_sub: 'أدخل رقم هويتك والبريد الإلكتروني المسجّل في ملفك، وسنرسل إليه رابطاً لتعيين كلمة مرور جديدة.',
    email_on_file: 'البريد الإلكتروني المسجّل في ملفك', fp_send: 'إرسال الرابط', fp_sending: 'جارٍ الإرسال…',
    fp_sent_title: 'تحقّق من بريدك الإلكتروني', fp_sent: 'إذا تطابقت البيانات مع حساب مسجّل بهذا البريد فستصلك رسالة برابط إعادة التعيين خلال دقائق. الرابط صالح لمدة 30 دقيقة ولمرة واحدة. تحقّق أيضاً من مجلد الرسائل غير المرغوب فيها.',
    fp_no_email: 'لا يوجد بريد إلكتروني في ملفك أو لم تصلك الرسالة؟ تواصل مع الاستقبال لإعادة تعيين كلمة المرور.', back_to_login: 'العودة لتسجيل الدخول', fp_check_details: 'تحقّق من رقم الهوية والبريد الإلكتروني.',
    rp_title: 'تعيين كلمة مرور جديدة', rp_sub: 'اختر كلمة مرور جديدة لحسابك. سيتم تسجيل خروجك من جميع الأجهزة.', rp_save: 'حفظ كلمة المرور', rp_saving: 'جارٍ الحفظ…',
    rp_checking: 'جارٍ التحقق من الرابط…', rp_invalid_title: 'الرابط غير صالح', rp_invalid: 'الرابط غير صالح أو انتهت صلاحيته أو سبق استخدامه. اطلب رابطاً جديداً.', rp_new_link: 'طلب رابط جديد',
    rp_done_title: 'تم تغيير كلمة المرور', rp_done: 'سجّل الدخول الآن برقم هويتك وجوالك وكلمة المرور الجديدة.', rp_weak: 'كلمة المرور سهلة التخمين أو لا تطابق الشروط. اختر كلمة مرور أقوى.',
    signing_in: 'جارٍ تسجيل الدخول…',
    reg_title: 'إنشاء حساب في بوابة المرضى', reg_sub: 'نبدأ برقم الهوية للتحقق من وجود ملف لك لدينا',
    reg_step_id: 'الهوية والجوال', reg_step_details: 'بياناتك', reg_step_password: 'كلمة المرور',
    checking: 'جارٍ التحقق…', creating: 'جارٍ إنشاء الحساب…',
    existing_file_title: 'وجدنا ملفك لدينا', existing_file_text: 'لن ننشئ ملفاً جديداً — سنربط حسابك بملفك الحالي.',
    existing_needs_dob: 'للتأكد من هويتك، أدخل تاريخ ميلادك كما هو مسجل لدينا.',
    new_file_title: 'مرحباً بك في المجمع', new_file_text: 'لم نجد ملفاً بهذا الرقم. أكمل بياناتك لإنشاء ملفك.',
    already_registered: 'هذا الرقم مسجّل مسبقاً في البوابة. سجّل الدخول بكلمة المرور.',
    choose_password: 'اختر كلمة مرور', confirm_password: 'تأكيد كلمة المرور',
    password_rules: '6 أحرف على الأقل، ولا تستخدم رقم هويتك أو جوالك', create_account: 'إنشاء الحساب',
    full_name: 'الاسم الكامل (كما في الهوية)', gender: 'الجنس', male: 'ذكر', female: 'أنثى', date_of_birth: 'تاريخ الميلاد',
    city: 'المدينة', district: 'الحي', email: 'البريد الإلكتروني', choose: 'اختر…', search_district: 'ابحث عن الحي',

    // validation
    v_required: 'هذا الحقل مطلوب', v_id: 'رقم الهوية أو الإقامة غير صحيح — تأكد من الأرقام العشرة',
    v_mobile: 'رقم الجوال يجب أن يبدأ بـ 05 ويتكون من 10 أرقام', v_password_len: 'كلمة المرور يجب ألا تقل عن 6 أحرف',
    v_password_match: 'كلمتا المرور غير متطابقتين', v_name: 'أدخل اسمك الكامل (3 أحرف على الأقل)', v_dob: 'أدخل تاريخ ميلاد صحيح',
    v_email: 'البريد الإلكتروني غير صحيح', v_list: 'اختر من القائمة',

    // home
    hello: 'أهلاً، {0}', home_sub: 'كيف يمكننا مساعدتك اليوم؟', next_appointment: 'موعدك القادم',
    no_next: 'لا توجد لديك مواعيد قادمة', no_next_sub: 'احجز موعدك الآن في أقل من دقيقة',
    book_now: 'احجز موعداً', view_all: 'عرض الكل', quick_actions: 'خدمات سريعة',
    qa_book: 'حجز موعد جديد', qa_appointments: 'مواعيدي', qa_profile: 'ملفي الشخصي', qa_call: 'تواصل مع المجمع',
    complete_profile_title: 'أكمل ملفك', complete_profile_text: 'بعض البيانات المطلوبة ناقصة في ملفك. أكملها لتتمكن من الحجز.',
    complete_now: 'أكمل الآن',

    // booking
    step_service: 'الخدمة', step_provider: 'الطبيب', step_date: 'اليوم', step_time: 'الوقت', step_confirm: 'التأكيد',
    categories: 'الأقسام', all_categories: 'كل الأقسام', choose_visit_type: 'اختر نوع الزيارة', visit_types: 'أنواع الزيارة: {0}',
    choose_service: 'ما الخدمة التي تحتاجها؟', search_service: 'ابحث عن خدمة…', popular: 'الأكثر طلباً', all_services: 'جميع الخدمات', show_all: 'عرض كل الخدمات ({0})',
    choose_provider: 'اختر الطبيب', choose_date: 'اختر اليوم المناسب', choose_time: 'اختر الوقت المناسب',
    kind_doctor: 'طبيب', kind_resource: 'جلسة / جهاز', only_provider: 'هذه الخدمة يقدمها {0} فقط', doctor_services: 'خدمات {0}', all_doctors: 'كل الأطباء',
    slots_count: '{0} موعد متاح', no_slots_day: 'لا يوجد', more_days: 'عرض أيام أخرى', morning: 'صباحاً', evening: 'مساءً',
    first_available: 'أقرب موعد متاح', minutes: '{0} دقيقة', confirm_booking: 'تأكيد الحجز', confirm_reschedule: 'تأكيد الموعد الجديد',
    booking_for: 'الحجز باسم', review_title: 'راجع بيانات موعدك', service: 'الخدمة', provider: 'الطبيب', date: 'التاريخ', time: 'الوقت', duration: 'المدة',
    booked_title: 'تم تأكيد موعدك', rescheduled_title: 'تم تغيير موعدك', booked_text: 'رقم الموعد {0}',
    add_calendar: 'إضافة إلى التقويم', view_appointments: 'عرض مواعيدي', back_home: 'العودة للرئيسية',
    slot_just_taken: 'تم حجز هذا الوقت للتو من مريض آخر. اختر وقتاً آخر.', live: 'تحديث مباشر',
    rescheduling: 'تغيير موعد {0}', no_results: 'لا توجد نتائج مطابقة لـ "{0}"',
    empty_services_title: 'لا توجد خدمات متاحة للحجز الإلكتروني حالياً',
    empty_services_text: 'يمكنك حجز موعدك بالتواصل مع الاستقبال مباشرة.',
    booking_closed_title: 'الحجز الإلكتروني متوقف مؤقتاً', booking_closed_text: 'نعتذر عن ذلك. يمكنك حجز موعدك بالتواصل معنا مباشرة.',
    wa_only_title: 'لا توجد مواعيد متاحة حالياً', wa_only_text: 'للحجز مع {0} تواصل عبر واتساب.',
    wa_only_button: 'واتساب:', wa_only_badge: 'الحجز عبر واتساب فقط', wa_only_other: 'اختر طبيباً آخر',
    no_dates_title: 'لا توجد أيام متاحة في هذه الفترة', no_dates_text: 'جرّب فترة لاحقة أو اختر طبيباً آخر.',
    no_slots_title: 'لا توجد أوقات فارغة في هذا اليوم', no_slots_text: 'اختر يوماً آخر من الأعلى.',
    change: 'تغيير',

    // appointments
    upcoming: 'القادمة', past: 'السابقة', empty_upcoming: 'لا توجد مواعيد قادمة', empty_upcoming_sub: 'مواعيدك التي تحجزها ستظهر هنا.',
    empty_past: 'لا توجد مواعيد سابقة', reschedule: 'تغيير الموعد', cancel_appointment: 'إلغاء الموعد',
    cancel_q: 'هل تريد إلغاء هذا الموعد؟', cancel_q_text: '{0} الساعة {1}. لا يمكن التراجع عن الإلغاء.',
    keep: 'الإبقاء على الموعد', cancel_done: 'تم إلغاء الموعد', call_to_change: 'للتعديل تواصل مع المجمع',

    // profile
    my_profile: 'ملفي الشخصي', personal_info: 'البيانات الشخصية', account: 'الحساب', locked_hint: 'لتعديل هذه البيانات تواصل مع الاستقبال',
    complete_profile: 'أكمل البيانات الناقصة', app_section: 'التطبيق',

    // doctor
    doctor_day: 'مواعيد اليوم',
    today: 'اليوم', prev_day: 'اليوم السابق', next_day: 'اليوم التالي', no_appointments_day: 'لا توجد مواعيد في هذا اليوم',
    set_status: 'تحديث الحالة', appointments_count: '{0} موعد', now: 'الآن',

    // PWA
    install_title: 'ثبّت تطبيق البوابة', install_text: 'وصول أسرع لمواعيدك من الشاشة الرئيسية — بدون متجر تطبيقات.',
    theme_to_dark: 'التبديل إلى الوضع الداكن', theme_to_light: 'التبديل إلى الوضع الفاتح', appearance: 'المظهر', appearance_hint: 'الوضع «تلقائي» يتبع إعداد جهازك.',
    theme_light: 'فاتح', theme_dark: 'داكن', theme_system: 'تلقائي',
    install_close: 'إغلاق', install_cta: 'تثبيت', install_note: 'مجاني وآمن — يعمل مثل التطبيق تماماً', install_short: 'ثبّت التطبيق',
    installed_title: 'التطبيق مثبّت على جهازك', installed_text: 'افتح البوابة من أيقونتها على الشاشة الرئيسية.', installed_chip: 'مثبّت',
    got_it: 'فهمت', secure_note: 'اتصال آمن — بياناتك الطبية محمية',
    auth_h1: 'مواعيدك وملفك', auth_h2: 'في مكان واحد.', auth_sub: 'احجز، عدّل، وتابع مواعيدك في مجمع توكير الطبي من جوالك.',
    book_cta_title: 'احجز موعدك القادم', book_cta_text: 'اختر الخدمة والطبيب والوقت المتاح في أقل من دقيقة.',
    open_maps: 'الموقع على الخريطة', when_today: 'اليوم', when_tomorrow: 'غداً', when_in_days: 'بعد {0} أيام',
    contact_title: 'مجمع توكير الطبي', contact_sub: 'نسعد بخدمتك',
    inst: {
      ios: { title: 'ثبّت التطبيق على iPhone', s1: 'اضغط زر المشاركة', h1: 'أسفل الشاشة في Safari (أعلاها في iPad)', s2: 'اختر «إضافة إلى الشاشة الرئيسية»', h2: 'مرّر القائمة للأسفل إن لم يظهر الخيار', s3: 'اضغط «إضافة»', h3: 'ستجد أيقونة البوابة على شاشتك الرئيسية' },
      android: { title: 'ثبّت التطبيق على جوالك', s1: 'افتح قائمة المتصفح ⋮', h1: 'أعلى الشاشة بجانب شريط العنوان', s2: 'اختر «تثبيت التطبيق»', h2: 'أو «إضافة إلى الشاشة الرئيسية»', s3: 'اضغط «تثبيت»', h3: 'ستظهر الأيقونة على شاشتك الرئيسية' },
      samsung: { title: 'ثبّت التطبيق على جوالك', s1: 'افتح القائمة ☰', h1: 'أسفل الشاشة في متصفح Samsung', s2: 'اختر «إضافة الصفحة إلى» ثم «الشاشة الرئيسية»', h2: '', s3: 'اضغط «إضافة»', h3: 'ستظهر الأيقونة على شاشتك الرئيسية' },
      'android-firefox': { title: 'ثبّت التطبيق على جوالك', s1: 'افتح قائمة المتصفح ⋮', h1: '', s2: 'اختر «تثبيت»', h2: 'أو «إضافة إلى الشاشة الرئيسية»', s3: 'أكّد الإضافة', h3: '' },
      desktop: { title: 'ثبّت التطبيق على جهازك', s1: 'ابحث عن أيقونة التثبيت في شريط العنوان', h1: 'أو افتح قائمة المتصفح ⋮', s2: 'اختر «تثبيت بوابة المرضى»', h2: 'في Edge: «التطبيقات ← تثبيت هذا الموقع كتطبيق»', s3: 'اضغط «تثبيت»', h3: 'يفتح التطبيق في نافذة مستقلة' },
      'mac-safari': { title: 'أضف التطبيق إلى Dock', s1: 'افتح قائمة «ملف» في Safari', h1: 'أو زر المشاركة في الشريط العلوي', s2: 'اختر «إضافة إلى Dock»', h2: 'متاح في macOS Sonoma وما بعده', s3: 'اضغط «إضافة»', h3: '' },
      unsupported: { title: 'تثبيت التطبيق', text: 'متصفحك الحالي لا يدعم تثبيت التطبيقات. افتح البوابة في Chrome أو Edge أو Safari على الجوال لتثبيتها.' },
    },
    install_btn: 'تثبيت التطبيق', install_later: 'لاحقاً', installed_ok: 'تم تثبيت التطبيق',
    ios_title: 'ثبّت التطبيق على iPhone', ios_open_safari: 'افتح البوابة في متصفح Safari',
    ios_step1: 'اضغط زر المشاركة', ios_step1_hint: 'في أسفل الشاشة (أعلاها في iPad)',
    ios_step2: 'اختر «إضافة إلى الشاشة الرئيسية»', ios_step2_hint: 'مرّر القائمة للأسفل إن لم يظهر الخيار',
    ios_step3: 'اضغط «إضافة»', ios_step3_hint: 'ستجد أيقونة البوابة على شاشتك الرئيسية',
    install_unsupported: 'افتح قائمة المتصفح واختر «تثبيت التطبيق» أو «إضافة إلى الشاشة الرئيسية».',

    // errors (friendly, by kind)
    err: {
      network: 'لا يوجد اتصال بالإنترنت أو تعذّر الوصول للخادم. تحقّق من اتصالك ثم حاول مرة أخرى.',
      timeout: 'استغرق الطلب وقتاً أطول من المعتاد. حاول مرة أخرى بعد لحظات.',
      server: 'حدث خطأ غير متوقع من جهتنا. حاول مرة أخرى، وإن تكرر تواصل مع المجمع.',
      rate: 'محاولات كثيرة خلال وقت قصير. انتظر بضع دقائق ثم حاول مرة أخرى.',
      auth: 'انتهت جلستك. سجّل الدخول مرة أخرى للمتابعة.',
      forbidden: 'لا يمكنك الوصول لهذه البيانات.',
      validation: 'تحقق من البيانات المدخلة ثم حاول مرة أخرى.',
      conflict: 'تغيّرت البيانات أثناء تنفيذ طلبك. حدّث الصفحة وحاول مرة أخرى.',
      load_title: 'تعذّر تحميل البيانات',
    },
    status: {
      Scheduled: 'مؤكد', Waiting: 'قائمة الانتظار', 'waiting attend': 'بانتظار الدخول', Attended: 'تمت الزيارة',
      Cancelled: 'ملغي', Retouch: 'متابعة', 'لم يحضر': 'لم يحضر', Open: 'مفتوح', Pending: 'قيد الانتظار',
    },
  },
  en: {
    portal: 'Patient Portal', language: 'العربية', back: 'Back', next: 'Next', continue: 'Continue', close: 'Close',
    retry: 'Try again', cancel: 'Cancel', save: 'Save', saved: 'Saved', optional: 'optional', loading: 'Loading…',
    call_us: 'Call us', whatsapp_us: 'WhatsApp us', website: 'Main website',
    nav: { home: 'Home', book: 'Book', appointments: 'Appointments', profile: 'Account', doctor: "Today's list" },
    welcome_back: 'Welcome back', login_sub: 'Sign in to manage your appointments and medical file',
    login: 'Sign in', logout: 'Sign out', register: 'New patient registration', no_account: "Don't have an account?",
    have_account: 'Already have an account?', id_no: 'National ID / Iqama number', id_hint: '10 digits starting with 1 or 2',
    mobile: 'Mobile number', mobile_hint: 'e.g. 05XXXXXXXX', password: 'Password', show_password: 'Show password',
    hide_password: 'Hide password', forgot_password: 'Forgot password?',
    fp_title: 'Forgot your password?', fp_sub: "Enter your ID and the email on your file, and we'll send it a link to set a new password.",
    email_on_file: 'Email on your file', fp_send: 'Send the link', fp_sending: 'Sending…',
    fp_sent_title: 'Check your email', fp_sent: "If the details match an account with this email, you'll receive a reset link within a few minutes. The link works once and is valid for 30 minutes. Check your spam folder too.",
    fp_no_email: "No email on your file, or the message didn't arrive? Contact reception to reset your password.", back_to_login: 'Back to sign in', fp_check_details: 'Check the ID number and email address.',
    rp_title: 'Set a new password', rp_sub: "Choose a new password for your account. You'll be signed out on all devices.", rp_save: 'Save password', rp_saving: 'Saving…',
    rp_checking: 'Checking the link…', rp_invalid_title: 'This link no longer works', rp_invalid: 'The link is invalid, has expired or was already used. Request a new one.', rp_new_link: 'Request a new link',
    rp_done_title: 'Password changed', rp_done: 'Sign in now with your ID, mobile number and new password.', rp_weak: 'This password is too easy to guess or does not meet the rules. Choose a stronger one.',
    signing_in: 'Signing in…',
    reg_title: 'Create your portal account', reg_sub: "We start with your ID to check whether you're already our patient",
    reg_step_id: 'ID & mobile', reg_step_details: 'Your details', reg_step_password: 'Password',
    checking: 'Checking…', creating: 'Creating your account…',
    existing_file_title: 'We found your file', existing_file_text: "We won't create a new file — your account will be linked to your existing one.",
    existing_needs_dob: 'To confirm it is you, enter your date of birth as registered with us.',
    new_file_title: 'Welcome to the clinic', new_file_text: 'No file matches this ID. Complete your details to create one.',
    already_registered: 'This ID already has a portal account. Please sign in with your password.',
    choose_password: 'Choose a password', confirm_password: 'Confirm password',
    password_rules: 'At least 6 characters; do not use your ID or mobile number', create_account: 'Create account',
    full_name: 'Full name (as on your ID)', gender: 'Gender', male: 'Male', female: 'Female', date_of_birth: 'Date of birth',
    city: 'City', district: 'District', email: 'Email', choose: 'Choose…', search_district: 'Search district',
    v_required: 'This field is required', v_id: 'Invalid ID/Iqama number — check the 10 digits',
    v_mobile: 'The mobile number must start with 05 and have 10 digits', v_password_len: 'The password must be at least 6 characters',
    v_password_match: "The passwords don't match", v_name: 'Enter your full name (at least 3 letters)', v_dob: 'Enter a valid date of birth',
    v_email: 'Invalid email address', v_list: 'Choose from the list',
    hello: 'Hello, {0}', home_sub: 'How can we help you today?', next_appointment: 'Your next appointment',
    no_next: 'No upcoming appointments', no_next_sub: 'Book your visit in under a minute',
    book_now: 'Book an appointment', view_all: 'View all', quick_actions: 'Quick actions',
    qa_book: 'New appointment', qa_appointments: 'My appointments', qa_profile: 'My profile', qa_call: 'Contact the clinic',
    complete_profile_title: 'Complete your file', complete_profile_text: 'Some required details are missing. Complete them to be able to book.',
    complete_now: 'Complete now',
    step_service: 'Service', step_provider: 'Doctor', step_date: 'Day', step_time: 'Time', step_confirm: 'Confirm',
    categories: 'Categories', all_categories: 'All categories', choose_visit_type: 'Choose the type of visit', visit_types: '{0} types of visit',
    choose_service: 'Which service do you need?', search_service: 'Search services…', popular: 'Most booked', all_services: 'All services', show_all: 'Show all services ({0})',
    choose_provider: 'Choose a doctor', choose_date: 'Choose a day', choose_time: 'Choose a time',
    kind_doctor: 'Doctor', kind_resource: 'Session / device', only_provider: 'This service is provided by {0} only', doctor_services: 'Services by {0}', all_doctors: 'All doctors',
    slots_count: '{0} free', no_slots_day: 'Full', more_days: 'Show more days', morning: 'Morning', evening: 'Evening',
    first_available: 'Earliest available', minutes: '{0} min', confirm_booking: 'Confirm booking', confirm_reschedule: 'Confirm new time',
    booking_for: 'Booking for', review_title: 'Review your appointment', service: 'Service', provider: 'Doctor', date: 'Date', time: 'Time', duration: 'Duration',
    booked_title: 'Your appointment is confirmed', rescheduled_title: 'Your appointment was moved', booked_text: 'Reference {0}',
    add_calendar: 'Add to calendar', view_appointments: 'View my appointments', back_home: 'Back to home',
    slot_just_taken: 'Another patient just booked that time. Please pick another.', live: 'Live',
    rescheduling: 'Rescheduling {0}', no_results: 'No results for "{0}"',
    empty_services_title: 'No services are open for online booking right now',
    empty_services_text: 'You can book by contacting reception directly.',
    booking_closed_title: 'Online booking is paused', booking_closed_text: 'Sorry about that. You can book by contacting us directly.',
    wa_only_title: 'No online appointments', wa_only_text: 'To book with {0}, please contact us on WhatsApp.',
    wa_only_button: 'WhatsApp:', wa_only_badge: 'Booking via WhatsApp only', wa_only_other: 'Choose another doctor',
    no_dates_title: 'No available days in this period', no_dates_text: 'Try a later period or choose another doctor.',
    no_slots_title: 'No free times on this day', no_slots_text: 'Choose another day above.',
    change: 'Change',
    upcoming: 'Upcoming', past: 'Past', empty_upcoming: 'No upcoming appointments', empty_upcoming_sub: 'Appointments you book will show here.',
    empty_past: 'No past appointments', reschedule: 'Reschedule', cancel_appointment: 'Cancel appointment',
    cancel_q: 'Cancel this appointment?', cancel_q_text: '{0} at {1}. This cannot be undone.',
    keep: 'Keep appointment', cancel_done: 'Appointment cancelled', call_to_change: 'Contact the clinic to change it',
    my_profile: 'My profile', personal_info: 'Personal information', account: 'Account', locked_hint: 'Contact reception to change these details',
    complete_profile: 'Complete missing details', app_section: 'App',
    doctor_day: "Today's appointments",
    today: 'Today', prev_day: 'Previous day', next_day: 'Next day', no_appointments_day: 'No appointments on this day',
    set_status: 'Update status', appointments_count: '{0} appointments', now: 'Now',
    install_title: 'Install the portal app', install_text: 'Faster access to your appointments from your home screen — no app store needed.',
    theme_to_dark: 'Switch to dark mode', theme_to_light: 'Switch to light mode', appearance: 'Appearance', appearance_hint: '"Auto" follows your device setting.',
    theme_light: 'Light', theme_dark: 'Dark', theme_system: 'Auto',
    install_close: 'Close', install_cta: 'Install', install_note: 'Free and secure — works just like an app', install_short: 'Install app',
    installed_title: 'The app is installed on this device', installed_text: 'Open the portal from its home-screen icon.', installed_chip: 'Installed',
    got_it: 'Got it', secure_note: 'Secure connection — your medical data is protected',
    auth_h1: 'Your appointments and file', auth_h2: 'in one place.', auth_sub: 'Book, reschedule and follow your visits at 2Care Medical Complex from your phone.',
    book_cta_title: 'Book your next visit', book_cta_text: 'Pick the service, doctor and an open time in under a minute.',
    open_maps: 'Directions', when_today: 'Today', when_tomorrow: 'Tomorrow', when_in_days: 'In {0} days',
    contact_title: '2Care Medical Complex', contact_sub: 'We are happy to help',
    inst: {
      ios: { title: 'Install on iPhone', s1: 'Tap the Share button', h1: 'Bottom of the screen in Safari (top on iPad)', s2: 'Choose "Add to Home Screen"', h2: "Scroll the menu down if you don't see it", s3: 'Tap "Add"', h3: "You'll find the portal icon on your home screen" },
      android: { title: 'Install on your phone', s1: 'Open the browser menu ⋮', h1: 'Next to the address bar', s2: 'Choose "Install app"', h2: 'or "Add to Home screen"', s3: 'Tap "Install"', h3: 'The icon appears on your home screen' },
      samsung: { title: 'Install on your phone', s1: 'Open the menu ☰', h1: 'Bottom bar of Samsung Internet', s2: 'Choose "Add page to" → "Home screen"', h2: '', s3: 'Tap "Add"', h3: 'The icon appears on your home screen' },
      'android-firefox': { title: 'Install on your phone', s1: 'Open the browser menu ⋮', h1: '', s2: 'Choose "Install"', h2: 'or "Add to Home screen"', s3: 'Confirm', h3: '' },
      desktop: { title: 'Install on this computer', s1: 'Look for the install icon in the address bar', h1: 'or open the browser menu ⋮', s2: 'Choose "Install Patient Portal"', h2: 'Edge: "Apps → Install this site as an app"', s3: 'Click "Install"', h3: 'It opens in its own window' },
      'mac-safari': { title: 'Add to Dock', s1: 'Open the Safari "File" menu', h1: 'or the Share button in the toolbar', s2: 'Choose "Add to Dock"', h2: 'Available on macOS Sonoma and later', s3: 'Click "Add"', h3: '' },
      unsupported: { title: 'Install the app', text: "This browser can't install web apps. Open the portal in Chrome, Edge, or Safari on your phone to install it." },
    },
    install_btn: 'Install app', install_later: 'Later', installed_ok: 'App installed',
    ios_title: 'Install on iPhone', ios_open_safari: 'Open the portal in Safari',
    ios_step1: 'Tap the Share button', ios_step1_hint: 'At the bottom of the screen (top on iPad)',
    ios_step2: 'Choose "Add to Home Screen"', ios_step2_hint: "Scroll the menu down if you don't see it",
    ios_step3: 'Tap "Add"', ios_step3_hint: "You'll find the portal icon on your home screen",
    install_unsupported: 'Open your browser menu and choose "Install app" or "Add to Home screen".',
    err: {
      network: "You're offline or the server can't be reached. Check your connection and try again.",
      timeout: 'This is taking longer than usual. Please try again in a moment.',
      server: 'Something went wrong on our side. Please try again; if it keeps happening, contact the clinic.',
      rate: 'Too many attempts in a short time. Wait a few minutes and try again.',
      auth: 'Your session has ended. Please sign in again.',
      forbidden: "You don't have access to this information.",
      validation: 'Please check what you entered and try again.',
      conflict: 'The information changed while we were saving it. Refresh and try again.',
      load_title: "Couldn't load this",
    },
    status: {
      Scheduled: 'Confirmed', Waiting: 'Waitlist', 'waiting attend': 'Checked in', Attended: 'Visited',
      Cancelled: 'Cancelled', Retouch: 'Follow-up', 'لم يحضر': 'No-show', Open: 'Open', Pending: 'Pending',
    },
  },
}

const stored = (() => {
  try {
    return localStorage.getItem('cp_lang')
  } catch {
    return null
  }
})()
// ?lang= (a link from the English / Arabic website) wins over the saved choice and becomes the saved choice.
const requested = (() => {
  try {
    const v = new URLSearchParams(window.location.search).get('lang')
    return v === 'en' || v === 'ar' ? v : null
  } catch {
    return null
  }
})()
if (requested) {
  try {
    localStorage.setItem('cp_lang', requested)
  } catch {
    /* private mode */
  }
}
// boot.lang is already 'ar' / 'en' (www/portal.py); startsWith also covers a raw "en-US" from older shells.
const bootLang = String(getBoot()?.lang || '').toLowerCase().startsWith('en') ? 'en' : 'ar'
export const lang = ref(requested || stored || bootLang)

export function applyLang() {
  document.documentElement.lang = lang.value
  document.documentElement.dir = lang.value === 'ar' ? 'rtl' : 'ltr'
}

export function toggleLang() {
  lang.value = lang.value === 'ar' ? 'en' : 'ar'
  try {
    localStorage.setItem('cp_lang', lang.value)
  } catch {
    /* private mode */
  }
  applyLang()
}

export function t(key, ...args) {
  const value = key.split('.').reduce((o, k) => (o ? o[k] : undefined), messages[lang.value]) ?? key
  return typeof value === 'string' ? value.replace(/\{(\d)\}/g, (_, i) => args[i] ?? '') : value
}

/** Friendly text for any error. Server messages written for users are shown as-is (translated
 *  server-side); anything technical becomes a plain-language message by error kind. */
export function errorText(e) {
  if (e?.userMessage) return e.userMessage
  return t(`err.${e?.kind || 'server'}`)
}

export const statusLabel = (s) => messages[lang.value].status[s] || s
