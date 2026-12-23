/* 2Care website — shared by every page: theme, sticky header, mobile menu, reveal-on-scroll.
   Page features live in their own files (home.js, services.js, book.js, staff.js). No dependencies. */
(function () {
  "use strict";
  var root = document.documentElement;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (id) { return document.getElementById(id); };
  var EN = root.lang === "en";

  // First paint: headline + hero chips animate in.
  setTimeout(function () { root.classList.add("ready"); }, 30);

  // Old one-page links (/#services, /#book …) → their pages.
  var LEGACY = { "#about": "/about", "#why": "/about", "#services": "/services", "#smile": "/services#smile", "#doctors": "/doctors",
    "#how": "/book", "#book": "/book", "#contact": "/contact" };
  if (!EN && document.body.classList.contains("pg-home") && LEGACY[location.hash]) { location.replace(LEGACY[location.hash]); return; }

  // Language: the patient portal (same origin) follows the website language the visitor is using, and the
  // switch keeps the section the visitor is looking at (e.g. /services#svc-veneers ↔ /en/services#svc-veneers).
  try { localStorage.setItem("cp_lang", EN ? "en" : "ar"); } catch (e) { /* private mode */ }
  document.querySelectorAll("[data-lang-switch]").forEach(function (a) {
    a.addEventListener("click", function () { if (location.hash) a.href = a.href.split("#")[0] + location.hash; });
  });

  // ---------------------------------------------------------------------------
  // Analytics (GA4 + GTM, loaded by analytics_head.html only when enabled in Clinic Portal Settings).
  // Cookie banner: the choice is kept in localStorage cp_consent (shared with the patient portal) and
  // passed to Google Consent Mode. cpTrack() sends generic events only: never names, IDs, phones,
  // services or doctors.
  // ---------------------------------------------------------------------------
  var CONSENT_KEYS = ["ad_storage", "ad_user_data", "ad_personalization", "analytics_storage"];
  window.cpTrack = function (event, params) {
    if (typeof window.gtag !== "function") return; // analytics off
    var p = { language: EN ? "en" : "ar", page_type: (document.body.className.match(/\bpg-([\w-]+)/) || [])[1] || "" };
    for (var k in params || {}) p[k] = params[k];
    window.gtag("event", event, p); // GA4
    var dl = { event: event }; for (var k2 in p) dl[k2] = p[k2];
    window.dataLayer.push(dl); // GTM custom-event triggers (e.g. Google Ads conversions)
  };
  var consent = $("consent");
  if (consent && typeof window.gtag === "function") {
    var setConsent = function (value) {
      try { localStorage.setItem("cp_consent", value); } catch (e) { /* private mode: asked again next visit */ }
      var c = {}; CONSENT_KEYS.forEach(function (k) { c[k] = value; });
      window.gtag("consent", "update", c);
      consent.hidden = true;
    };
    consent.addEventListener("click", function (e) {
      var b = e.target.closest && e.target.closest("[data-consent]");
      if (b) setConsent(b.getAttribute("data-consent"));
    });
    document.querySelectorAll("[data-consent-open]").forEach(function (b) {
      b.addEventListener("click", function () { consent.hidden = false; var f = consent.querySelector("button"); if (f) f.focus(); });
    });
  }
  // Contact and "book online" clicks (links open apps / the portal, so the event is sent on click).
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a) return;
    var href = a.getAttribute("href") || "";
    var channel = /^tel:/.test(href) ? "phone" : /^mailto:/.test(href) ? "email" : /^https:\/\/wa\.me\//.test(href) ? "whatsapp" : "";
    if (channel) window.cpTrack("contact_click", { channel: channel });
    else if (/^\/portal(\/|$)/.test(href)) window.cpTrack("cta_click", { target: "portal" });
  }, true);

  // ---------------------------------------------------------------------------
  // Navigation feedback: a click on a site link shows progress at once and marks the tab, and repeat
  // clicks on the same link are ignored (a second click would restart the request and feel "stuck").
  // ---------------------------------------------------------------------------
  var pendingHref = null, pendingTimer = 0;
  function endNav() { pendingHref = null; clearTimeout(pendingTimer); root.classList.remove("navigating"); document.querySelectorAll("a.pending").forEach(function (a) { a.classList.remove("pending"); }); }
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (a.target && a.target !== "_self" || a.hasAttribute("download")) return;
    var url = new URL(a.href, location.href);
    if (url.origin !== location.origin || /^\/(api|files|assets)\//.test(url.pathname)) return;
    if (url.pathname === location.pathname && url.search === location.search) return; // same page (hash links)
    if (pendingHref === url.href) { e.preventDefault(); return; }
    endNav();
    pendingHref = url.href;
    root.classList.add("navigating");
    if (a.closest(".mainnav, .sheet-nav")) a.classList.add("pending");
    pendingTimer = setTimeout(endNav, 10000); // a failed/cancelled navigation never leaves the page "busy"
  });
  window.addEventListener("pageshow", endNav); // back/forward cache restores the old page

  // ---------------------------------------------------------------------------
  // Mobile menu: a sheet under the header + scrim. Esc / scrim / link closes it.
  // ---------------------------------------------------------------------------
  var hdr = $("hdr"), sheet = $("sheet"), scrim = $("scrim"), menuBtn = $("menuBtn");
  function setMenu(open) {
    if (!sheet || !menuBtn) return;
    if (open) { sheet.hidden = false; scrim.hidden = false; void sheet.offsetWidth; }
    hdr.classList.toggle("menu-open", open);
    menuBtn.setAttribute("aria-expanded", String(open));
    menuBtn.setAttribute("aria-label", open ? (EN ? "Close menu" : "إغلاق القائمة") : (EN ? "Open menu" : "فتح القائمة"));
    document.body.classList.toggle("locked", open);
    if (!open) {
      var done = function () { if (!hdr.classList.contains("menu-open")) { sheet.hidden = true; scrim.hidden = true; } };
      if (reduce) done(); else setTimeout(done, 280);
      if (sheet.contains(document.activeElement)) menuBtn.focus();
    } else {
      var first = sheet.querySelector("a,button"); first && first.focus({ preventScroll: true });
    }
  }
  if (sheet && menuBtn) {
    menuBtn.addEventListener("click", function () { setMenu(!hdr.classList.contains("menu-open")); });
    scrim.addEventListener("click", function () { setMenu(false); });
    sheet.querySelectorAll("a").forEach(function (a) { a.addEventListener("click", function () { setMenu(false); }); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && hdr.classList.contains("menu-open")) setMenu(false); });
    window.matchMedia("(min-width: 1181px)").addEventListener("change", function (e) { if (e.matches) setMenu(false); });
    window.TwoCareMenu = setMenu;
    if (window.__menuTap) { window.__menuTap = 0; setMenu(true); } // tapped while the page was still loading
  }

  // ---------------------------------------------------------------------------
  // Theme: header toggle (light ↔ dark) + Appearance control in the menu (light / dark / auto).
  // theme.js (in <head>) already applied the saved choice before first paint.
  // ---------------------------------------------------------------------------
  var TH = window.TwoCareTheme;
  if (TH) {
    var syncTheme = function () {
      var dark = TH.theme() === "dark";
      document.querySelectorAll("[data-theme-toggle]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(dark));
        b.setAttribute("aria-label", dark ? (EN ? "Switch to light mode" : "التبديل إلى الوضع الفاتح") : (EN ? "Switch to dark mode" : "التبديل إلى الوضع الداكن"));
      });
      document.querySelectorAll("[data-theme-set]").forEach(function (b) { b.setAttribute("aria-checked", String(b.getAttribute("data-theme-set") === TH.mode())); });
    };
    var animateTheme = function (fn) {
      if (reduce) return fn();
      root.classList.add("theme-anim");
      fn();
      setTimeout(function () { root.classList.remove("theme-anim"); }, 450);
    };
    document.querySelectorAll("[data-theme-toggle]").forEach(function (b) { b.addEventListener("click", function () { animateTheme(TH.toggle); }); });
    document.querySelectorAll("[data-theme-set]").forEach(function (b) { b.addEventListener("click", function () { var m = b.getAttribute("data-theme-set"); animateTheme(function () { TH.set(m); }); }); });
    window.addEventListener("twocare:theme", syncTheme);
    syncTheme();
  }

  // ---------------------------------------------------------------------------
  // Reveal on scroll + counters
  // ---------------------------------------------------------------------------
  function count(el) {
    var to = +el.getAttribute("data-count");
    var fmt = function (v) { return to < 10 ? String(v).padStart(2, "0") : String(v); };
    if (reduce || !to) { el.textContent = fmt(to); return; }
    var t0 = null;
    (function step(t) {
      if (!t0) t0 = t;
      var p = Math.min((t - t0) / 1600, 1);
      el.textContent = fmt(Math.round(to * (1 - Math.pow(1 - p, 4))));
      if (p < 1) requestAnimationFrame(step);
    })(performance.now());
  }
  var revealables = document.querySelectorAll(".rv");
  if ("IntersectionObserver" in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        en.target.classList.add("in");
        en.target.querySelectorAll("[data-count]").forEach(count);
        en.target.dispatchEvent(new CustomEvent("revealed"));
        io.unobserve(en.target);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -50px 0px" });
    revealables.forEach(function (el) { io.observe(el); });
  } else {
    revealables.forEach(function (el) { el.classList.add("in"); });
  }

  // ---------------------------------------------------------------------------
  // Header: compact + shadow once the page scrolls; vision words light up (about page).
  // ---------------------------------------------------------------------------
  var ticking = false;
  var vision = $("vision"), words = vision ? vision.querySelectorAll(".wd") : [];
  function onScroll() {
    var y = window.scrollY, vh = window.innerHeight;
    if (hdr) hdr.classList.toggle("scrolled", y > 8);
    if (vision && words.length) {
      var r = vision.getBoundingClientRect();
      var p = Math.min(Math.max((vh * 0.85 - r.top) / (r.height + vh * 0.35), 0), 1);
      var lit = reduce ? words.length : Math.round(p * words.length);
      for (var i = 0; i < words.length; i++) words[i].classList.toggle("on", i < lit);
    }
    ticking = false;
  }
  window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();
})();
