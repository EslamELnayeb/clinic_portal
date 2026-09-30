/* Book page: choose service (+ doctor) → open the live booking flow pre-filled.
   Booking itself (auth, real slots, lock, Client Appointment) stays in /portal/book.
   Data (from the CMS): window.TWOCARE = {services: {slug: {title, url, doctors: [slug]}}, doctors: {slug: url}} */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var DATA = window.TWOCARE || {};
  var EN = document.documentElement.lang === "en";
  var L = EN ? {
    hello: "Hello, I'd like to book an appointment", svc: "Service: ", doc: "Doctor: ",
    providers: "We'll show you the available providers for this service.", specialists: "The specialists for this service — or leave the choice to us.",
    opening: "Opening available times…", show: "Show available times",
  } : {
    hello: "مرحباً، أرغب بحجز موعد", svc: "الخدمة: ", doc: "الطبيب: ",
    providers: "سنعرض لك مقدمي الخدمة المتاحين.", specialists: "الأطباء المختصون بهذه الخدمة. أو اترك الاختيار لنا.",
    opening: "جارٍ فتح الأوقات المتاحة…", show: "اعرض الأوقات المتاحة",
  };
  var SERVICES = DATA.services || {}, DOCTORS = DATA.doctors || {};
  function restart(el, cls) { el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); }

  var qb = $("qbForm");
  if (!qb) return;
  var svcBtns = $("qbSvc").querySelectorAll("button"), docSel = $("qbDoc"), hint = $("qbDocHint");
  var err = $("qbErr"), goBtn = $("qbGo"), wa = $("qbWa"), waNum = $("quickBook").getAttribute("data-wa");
  var allDocOpts = Array.prototype.slice.call(docSel.options).slice(1).map(function (o) { return { v: o.value, t: o.textContent }; });
  var HINT_ANY = hint.textContent;
  var st = { svc: null };
  var svc = function () { return st.svc && SERVICES[st.svc]; };

  // Deep link: /book?service=<slug>
  var pre = new URLSearchParams(location.search).get("service");
  if (pre && SERVICES[pre]) st.svc = pre;

  function sync() {
    svcBtns.forEach(function (b) { b.setAttribute("aria-checked", String(b.getAttribute("data-slug") === st.svc)); });
    var steps = st.svc ? 2 : 1;
    $("qbTxt").textContent = steps + " / 2";
    $("qbFill").style.width = steps * 50 + "%";
    if (wa && waNum) {
      var msg = L.hello + (svc() ? "\n" + L.svc + svc().title : "") +
        (docSel.value ? "\n" + L.doc + docSel.options[docSel.selectedIndex].textContent : "");
      wa.href = "https://wa.me/" + waNum + "?text=" + encodeURIComponent(msg);
    }
  }
  function setDoctors() {
    var keep = docSel.value;
    var allowed = svc() && svc().doctors.length ? svc().doctors : null;
    docSel.length = 1;
    allDocOpts.forEach(function (o) { if (!allowed || allowed.indexOf(o.v) > -1) docSel.add(new Option(o.t, o.v)); });
    docSel.value = allowed && allowed.indexOf(keep) < 0 ? "" : keep;
    var none = svc() && !svc().doctors.length;
    docSel.disabled = !!none;
    hint.textContent = none ? L.providers : allowed ? L.specialists : HINT_ANY;
  }
  svcBtns.forEach(function (b, idx) {
    b.addEventListener("click", function () { st.svc = b.getAttribute("data-slug"); err.hidden = true; setDoctors(); sync(); });
    b.addEventListener("keydown", function (e) {
      var n = { ArrowLeft: idx + 1, ArrowDown: idx + 1, ArrowRight: idx - 1, ArrowUp: idx - 1 }[e.key];
      if (n === undefined) return;
      e.preventDefault();
      var t = svcBtns[(n + svcBtns.length) % svcBtns.length]; t.focus(); t.click();
    });
  });
  docSel.addEventListener("change", sync);
  qb.addEventListener("submit", function (e) {
    e.preventDefault();
    if (!svc()) {
      err.hidden = false;
      restart($("qbSvc"), "shake");
      svcBtns[0] && svcBtns[0].focus();
      return;
    }
    var url = new URL(svc().url, location.origin);
    if (docSel.value && DOCTORS[docSel.value]) {
      var doctor = new URL(DOCTORS[docSel.value], location.origin).searchParams.get("doctor");
      if (doctor) url.searchParams.set("doctor", doctor);
    }
    goBtn.setAttribute("aria-busy", "true");
    goBtn.querySelector(".qb-lbl").textContent = L.opening;
    location.href = url.pathname + url.search;
  });
  // Back/forward cache: restore the button if the user comes back.
  window.addEventListener("pageshow", function () { goBtn.removeAttribute("aria-busy"); goBtn.querySelector(".qb-lbl").textContent = L.show; });
  setDoctors();
  sync();
  // The floating WhatsApp button would cover the form on phones; the form has its own WhatsApp link.
  var waFab = document.querySelector(".wa");
  if (waFab && "IntersectionObserver" in window) {
    new IntersectionObserver(function (es) { waFab.classList.toggle("away", es[0].isIntersecting); }, { threshold: 0.05 }).observe($("quickBook"));
  }
})();
