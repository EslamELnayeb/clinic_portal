# Clinic Portal

Public clinic website, patient booking PWA, doctor day view and employee sign-in for the `clinic` app.

- **Website** (`/`, `/en`, …): Arabic-first, English under `/en`, content managed in the desk (Website & Mobile CMS).
- **Patient portal** (`/portal`): patients register ID-first and sign in with **National ID / Iqama + mobile +
  6-digit PIN** (no SMS). They book, cancel and reschedule appointments, which are written directly to
  `Client Appointment CT`.
- **Doctors** see their day's appointments live (`/portal/doctor/today`).
- **Staff** sign in to the ERP from the website (`/staff`).
- The `clinic` app is never modified: integration is done by calling its functions and via hooks.

## Versions and branches

| Branch / commit | Frappe | Python | Used by |
|---|---|---|---|
| `main`, `frappe-v13` | **13.x** (ERPNext 13) | 3.8+ | 2care.sa bench (`/home/frappe/frappe-bench`, site `site1.local`) |
| `7576f4d` (last Frappe 15 commit) | 15.x | 3.10+ | clinic.syncorehq.com |

`main` is the Frappe 13 backport. A Frappe 15 bench must **not** pull `main`: pin it to `7576f4d` or a
v15 branch. [Frappe 13 notes](#frappe-13-notes) lists what differs.

On the 2care.sa bench, `2care.sa`, `erp.2care.sa` and `2care.wajihah.sa` are symlinks to `site1.local`: one
site, one database, all production.

## Install

```bash
cd /home/frappe/frappe-bench
./env/bin/pip install -e apps/clinic_portal
echo clinic_portal >> sites/apps.txt                       # keep a trailing newline in apps.txt
bench --site <site> install-app clinic_portal              # take a backup first
bench --site <site> clear-cache
bench build --app clinic_portal                            # links public/ into sites/assets
supervisorctl restart frappe-bench-web: frappe-bench-workers:   # running workers cannot import a new app
```

`install-app` marks every patch as done without running it, so `after_install` runs the idempotent seed
patches itself (CMS, English content, Care Navigator, default booking service).

Then in the desk:

1. **Clinic Portal Settings**: check lead source / customer group / territory / company / country and
   **Enable Self-Registration**. Tick **Enable Online Booking** once doctors are set up. Until then, every
   booking button on the website opens WhatsApp (or a phone call).
2. **Website and Mobile Settings → Website URL**: the public address, e.g. `https://2care.sa`. Canonical,
   hreflang, `og:url` / `og:image` and the sitemap use it. The site's `host_name` stays the ERP address.
3. **Portal Doctor Profile**: one per public doctor, with display name, photo and the services offered online.
4. Doctors who should use `/portal/doctor/today` need `Doctor.user_id` set and the `Doctor` role.

## Build the patient portal (frontend)

The PWA (Vue 3 + Vite + Tailwind, `frontend/`) needs **Node 20**. Frappe 13 itself runs on the system
Node 12, so use a separate Node for this build only:

```bash
cd apps/clinic_portal/frontend
export PATH=$HOME/.local/node20/bin:$PATH        # portable Node 20 from nodejs.org
npx --yes yarn@1.22.22 install
npx --yes yarn@1.22.22 build                     # → clinic_portal/public/frontend + www/portal.html
```

The build output is gitignored, so it has to be rebuilt on the server after every frontend change. The
public website (`public/website/*`) needs no build: assets are cache-busted by file time.

## Deploy a change

```bash
# frontend changed: build as above
bench --site <site> reload-doc <module> doctype <doctype>           # a DocType JSON changed
bench --site <site> clear-cache                                     # hooks.py or www/ pages changed
supervisorctl restart frappe-bench-web: frappe-bench-workers:       # Python changed (few seconds of downtime)
```

## Tests

`bench run-tests` fails on Frappe 13 before reaching this app: ERPNext's `before_tests` hook runs its setup
wizard. Run the modules with `unittest` inside a Frappe connection instead. These modules roll back
everything:

```bash
cd sites && ../env/bin/python - <<'EOF'
import unittest, frappe
frappe.init(site="site1.local"); frappe.connect(); frappe.set_user("Administrator"); frappe.flags.in_test = True
mods = ["test_national_id", "test_phone", "test_slots", "test_booking_rules", "test_care_navigator", "test_service_groups"]
unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromNames([f"clinic_portal.tests.{m}" for m in mods]))
frappe.db.rollback()
EOF
```

`test_booking`, `test_registration` and `tests/concurrency.py` commit records: run them on a staging copy
only, never on production.

## Structure

| URL | What | Files |
|---|---|---|
| `/` | Home | `www/clinic_home.*` (ERPNext 13 owns `home`) |
| `/about`, `/contact` | About, contact | `www/clinic_about.*`, `www/clinic_contact.*` (route rules; Frappe owns `about` / `contact`) |
| `/services`, `/doctors`, `/book` | Services explorer, doctor cards, quick booking | `www/services.*`, `www/doctors.*`, `www/book.*` |
| `/staff` | Employee sign-in to the ERP | `www/staff.*`, `api/staff.py` |
| `/en`, `/en/…` | English versions of all of the above | `website_route_rules` in `hooks.py` |
| `/portal/*` | Patient PWA: Login, Register, Dashboard, Book, Appointments, Profile | `frontend/`, served by `www/portal.*` |
| `/portal/doctor/today` | Doctor day view | `frontend/src/pages/DoctorDay.vue`, `api/doctor.py` |
| `/sitemap.xml` | Clinic pages in Arabic + English with hreflang | `www/sitemap.*` |
| 404 / 403 / 500 | Branded error pages (see below) | `www/404.*`, `www/message.*`, `www/error.*` |

Website pages extend `templates/clinic/base.html` (sticky header, mobile menu sheet, footer).
`clinic_portal/website.py` builds the shared context (`build_context`). Shared partials:
`templates/clinic/{icons,macros,why,steps}.html`. Assets: `public/website/{site.css,theme.js,core.js}` plus one JS
file per page.

### Arabic / English

Arabic is at `/`, `/about` …, English at `/en`, `/en/about` …. `build_context` takes the language from the
URL and sets `frappe.local.lang`. Templates keep Arabic as the source text and call `t("…")`. English
strings live in `website_i18n.EN`; a missing one falls back to the Arabic. Page content uses the CMS English
fields, falling back to Arabic when empty.

Frappe 13 keys its page cache by route plus *browser* language, not URL language, so `/about` and
`/en/about` would serve each other's copy. Website pages are therefore **never page-cached**
(`context.no_cache = 1`); the CMS data itself stays cached in Redis.

English pages link to `/portal?lang=en`. The portal's language comes from `?lang=`, then the saved choice,
then the browser's first two letters (Frappe 13 reports e.g. `en-US`). The shell's `lang` / `dir` are
rendered on the server.

### Error pages

`www/404`, `www/message` (Frappe's generic message page, also used for 403 "Not Permitted") and
`www/error` (500) replace Frappe's own pages for the **whole site**, desk messages included. Frappe 13
looks pages up app by app with `frappe` last, so these win.

- They use the website layout, in the URL's language. Message pages follow the language Frappe translated
  the message into.
- A guest opening `/app` gets a 403 page whose sign-in button goes to `/staff`. After sign-in, the desk
  reopens the requested page (`session_last_route`).
- 500 pages use a bare layout (`templates/clinic/bare.html`) that needs no database. The traceback goes
  to `logs/web.error.log`, never to the visitor.
- Shared code: `clinic_portal/error_pages.py`, `templates/clinic/error_card.html`.

### Website speed

- Header links are prerendered on hover/touch (Speculation Rules, Chromium browsers).
- Images below the fold use `loading="lazy"` + `decoding="async"` with size hints.
- Sections below the first screen use `.lazy-sec` (`content-visibility:auto`).
- The before/after comparison (`ba.js`) loads only when that section approaches the screen.

## Registration and login (no SMS)

| Step | Endpoint | Result |
|---|---|---|
| 1. ID-first check | `POST auth.check_id(id_no, mobile)` | `registered` → sign in · `existing` (+`needs_dob`) → confirm DOB + choose PIN · `new` → full form · error `ContactReception` when the ID exists with another mobile |
| 2. Register | `POST auth.register(id_no, mobile, pin, full_name?, gender?, date_of_birth?, city?, district?, email?)` | Reuses the Customer (ID match → else legacy file with the same mobile and DOB/name) or creates one; creates a **Website User** (role Portal Patient, PIN = password); signs in; returns `missing` profile fields |
| 3. Login | `POST auth.login(id_no, mobile, pin)` | Signs in the Website User linked to that ID |
| 4. Complete profile | `GET patient.get_profile` / `POST patient.complete_profile(...)` | Pre-filled from the Customer; only empty fields (and email) are editable |

**Deduplication:**
- Registrations of one ID are serialised with a MariaDB named lock (`GET_LOCK`), and the Customer lookup
  runs inside it. `Portal Patient Link.id_no` and `.user` are unique keys.
- When several Customers share an ID, the one whose mobile matches and was visited last is used. The link is
  then flagged **Needs Review** for reception to merge (filter *Portal Patient Link → Needs Review*).

**Security:**
- 5 wrong attempts lock an ID for 15 minutes, and every guest endpoint has a per-IP rate limit.
- Portal users cannot use the standard `/login`.
- Reception resets a PIN from the desk (User → Set New Password).
- See [Known issues](#known-issues) for open findings.

**Forgot password** (`clinic_portal/password_reset.py`, pages `ForgotPassword.vue` / `ResetPassword.vue`):

| Step | Endpoint | Result |
|---|---|---|
| 1. Request | `POST auth.request_password_reset(id_no, email, lang)` | Always `{ok: true}`. A background job emails a link, but only when the ID belongs to a patient account and the email equals `Customer.email` on file (the typed email is never used as a destination). |
| 2. Email | — | `<Website URL>/portal/reset-password?token=…`, Arabic + English, valid 30 min, single use |
| 3. Check link | `POST auth.check_reset_token(token)` | `{valid}` |
| 4. Reset | `POST auth.reset_password(token, new_password)` | Same password rules as registration; Frappe `update_password` signs the account out on every device; the patient then signs in on `/portal/login` |

- **Token:** only its SHA-256 is stored, in Redis, for 30 minutes. A new request replaces the account's previous
  link, and the link is deleted atomically when used.
- **Limits:**
  - 5 requests per IP per 15 minutes;
  - 3 emails per ID per hour (extra requests are dropped silently);
  - 20 link checks and 10 resets per IP per 10 minutes.
- **No email on file:** the page always tells the patient to contact reception (call / WhatsApp), so nothing
  reveals whether an account or email exists. Reception sets a new password in the desk (User → Set New
  Password).

**Employee portal (`/staff`):** drives Frappe's own `LoginManager` step by step and only lets enabled
**System Users** in. Forced password reset and two-factor are honoured, and the result is the standard Frappe
session.

## Booking catalog

`catalog.py` learns services ↔ providers from the last 365 days of `Client Appointment CT` (≥ 3 visits),
limited to enabled Doctors with a Physician Schedule.

- Names starting with "Dr." are doctors; others (LASER, Room 14 …) are rooms or devices.
- Spelling variants of the same service are merged.
- **Portal Doctor Profile** overrides per provider: hide, Arabic name, photo, title, own services, provider
  type.

The catalog is stored in Redis and in Clinic Portal Settings. It is rebuilt hourly by the scheduler
(`scheduler_events`), and in the background when a Doctor, Services or profile changes, so patients never
wait for the ~7 s build. Appointment changes are pushed over socket.io to the patient and the doctor; the PWA
also polls (30 s slots, 60 s lists). Polling is needed because the clinic app's `update_status()` writes with
`db.set_value`, which skips doc hooks.

## PWA

- Manifest: `GET /api/method/clinic_portal.api.pwa.manifest` (scope / start_url `/portal`).
- Service worker: `GET /api/method/clinic_portal.api.pwa.service_worker` (`Service-Worker-Allowed: /portal`).
- The API is network-only (no patient data cached); navigations get an offline page.
- An install button appears when the browser offers `beforeinstallprompt`. iOS gets a step-by-step sheet. The
  button is hidden once the app is installed.

## Website & Mobile CMS

All public content is managed in the desk: workspace **Website & Mobile** (module *Clinic Website*).

| DocType | Holds |
|---|---|
| Website and Mobile Settings (single) | clinic name, **Website URL**, logo, favicon, colours, website / mobile on-off, **Sections** (per website / mobile, row order), page switches |
| Website Content (single) | hero, about, vision, mission, values, "why us", booking steps (Arabic required, English optional) |
| Contact Information (single) | phone, WhatsApp, email, emergency, address, maps link, hours, **social links**: the single source (the portal and PWA read it too) |
| Website Service / Website Doctor / Website Before After | published lists: enabled, show on website, show on mobile, display order |

**Roles:**
- **Clinic Content Manager:** everything.
- **Clinic Content Editor:** content only; settings and contact are read-only; no delete.
- Neither role gets access to Doctor, Customer or appointments. The Clinic Doctor picker uses
  `cms.doctor_link_query`.

**Images:** before/after photos need the patient-consent box and must be public files. Big uploads are
resized to 1600 px on save. Invisible characters pasted with text (word joiner, zero-width space, BOM) are
stripped.

`clinic_portal/cms.py` builds the content: allow-listed fields, cached per platform + language, cleared on
every save. The website renders it server-side (`website.py` escapes it once for HTML). Apps use the public
API:

    GET /api/method/clinic_portal.api.content.get_site_content?platform=mobile&lang=en[&if_version=<version>]
    get_settings | get_homepage | get_contact | get_services[&category=] | get_service?slug= |
    get_doctors[&service=] | get_doctor?slug= | get_before_after

Text is plain (clients escape it for their own UI), image links are absolute, and empty English falls back
to Arabic.

The website CTAs deep-link into the booking flow: `/portal/book?q=<search>&group=dental|derma&doctor=<Doctor>`.
The hero 3D (WebGL) falls back to an SVG tooth when there's no GPU, on slow devices, or with reduced motion.
Force it for testing with `/?gl=force`.

## Care Navigator (guided booking)

Phases 0 (data readiness) and 1 (booking a known service through a category's Booking Items) are in place.
Until a category has enabled Booking Items, patients see the plain flow.

- `/book` shows a "Type of visit" step when a category has several items, and hands off to
  `/portal/book?item=<Booking Item>&ch=web`.
  - `get_available_dates`, `get_slots`, `patient.book` and `patient.reschedule` accept an optional
    `booking_item`, checked server-side: enabled for the channel, same service, eligible doctor.
  - Appointments record Booking Channel (Website / Portal), Booking Path and Service Category.
- **Desk → Online Booking** (role *Online Booking Manager*):
  - Booking Reasons (tree).
  - Service Categories (Website Service → *Booking Items*).
  - Doctor Coverage (Portal Doctor Profile → *Service Categories Covered*; also the button on the Doctor
    form).
  - Clinic Portal Settings, and the **Online Booking Coverage** report.
- **Booking Reasons** are navigation only, never a diagnosis.
  - A reason can only be enabled after clinical sign-off (Review Status = Approved).
  - The Booking Reason field on `Client Appointment CT` is permlevel 1: customer service (خدمات عملاء)
    cannot read it.
  - It must never be put in WhatsApp / SMS / email templates or analytics.

## Frappe 13 notes

The app was written for Frappe 15. The backport changed:

| Area | Frappe 15 | Frappe 13 (this branch) |
|---|---|---|
| Type hints | evaluated | `from __future__ import annotations` in every module |
| Cache | `frappe.cache.x` | `frappe.cache().x` |
| Singles | `db.set_single_value`; ordered `get_value` lists | `db.set_value(dt, None, …)`; `get_value(…, as_dict=True)` (v13 returns table order) |
| Background jobs | `enqueue(job_id=, deduplicate=)` | plain `enqueue`, skipped when already queued |
| Realtime | website room, socket.io 4 | site room, `socket.io-client` 2.x, default namespace |
| Website language | `before_request` hook + page cache | language set in `build_context`, no page cache |
| Home page | `www/home` | `www/clinic_home` (ERPNext 13 owns `home`) |
| DocTypes | Tab Break, Autocomplete, v15 workspaces | Section Break, Link (`Website Doctor.doctor`), v13 workspace JSON |
| Tests | `FrappeTestCase` | `clinic_portal.tests.FrappeTestCase` (unittest + rollback) |
| Pillow | `Image.Resampling` | falls back to `Image.LANCZOS` (Pillow 8) |
| Staff login | `disable_user_pass_login`, `User._reset_password` | setting checked only if it exists; `User.reset_password` |

## Known issues

From the October 2026 audit, still open:

**Registration (high):**
- Linking an existing patient file needs no proof beyond ID + mobile on file (when the file has no date of
  birth), or mobile + exact name for legacy files. The legacy path also writes the entered ID onto the file.
- Fake patients can be mass-registered.
- Fix: verify the mobile by SMS OTP, or send these matches to reception for approval. Until then, consider
  switching **Enable Self-Registration** off.

**Accounts (medium):**
- `auth.check_id` reveals whether an ID belongs to a patient.
- The `/staff` IP limit trusts `CF-Connecting-IP`, but the site isn't behind Cloudflare.
- Patient passwords can be guessed through `/api/method/login`. The hook blocks the session, but only after
  the password check, and Frappe's `allow_login_after_fail` is 0.
- The per-ID lockout can be triggered by anyone who knows the ID.

**Configuration:** `developer_mode: 1` in production sends tracebacks to guests. It is now safe to turn off.

**Realtime:** the `clinic_portal:slots_changed` event reaches nobody. `realtime.py` passes `room=` explicitly,
and Frappe 13 rewrites any explicit room into a chat room. Open booking screens only notice a taken slot on
their next poll. Fix: drop the `room=` argument (the default is the site room).

**Minor:**
- Server error texts in the PWA can show in the wrong language.
- The focus outline and some text colours are below WCAG contrast.

## Rollback

Take a backup first (`bench --site <site> backup`), then:

```bash
bench --site <site> uninstall-app clinic_portal --yes   # drops this app's DocTypes and roles; disables portal users
./env/bin/pip uninstall -y clinic_portal && sed -i '/^clinic_portal$/d' sites/apps.txt
bench --site <site> clear-cache
supervisorctl restart frappe-bench-web: frappe-bench-workers:
```

Customers and appointments created through the portal stay: they are normal clinic records. IDs written to
legacy files are listed in each Customer's comments.
