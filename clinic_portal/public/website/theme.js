/* 2Care theme (website + patient portal share it: same origin, same key).
   mode: "light" | "dark" | "system" (default). Resolved value goes to <html data-theme>. Load this
   synchronously in <head> so the first paint already has the right colours (no white flash). */
(function () {
  "use strict";
  var KEY = "twocare_theme";
  var root = document.documentElement;
  var mq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  function read() { try { return localStorage.getItem(KEY) || "system"; } catch (e) { return "system"; } }
  function resolve(mode) { return mode === "dark" || (mode === "system" && mq && mq.matches) ? "dark" : "light"; }
  function apply(mode) {
    var t = resolve(mode);
    root.setAttribute("data-theme", t);
    root.setAttribute("data-theme-mode", mode);
    root.style.colorScheme = t;
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", t === "dark" ? "#0B1520" : "#ffffff");
    return t;
  }
  var mode = read();
  apply(mode);
  var api = {
    mode: function () { return mode; },
    theme: function () { return resolve(mode); },
    set: function (m) {
      mode = m === "light" || m === "dark" ? m : "system";
      try { if (mode === "system") localStorage.removeItem(KEY); else localStorage.setItem(KEY, mode); } catch (e) { /* private mode */ }
      var t = apply(mode);
      window.dispatchEvent(new CustomEvent("twocare:theme", { detail: { mode: mode, theme: t } }));
      return t;
    },
    toggle: function () { return api.set(resolve(mode) === "dark" ? "light" : "dark"); },
  };
  if (mq) {
    var onChange = function () { if (mode === "system") { var t = apply(mode); window.dispatchEvent(new CustomEvent("twocare:theme", { detail: { mode: mode, theme: t } })); } };
    if (mq.addEventListener) mq.addEventListener("change", onChange); else if (mq.addListener) mq.addListener(onChange);
  }
  // Another tab changed it (e.g. the portal while the website is open).
  window.addEventListener("storage", function (e) { if (e.key === KEY) { mode = read(); apply(mode); window.dispatchEvent(new CustomEvent("twocare:theme", { detail: { mode: mode, theme: resolve(mode) } })); } });
  window.TwoCareTheme = api;
})();
