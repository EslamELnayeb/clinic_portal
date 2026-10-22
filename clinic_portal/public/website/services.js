/* Services page: service explorer (tabs, deep links #svc-<slug>); lazy-loads ba.js for the before/after comparison. */
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (id) { return document.getElementById(id); };

  var svcList = $("svcList"), stage = $("svcStage");
  if (svcList && stage) {
    var tabs = svcList.querySelectorAll(".row"), panels = stage.querySelectorAll(".panel");
    var pickSvc = function (i, focus) {
      tabs.forEach(function (b, j) { var on = j === i; b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1; });
      panels.forEach(function (p, j) { var on = j === i; p.hidden = !on; p.classList.toggle("on", on); });
      stage.setAttribute("aria-labelledby", "sv" + i);
      if (focus) tabs[i].focus();
      if (window.innerWidth <= 1060) svcList.scrollTo({ left: tabs[i].offsetLeft - svcList.clientWidth / 2 + tabs[i].clientWidth / 2, behavior: reduce ? "auto" : "smooth" });
    };
    tabs.forEach(function (b, i) {
      b.addEventListener("click", function () { pickSvc(i); });
      b.addEventListener("keydown", function (e) {
        var n = null, last = tabs.length - 1;
        if (e.key === "ArrowDown" || e.key === "ArrowLeft") n = i === last ? 0 : i + 1;
        if (e.key === "ArrowUp" || e.key === "ArrowRight") n = i === 0 ? last : i - 1;
        if (e.key === "Home") n = 0;
        if (e.key === "End") n = last;
        if (n !== null) { e.preventDefault(); pickSvc(n, true); }
      });
    });
    stage.addEventListener("pointermove", function (e) {
      var r = stage.getBoundingClientRect();
      stage.style.setProperty("--mx", e.clientX - r.left + "px");
      stage.style.setProperty("--my", e.clientY - r.top + "px");
    });
    // Deep links from other pages: /services#svc-<slug> (or the older #svc-<number>) opens that service.
    // A service shown inside a group (doctor-card chips link to it) opens the group and highlights it.
    var fromHash = function () {
      var m = /^#svc-(.+)$/.exec(decodeURIComponent(location.hash)), i = -1, item = null;
      if (m) tabs.forEach(function (b, j) { if (b.getAttribute("data-slug") === m[1]) i = j; });
      if (m && i < 0) tabs.forEach(function (b, j) { if (i < 0 && (" " + (b.getAttribute("data-members") || "") + " ").indexOf(" " + m[1] + " ") > -1) i = j; });
      if (m && i < 0 && /^\d+$/.test(m[1])) i = +m[1] - 1;
      if (i < 0 || i >= tabs.length) return;
      pickSvc(i);
      stage.querySelectorAll(".gsvc.hl").forEach(function (el) { el.classList.remove("hl"); });
      if (m) item = document.getElementById("gsvc-" + m[1]);
      if (item) item.classList.add("hl");
      var target = item || (window.innerWidth <= 1060 ? svcList : stage);
      setTimeout(function () { target.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: item ? "center" : "start" }); }, 60);
    };
    fromHash();
    window.addEventListener("hashchange", fromHash);
  }

  // ---------------------------------------------------------------------------
  // Before / after comparison: its code (ba.js) and drawings/photos load only when the section is
  // about to scroll into view — visitors who never get there download and render none of it.
  // ---------------------------------------------------------------------------
  var ba = $("ba");
  if (ba) {
    var src = (document.currentScript || document.querySelector('script[src*="/services.js"]')).src.replace("/services.js", "/ba.js");
    var load = function () { var el = document.createElement("script"); el.src = src; el.async = true; document.body.appendChild(el); };
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); load(); } }, { rootMargin: "300px 0px" });
      io.observe(ba);
    } else load();
  }
})();
