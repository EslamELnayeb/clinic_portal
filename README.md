# Clinic Portal

Patient booking PWA and doctor day view for the `clinic` app (clinic.syncorehq.com).

- Patients register ID-first and sign in with **National ID / Iqama + mobile + 6-digit PIN**
  (no SMS), then book / cancel / reschedule appointments written directly to `Client Appointment CT`.
- Doctors see their day's appointments live.
- The `clinic` app is never modified: integration is done by calling its functions and via hooks.

See `docs/` (or the implementation plan) for the data model, API and deployment notes.

## Install (staging first — never straight to production)

```bash
cd /home/frappe/syncorehq_crm
./env/bin/pip install -e apps/clinic_portal && echo clinic_portal >> sites/apps.txt   # once per bench
bench --site clinic-staging.syncorehq.com install-app clinic_portal
bench build --app clinic_portal            # never a bare `bench build` on the shared bench
cd apps/clinic_portal/frontend && yarn && yarn build      # rebuilds public/frontend + www/portal.html
bench --site clinic-staging.syncorehq.com run-tests --app clinic_portal
```

Then in the desk:

1. **Clinic Portal Settings**: check lead source / customer group / territory / company / country,
   **Enable Self-Registration** (on by default), then tick **Enable Online Booking** when doctors are set up.
2. **Portal Doctor Profile**: one per public doctor, with display name, photo and the services offered online.
3. Doctors who should use `/portal/doctor/today` need `Doctor.user_id` set and the `Doctor` role.

Routes: `/portal/` (home), `/portal/book`, `/portal/appointments`, `/portal/doctor/today`.

## Race-test (staging)

```bash
bench --site clinic-staging.syncorehq.com execute clinic_portal.tests.concurrency.run --kwargs "{...}"
```

## Notes

- Clinic's `update_status()` and `ClientAppointmentCT.save()` (existing docs) write with `db.set_value`,
  which skips doc hooks — the PWA therefore also polls (30 s slots, 60 s lists) besides socket.io.
- Brand colours: `frontend/src/theme/tokens.css` (placeholders until the 2Care palette is supplied).

## Registration & login (no SMS)

| Step | Endpoint | Result |
|---|---|---|
| 1. ID-first check | `POST auth.check_id(id_no, mobile)` | `registered` → sign in · `existing` (+`needs_dob`) → confirm DOB + choose PIN · `new` → full form · error `ContactReception` when the ID exists with another mobile |
| 2. Register | `POST auth.register(id_no, mobile, pin, full_name?, gender?, date_of_birth?, city?, district?, email?)` | Reuses the Customer (ID match → else legacy file with same mobile and DOB/name) or creates one; creates a **Website User** (role Portal Patient, PIN = password); signs in; returns `missing` profile fields |
| 3. Login | `POST auth.login(id_no, mobile, pin)` | Signs in the Website User linked to that ID |
| 4. Complete profile | `GET patient.get_profile` / `POST patient.complete_profile(...)` | Pre-filled from the Customer; only empty fields (and email) are editable |

Deduplication: registrations of one ID are serialised with a MariaDB named lock (`GET_LOCK`), the
Customer lookup runs inside it, and `Portal Patient Link.id_no` / `.user` are unique keys. When several
Customers share an ID (397 IDs in the data), the one whose mobile matches and was visited last is used and
the link is flagged **Needs Review** for reception to merge. Filter *Portal Patient Link → Needs Review*.

Security: 5 wrong attempts lock an ID for 15 min; per-IP rate limits on every guest endpoint; nothing
personal is returned before ID + mobile (+ date of birth when on file) are proven; portal users cannot use
the standard `/login`; reception resets a PIN from the desk (User → Set New Password).

## Rollback

```bash
bench --site clinic.syncorehq.com uninstall-app clinic_portal --yes   # drops our DocTypes, role; disables portal users
./env/bin/pip uninstall -y clinic_portal && sed -i '/^clinic_portal$/d' sites/apps.txt
sudo supervisorctl restart syncorehq_crm-web: syncorehq_crm-workers:
```
Customers and appointments created through the portal stay (they are normal clinic records); IDs written to
legacy files are listed in each Customer's comments.

## 0.2 — structure

| URL | What |
|---|---|
| `/`, `/about`, `/services`, `/doctors`, `/book`, `/contact` | Public website (multi-page, see below) |
| `/portal` | Patient PWA (Vue, `frontend/`) — opens on **Login**; Register, Dashboard, Book, Appointments, Profile |
| `/portal/doctor/today` | Doctor day view (desk users with the Doctor role) |

**Booking catalog** (`catalog.py`): services ↔ providers are learned from the last 365 days of
`Client Appointment CT` (≥ 3 visits), limited to enabled Doctors with a Physician Schedule. Names
starting with "Dr." are doctors, others (LASER, Room 14 …) rooms/devices. Spelling variants of the
same service are merged. **Portal Doctor Profile** overrides per provider (hide, Arabic name, photo,
title, own services, provider type). The catalog is stored in redis + Clinic Portal Settings and
rebuilt hourly by the scheduler — patients never wait for the ~7 s build.

**PWA**: manifest `GET /api/method/clinic_portal.api.pwa.manifest` (scope/start_url `/portal`),
service worker `GET /api/method/clinic_portal.api.pwa.service_worker` (`Service-Worker-Allowed: /portal`),
API is network-only (no patient data cached), offline page for navigations. Install button when
the browser offers `beforeinstallprompt`; step-by-step sheet on iOS; hidden once installed.

**Login performance**: portal sessions skip `LoginManager.setup_boot_cache()` and the desk
`home_page` computation in `set_user_info()` (desk-only work, 6–10 s on this database for a new
user). Login/register return the new CSRF token so the SPA continues without a page reload.

**Website speed**: public pages are served from Frappe's page cache (~50 ms instead of ~300 ms); every CMS
save, Clinic Portal Settings save and the hourly catalog refresh drop it (`cms.clear_cache`). /staff is never
cached. Header links are prerendered on hover/touch (Speculation Rules, Chromium browsers).
Lazy loading: images below the fold use `loading="lazy"` + `decoding="async"` with size hints; sections below the
first screen use `.lazy-sec` (`content-visibility:auto`, rendered only when near the viewport); the before/after
comparison code (`ba.js`) and its drawings/photos load only when that section approaches the screen. After deploying
CSS/JS changes run `bench --site <site> clear-website-cache` so cached pages pick up the new asset versions.

**Deploy a change** (no downtime):
```bash
cd apps/clinic_portal/frontend && yarn build            # frontend
bench --site clinic.syncorehq.com reload-doc clinic_portal doctype <doctype>   # if a DocType changed
kill -HUP $(pgrep -f "gunicorn -b 127.0.0.1:8002" -o)  # graceful web reload (python changes)
```
(`bench migrate` currently stops at an unrelated ERPNext v16 patch — see the bench notes.)

## Public website

Pages (all extend `templates/clinic/base.html`: sticky header, mobile menu sheet, compact footer):

| Route | Files | Page JS |
|---|---|---|
| `/` | `www/home.*` | `home.js` (WebGL hero only here) |
| `/about` | `www/clinic_about.*` (route rule; frappe owns `www/about`) | — |
| `/services` | `www/services.*` — explorer (`#svc-N` deep links), derma (`#derma`), before/after (`#smile`) | `services.js` |
| `/doctors` | `www/doctors.*` — cards (`#dr-<slug>`) | — |
| `/book` | `www/book.*` — quick booking → `/portal/book` | `book.js` |
| `/contact` | `www/clinic_contact.*` (route rule; frappe owns `www/contact`) | — |
| `/staff` | `www/staff.*` — employee portal | `staff.js` |

Shared: `clinic_portal/website.py` (content + `build_context`), `templates/clinic/{icons,macros,why,steps}.html`,
`public/website/{site.css,theme.js,core.js}`. No build step; assets are cache-busted by file time.
Old one-page links (`/#services`, `/#book`, …) redirect to their pages. After changing `hooks.py` run
`bench --site <site> clear-cache`.

### Arabic / English (0.5)

Arabic at `/`, `/about` …; English at `/en`, `/en/about` … (`website_route_rules`). `website_i18n.set_request_language`
(before_request) sets the language from the URL, so each language has its own page cache. Templates keep Arabic
as the source text and call `t("…")`; English strings live in `website_i18n.EN` (a missing one falls back to the
Arabic). Page content uses the CMS English fields (empty English falls back to Arabic). Flag switch in the header,
the mobile menu and the footer; it keeps the current section, and the patient portal follows the chosen language.

### Website & Mobile CMS (0.4)

All public content is managed in the desk: workspace **Website & Mobile** (module *Clinic Website*).

| DocType | Holds |
|---|---|
| Website and Mobile Settings (single) | clinic name, logo, favicon, colours, website / mobile on-off, **Sections** (per website / mobile, row order), page switches |
| Website Content (single) | hero, about, vision, mission, values, "why us", booking steps (Arabic required, English optional) |
| Contact Information (single) | phone, WhatsApp, email, emergency, address, maps link, hours, **social links** — single source (patient portal + PWA read it too) |
| Website Service / Website Doctor / Website Before After | published lists: enabled, show on website, show on mobile, display order |

Roles: **Clinic Content Manager** (everything) and **Clinic Content Editor** (content; settings and contact read-only,
no delete). Neither gets access to Doctor, Customer or appointments; the doctor picker uses `cms.doctor_options`.
Before/after photos need the patient-consent box, are never published without it, and must be public files; big
uploads are resized to 1600 px on save.

`clinic_portal/cms.py` builds the content (allow-listed fields, cached per platform + language, cleared on every
save). The website renders it server-side (`website.py` escapes it once for HTML); apps use the public API:

    GET /api/method/clinic_portal.api.content.get_site_content?platform=mobile&lang=en[&if_version=<version>]
    get_settings | get_homepage | get_contact | get_services[&category=] | get_service?slug= |
    get_doctors[&service=] | get_doctor?slug= | get_before_after

Text is plain (clients escape for their own UI); image links are absolute; empty English falls back to Arabic.
Setup / migration of the old hard-coded content: patch `v0_4.setup_cms` (idempotent; also run by `after_install`).

**Doctor photos and the footer logo lockup** are embedded in `2care-dental.html`. Import them once:

    env/bin/python apps/clinic_portal/tools/import_reference_assets.py /path/to/2care-dental.html

Until then each doctor card shows a branded monogram (no broken images). No restart needed.

Website CTAs deep-link into the live booking flow: `/portal/book?q=<search>&group=dental|derma&doctor=<Doctor>`.
The hero 3D (WebGL) falls back to an SVG tooth without a GPU, on slow devices, or with reduced motion (static frame).
Force it for testing with `/?gl=force`.

## Care Navigator (guided booking), v0.6

Phase 0 (data readiness) and Phase 1 (booking a known service through a category's Booking Items)
are in place. Until a category has enabled Booking Items, patients see exactly the old flow.

- Phase 1: `/book` shows a "Type of visit" step when a category has several items and hands off
  to `/portal/book?item=<Booking Item>&ch=web` (q/group/doctor still work for one release). The
  PWA lists categories above the service list. `get_booking_catalog` returns `categories`;
  `get_available_dates`, `get_slots`, `patient.book` and `patient.reschedule` accept an optional
  `booking_item` (checked server-side: enabled for the channel, same service, eligible doctor;
  417 otherwise). An item's duration keeps the doctor's slot grid and needs continuous free
  working time. Appointments record Booking Channel (Website / Portal), Path and Category.
  The Website Service form has *Online Booking → Suggest Booking Items*.

- **Desk → Online Booking** (role *Online Booking Manager*): Booking Reasons (tree), Service
  Categories (Website Service → *Booking Items*), Doctor Coverage (Portal Doctor Profile →
  *Service Categories Covered*; also the *Online Booking Coverage* button on the Doctor form),
  Clinic Portal Settings (guided booking switch, coverage source, urgent / not-offered texts,
  duplicate clinic services) and the **Online Booking Coverage** report.
- Booking Reasons are navigation only (no diagnosis). A reason can only be enabled after clinical
  sign-off (Review Status = Approved); the starter tree is seeded as Draft and disabled.
- Doctor coverage source defaults to *Curated then History*: a doctor with empty coverage tables
  keeps the services learned from appointment history (`navigator.py`).
- `Client Appointment CT` gets read-only fields *Booking Channel*, *Booking Path*, *Service
  Category* and *Booking Reason*. Booking Reason is permlevel 1: System Manager, Healthcare
  Administrator, Doctor, Physician, طبيب and موظف استقبال can read it; خدمات عملاء cannot. It must
  never be put in WhatsApp/SMS/email templates or analytics.
- Deploy: `clinic_portal.patches.v0_6.care_navigator_setup` (idempotent), run like the earlier
  patches (reload-doc style; see the note on `bench migrate` above).
