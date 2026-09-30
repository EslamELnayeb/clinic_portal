/* Services page, loaded on demand: before/after comparison (patient photos or built-in SVG illustrations).
   services.js injects this file only when the comparison approaches the screen. */
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (id) { return document.getElementById(id); };
  function restart(el, cls) { el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); }

  // ---------------------------------------------------------------------------
  // Before / after explainer (illustrations drawn in SVG — not patient photos)
  // ---------------------------------------------------------------------------
  var ba = $("ba"), knob = $("knob"), casesEl = $("cases"), pos = 50, userMoved = false, anim = 0;
  function smile(type, after, uid) {
    var ws = [30, 36, 42, 50, 50, 42, 36, 30], hs = [56, 64, 72, 82, 82, 72, 64, 56];
    var x = 300 - ws.reduce(function (a, b) { return a + b + 4; }, 0) / 2, teeth = "", lower = "";
    var lw = [26, 30, 34, 38, 38, 34, 30, 26], lx = 300 - lw.reduce(function (a, b) { return a + b + 3; }, 0) / 2;
    for (var i = 0; i < 8; i++) {
      var w = ws[i], h = hs[i], tx = x, ty = 150, rot = 0, fill = "url(#tw" + uid + ")", miss = false, stain = "";
      if (!after) {
        if (type === "veneers") { fill = ["#E7D6A6", "#EBDDB2", "#E2CD98", "#EFE2BC", "#E9D8A8", "#E4D09C", "#EEDFB6", "#E6D3A2"][i]; w *= [0.9, 1.08, 0.86, 1.05, 0.92, 1.1, 0.88, 1.02][i]; h *= [1, 0.9, 1.02, 0.94, 1, 0.9, 1.03, 0.95][i]; tx += [4, -2, 6, 0, 5, -3, 6, 2][i]; }
        if (type === "ortho") { rot = [-10, 8, -12, 6, -7, 12, -6, 9][i]; ty += [6, -4, 10, -2, 8, -6, 4, -3][i]; tx += [8, -6, 10, -4, 6, -10, 5, -6][i]; }
        if (type === "implant" && i === 5) miss = true;
        if (type === "implant" && i === 2) fill = "#DCCB9D";
        if (type === "clean") { fill = "#EEE3C4"; stain = '<rect x="' + (tx + 3) + '" y="' + (ty + 2) + '" width="' + (w - 6) + '" height="16" rx="6" fill="#B89056" opacity=".55"/><rect x="' + (tx + w * 0.3) + '" y="' + (ty + h - 22) + '" width="' + w * 0.4 + '" height="8" rx="4" fill="#C9A86C" opacity=".4"/>'; }
      }
      if (!miss) teeth += '<g transform="rotate(' + rot + " " + (tx + w / 2) + " " + (ty + h / 2) + ')"><rect x="' + tx + '" y="' + ty + '" width="' + w + '" height="' + h + '" rx="' + w * 0.36 + '" fill="' + fill + '" stroke="rgba(120,100,80,.18)" stroke-width="1"/>' + stain + (after ? '<rect x="' + (tx + w * 0.18) + '" y="' + (ty + 8) + '" width="' + w * 0.18 + '" height="' + h * 0.5 + '" rx="4" fill="#fff" opacity=".8"/>' : "") + "</g>";
      x += ws[i] + 4;
    }
    for (var j = 0; j < 8; j++) {
      var lw2 = lw[j];
      lower += '<rect x="' + lx + '" y="' + (262 - (38 + (j % 4) * 2)) + '" width="' + lw2 + '" height="' + (40 + (j % 4) * 2) + '" rx="' + lw2 * 0.35 + '" fill="' + (after ? "#F3F1EA" : type === "clean" || type === "veneers" ? "#DDCFA6" : "#E9E3D2") + '" stroke="rgba(120,100,80,.15)" stroke-width="1"/>';
      lx += lw2 + 3;
    }
    var defs = '<defs><linearGradient id="bg' + uid + '" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="' + (after ? "#EAF6FC" : "#F7F1EC") + '"/><stop offset="1" stop-color="' + (after ? "#F8EEF6" : "#EFE8E2") + '"/></linearGradient>' +
      '<linearGradient id="tw' + uid + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#EEF1F3"/></linearGradient>' +
      '<clipPath id="mc' + uid + '"><path d="M118 200 Q300 112 482 200 Q300 318 118 200Z"/></clipPath>' +
      '<linearGradient id="sh' + uid + '" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>';
    return '<svg viewBox="0 0 600 400" preserveAspectRatio="xMidYMid slice" aria-hidden="true">' + defs +
      '<rect width="600" height="400" fill="url(#bg' + uid + ')"/>' +
      '<circle cx="' + (after ? 470 : 130) + '" cy="80" r="120" fill="' + (after ? "rgba(137,212,237,.25)" : "rgba(226,194,220,.18)") + '"/>' +
      '<path d="M86 200 Q300 70 514 200 Q300 356 86 200Z" fill="#D9899A"/>' +
      '<path d="M86 200 Q190 150 300 160 Q410 150 514 200" fill="none" stroke="#C7717F" stroke-width="3"/>' +
      '<g clip-path="url(#mc' + uid + ')"><rect x="100" y="100" width="400" height="230" fill="#5A2533"/><rect x="100" y="110" width="400" height="52" fill="#EFA3B0"/><rect x="100" y="250" width="400" height="60" fill="#E8909F"/>' + lower + teeth +
      (after ? '<rect class="shine" x="100" y="120" width="120" height="180" fill="url(#sh' + uid + ')" transform="skewX(-18)"/>' : "") + "</g>" +
      '<path d="M118 200 Q300 112 482 200" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="2"/></svg>';
  }
  function setPos(p) { pos = Math.max(0, Math.min(100, p)); ba.style.setProperty("--p", pos + "%"); knob.setAttribute("aria-valuenow", Math.round(pos)); }
  function sweep() {
    if (!ba || reduce) return;
    cancelAnimationFrame(anim);
    var t0 = null;
    (function f(t) {
      if (!t0) t0 = t;
      var k = Math.min((t - t0) / 2600, 1), p;
      if (k < 0.55) p = 100 - 92 * (1 - Math.pow(1 - k / 0.55, 3));
      else p = 8 + 42 * (1 - Math.pow(1 - (k - 0.55) / 0.45, 3));
      if (!userMoved) setPos(p);
      if (k < 1 && !userMoved) anim = requestAnimationFrame(f);
    })(performance.now());
  }
  if (ba && knob && casesEl) {
    var caseBtns = casesEl.querySelectorAll(".case");
    var note = $("baNote");
    var img = function (src) { var el = new Image(); el.decoding = "async"; el.loading = "lazy"; el.alt = ""; el.draggable = false; el.src = src; return el; };
    var showCase = function (i, animate) {
      var b = caseBtns[i], photo = b.getAttribute("data-kind") === "photo";
      if (photo) {
        $("baBefore").replaceChildren(img(b.getAttribute("data-before")));
        $("baAfter").replaceChildren(img(b.getAttribute("data-after")));
      } else {
        var type = b.getAttribute("data-type");
        $("baBefore").innerHTML = smile(type, false, "b" + i);
        $("baAfter").innerHTML = smile(type, true, "a" + i);
      }
      var en = document.documentElement.lang === "en";
      if (note) note.textContent = photo ? (en ? "Published with the patient's consent" : "صورة منشورة بموافقة المريض") : (en ? "Illustration — not a patient result" : "رسم توضيحي — ليس نتيجة مريض");
      caseBtns.forEach(function (b, j) { b.setAttribute("aria-pressed", String(j === i)); });
      if (animate && !reduce) { restart(ba, "switch"); userMoved = false; sweep(); }
    };
    caseBtns.forEach(function (b, i) { b.addEventListener("click", function () { showCase(i, true); }); });
    showCase(0, false);
    setPos(50);
    var fromX = function (x) { var r = ba.getBoundingClientRect(); setPos(((x - r.left) / r.width) * 100); };
    var dragging = false;
    ba.addEventListener("pointerdown", function (e) { dragging = true; userMoved = true; cancelAnimationFrame(anim); ba.setPointerCapture(e.pointerId); fromX(e.clientX); });
    ba.addEventListener("pointermove", function (e) { if (dragging) fromX(e.clientX); });
    ba.addEventListener("pointerup", function () { dragging = false; });
    ba.addEventListener("pointercancel", function () { dragging = false; });
    knob.addEventListener("keydown", function (e) {
      var d = { ArrowLeft: -5, ArrowRight: 5, Home: -100, End: 100 }[e.key];
      if (d) { e.preventDefault(); userMoved = true; cancelAnimationFrame(anim); setPos(pos + d); }
    });
  }
  if (ba) {
    // The reveal animation may already have run before this file arrived.
    if (ba.classList.contains("in")) sweep(); else ba.addEventListener("revealed", sweep);
  }
})();
