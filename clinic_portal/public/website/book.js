/* Book page: choose service (+ type of visit, + doctor) → open the live booking flow pre-filled.
   Booking itself (auth, real slots, lock, Client Appointment) stays in /portal/book.
   Data (from the CMS): window.TWOCARE = {services: {slug: {title, url, doctors: [slug],
     items: [{id, label, default, doctors: [slug]}]}}, doctors: {slug: url}}
   A service with Booking Items hands off with item=<id> (Care Navigator); without, the legacy
   q/group link is used unchanged. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var DATA = window.TWOCARE || {};
  var EN = document.documentElement.lang === "en";
  var L = EN ? {
    hello: "Hello, I'd like to book an appointment", svc: "Service: ", item: "Visit: ", doc: "Doctor: ",
    providers: "We'll show you the available providers for this service.", specialists: "The specialists for this service — or leave the choice to us.",
    opening: "Opening available times…", show: "Show available times",
  } : {
    hello: "مرحباً، أرغب بحجز موعد", svc: "الخدمة: ", item: "نوع الزيارة: ", doc: "الطبيب: ",
    providers: "سنعرض لك مقدمي الخدمة المتاحين.", specialists: "الأطباء المختصون بهذه الخدمة. أو اترك الاختيار لنا.",
    opening: "جارٍ فتح الأوقات المتاحة…", show: "اعرض الأوقات المتاحة",
  };
  var SERVICES = DATA.services || {}, DOCTORS = DATA.doctors || {};
  function restart(el, cls) { el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); }

  var qb = $("qbForm");
  if (!qb) return;
  var svcBtns = $("qbSvc").querySelectorAll("button"), docSel = $("qbDoc"), hint = $("qbDocHint");
  var itemStep = $("qbItemStep"), itemBox = $("qbItem");
  var err = $("qbErr"), goBtn = $("qbGo"), wa = $("qbWa"), waNum = $("quickBook").getAttribute("data-wa");
  var allDocOpts = Array.prototype.slice.call(docSel.options).slice(1).map(function (o) { return { v: o.value, t: o.textContent }; });
  var HINT_ANY = hint.textContent;
  var st = { svc: null, item: null };
  var svc = function () { return st.svc && SERVICES[st.svc]; };
  var items = function () { return (svc() && svc().items) || []; };
  var item = function () { return items().filter(function (i) { return i.id === st.item; })[0] || null; };
  var defaultItem = function () { var l = items(); return (l.filter(function (i) { return i["default"]; })[0] || l[0] || {}).id || null; };

  // Deep link: /book?service=<slug>[&item=<id>]
  var params = new URLSearchParams(location.search);
  var pre = params.get("service");
  if (pre && SERVICES[pre]) {
    st.svc = pre;
    st.item = items().some(function (i) { return i.id === params.get("item"); }) ? params.get("item") : defaultItem();
  }

  function sync() {
    svcBtns.forEach(function (b) { b.setAttribute("aria-checked", String(b.getAttribute("data-slug") === st.svc)); });
    var withItems = items().length > 1;
    var total = withItems ? 3 : 2;
    var done = st.svc ? total - 1 : 1;
    $("qbTxt").textContent = done + " / " + total;
    $("qbFill").style.width = (done / total) * 100 + "%";
    $("qbDocN").textContent = withItems ? "3" : "2";
    if (wa && waNum) {
      var msg = L.hello + (svc() ? "\n" + L.svc + svc().title : "") + (withItems && item() ? "\n" + L.item + item().label : "") +
        (docSel.value ? "\n" + L.doc + docSel.options[docSel.selectedIndex].textContent : "");
      wa.href = "https://wa.me/" + waNum + "?text=" + encodeURIComponent(msg);
    }
  }
  function renderItems() {
    var list = items();
    itemStep.hidden = list.length < 2;
    itemBox.textContent = "";
    if (list.length < 2) return;
    list.forEach(function (i, idx) {
      var b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "radio"); b.setAttribute("aria-checked", String(i.id === st.item));
      b.tabIndex = i.id === st.item ? 0 : -1;
      b.textContent = i.label;
      b.addEventListener("click", function () { st.item = i.id; renderItems(); setDoctors(); sync(); });
      b.addEventListener("keydown", function (e) { arrows(e, idx, itemBox.querySelectorAll("button")); });
      itemBox.appendChild(b);
    });
  }
  function setDoctors() {
    var keep = docSel.value;
    var source = item() || svc();
    var allowed = source && source.doctors.length ? source.doctors : null;
    docSel.length = 1;
    allDocOpts.forEach(function (o) { if (!allowed || allowed.indexOf(o.v) > -1) docSel.add(new Option(o.t, o.v)); });
    docSel.value = allowed && allowed.indexOf(keep) < 0 ? "" : keep;
    var none = source && !source.doctors.length;
    docSel.disabled = !!none;
    hint.textContent = none ? L.providers : allowed ? L.specialists : HINT_ANY;
  }
  function arrows(e, idx, list) {
    var n = { ArrowLeft: idx + 1, ArrowDown: idx + 1, ArrowRight: idx - 1, ArrowUp: idx - 1 }[e.key];
    if (n === undefined) return;
    e.preventDefault();
    var t = list[(n + list.length) % list.length]; t.focus(); t.click();
  }
  svcBtns.forEach(function (b, idx) {
    b.addEventListener("click", function () {
      if (st.svc !== b.getAttribute("data-slug")) { st.svc = b.getAttribute("data-slug"); st.item = defaultItem(); }
      err.hidden = true; renderItems(); setDoctors(); sync();
    });
    b.addEventListener("keydown", function (e) { arrows(e, idx, svcBtns); });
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
    if (st.item) { url.searchParams.set("item", st.item); url.searchParams.set("ch", "web"); }
    if (docSel.value && DOCTORS[docSel.value]) {
      var doctor = new URL(DOCTORS[docSel.value], location.origin).searchParams.get("doctor");
      if (doctor) url.searchParams.set("doctor", doctor);
    }
    // Generic only: the chosen service / doctor are never sent to analytics.
    if (window.cpTrack) window.cpTrack("begin_booking", { form: "quick_book" });
    goBtn.setAttribute("aria-busy", "true");
    goBtn.querySelector(".qb-lbl").textContent = L.opening;
    location.href = url.pathname + url.search;
  });
  // Back/forward cache: restore the button if the user comes back.
  window.addEventListener("pageshow", function () { goBtn.removeAttribute("aria-busy"); goBtn.querySelector(".qb-lbl").textContent = L.show; });
  renderItems();
  setDoctors();
  sync();
  // The floating WhatsApp button would cover the form on phones; the form has its own WhatsApp link.
  var waFab = document.querySelector(".wa");
  if (waFab && "IntersectionObserver" in window) {
    new IntersectionObserver(function (es) { waFab.classList.toggle("away", es[0].isIntersecting); }, { threshold: 0.05 }).observe($("quickBook"));
  }
})();
