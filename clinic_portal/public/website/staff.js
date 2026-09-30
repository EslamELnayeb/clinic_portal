/* Employee portal (/staff). Sends the credentials once, over HTTPS, to Frappe's own login flow
   (clinic_portal.api.staff.login) and never stores or logs them. Only short error codes come back. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var EN = document.documentElement.lang === "en";
  var T = function (ar, en) { return EN ? en : ar; };

  // "Not you?" → Frappe logout (ends the same session ERPNext uses), then back here.
  var logoutBtn = $("logoutBtn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", function () {
      logoutBtn.disabled = true;
      fetch("/api/method/logout", { method: "POST", credentials: "same-origin", headers: { "X-Frappe-CSRF-Token": logoutBtn.getAttribute("data-csrf") || "", Accept: "application/json" } })
        .catch(function () {})
        .then(function () { location.replace(location.pathname); });
    });
  }

  var form = $("staffForm");
  if (!form) return;
  var usr = $("usr"), pwd = $("pwd"), eye = $("eye"), btn = $("submitBtn"), formErr = $("formErr");
  var MESSAGES = EN ? {
    missing: "Enter your username and password.",
    invalid: "The username or password is incorrect.",
    disabled: "This account is disabled. Contact your system administrator.",
    not_staff: "This account is not authorised to use the Employee Portal.",
    locked: "Sign-in is temporarily blocked after repeated attempts. Try again shortly.",
    rate: "Too many attempts in a short time. Wait a few minutes and try again.",
    not_allowed_now: "This account can't sign in from this device or at this time. Contact your system administrator.",
    password_login_disabled: "Password sign-in is turned off in the system. Contact your system administrator.",
    network: "Couldn't reach the server. Check your internet connection and try again.",
    server: "Something went wrong. Please try again shortly.",
  } : {
    missing: "أدخل اسم المستخدم وكلمة المرور.",
    invalid: "اسم المستخدم أو كلمة المرور غير صحيحة.",
    disabled: "هذا الحساب معطّل. تواصل مع مسؤول النظام.",
    not_staff: "هذا الحساب غير مصرح له بالدخول إلى بوابة الموظفين.",
    locked: "تم إيقاف الدخول مؤقتاً بسبب محاولات متكررة. حاول مرة أخرى بعد قليل.",
    rate: "محاولات كثيرة خلال وقت قصير. انتظر بضع دقائق ثم حاول مجدداً.",
    not_allowed_now: "الدخول غير مسموح لهذا الحساب من هذا الجهاز أو في هذا الوقت. تواصل مع مسؤول النظام.",
    password_login_disabled: "الدخول بكلمة المرور غير مفعّل في النظام. تواصل مع مسؤول النظام.",
    network: "تعذّر الاتصال بالخادم. تحقّق من اتصالك بالإنترنت وحاول مجدداً.",
    server: "حدث خطأ غير متوقع. حاول مجدداً بعد قليل.",
  };

  function fieldError(input, msg) {
    var p = $(input.id + "Err");
    input.setAttribute("aria-invalid", msg ? "true" : "false");
    p.hidden = !msg;
    p.querySelector("span").textContent = msg || "";
  }
  function showError(code) {
    formErr.hidden = false;
    formErr.querySelector("span").textContent = MESSAGES[code] || MESSAGES.server;
  }
  function busy(on) {
    btn.setAttribute("aria-busy", on ? "true" : "false");
    btn.disabled = on;
    usr.readOnly = pwd.readOnly = on;
    btn.querySelector(".qb-lbl").textContent = on ? T("جارٍ التحقق…", "Checking…") : T("تسجيل الدخول", "Sign in");
  }

  eye.addEventListener("click", function () {
    var show = pwd.type === "password";
    pwd.type = show ? "text" : "password";
    eye.setAttribute("aria-pressed", String(show));
    eye.setAttribute("aria-label", show ? T("إخفاء كلمة المرور", "Hide password") : T("إظهار كلمة المرور", "Show password"));
    pwd.focus();
  });
  var caps = $("capsNote");
  ["keydown", "keyup"].forEach(function (ev) {
    pwd.addEventListener(ev, function (e) { if (e.getModifierState) caps.hidden = !e.getModifierState("CapsLock"); });
  });
  pwd.addEventListener("blur", function () { caps.hidden = true; });
  [usr, pwd].forEach(function (i) { i.addEventListener("input", function () { fieldError(i, ""); formErr.hidden = true; }); });

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (btn.disabled) return;
    formErr.hidden = true;
    var u = usr.value.trim(), p = pwd.value;
    fieldError(usr, u ? "" : T("أدخل اسم المستخدم أو البريد الإلكتروني.", "Enter your username or email."));
    fieldError(pwd, p ? "" : T("أدخل كلمة المرور.", "Enter your password."));
    if (!u) return usr.focus();
    if (!p) return pwd.focus();

    busy(true);
    var body = new URLSearchParams({ usr: u, pwd: p });
    fetch("/api/method/clinic_portal.api.staff.login", {
      method: "POST",
      credentials: "same-origin",
      cache: "no-store",
      headers: { "Content-Type": "application/x-www-form-urlencoded", Accept: "application/json", "X-Frappe-CSRF-Token": form.getAttribute("data-csrf") || "" },
      body: body,
    })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, status: r.status, j: j }; });
      })
      .then(function (res) {
        if (res.ok && res.j.message && res.j.message.redirect) {
          pwd.value = "";
          btn.querySelector(".qb-lbl").textContent = res.j.message.two_factor ? T("جارٍ الانتقال للتحقق بخطوتين…", "Opening two-factor verification…") : T("تم الدخول، جارٍ فتح النظام…", "Signed in — opening the system…");
          location.replace(res.j.message.redirect);
          return;
        }
        busy(false);
        var err = res.j.message && res.j.message.error;
        if (res.j.exc_type === "CSRFTokenError") { location.reload(); return; } // stale token after a logout elsewhere
        var code = err || (res.status === 429 ? "rate" : "server");
        showError(code);
        if (code === "invalid") { pwd.value = ""; pwd.focus(); }
        else if (code === "not_staff" || code === "disabled") pwd.value = "";
      })
      .catch(function () { busy(false); showError("network"); });
  });

  // Back/forward cache: never show a stale "loading" state.
  window.addEventListener("pageshow", function () { busy(false); });
  usr.focus({ preventScroll: true });
})();
