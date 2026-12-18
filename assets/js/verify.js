// The human check inside Redline's forms. The launcher shows this page in a frame and listens for the messages below.
//   page -> launcher: {source: "redline-human-check", type: "ready" | "token" | "expired" | "error" | "interactive", token?, code?}
//   launcher -> page: {source: "redline-launcher", type: "reset"}  (a token works once, so ask for a fresh one after each send)
(function () {
  "use strict";
  var SITE_KEY = "0x4AAAAAAG14GRr_33wWztjP";
  var widgetId = null;

  function tell(message) {
    message.source = "redline-human-check";
    window.parent.postMessage(message, "*");
  }

  function mount() {
    if (!window.turnstile) { return false; }
    widgetId = window.turnstile.render("#widget", {
      sitekey: SITE_KEY,
      theme: "dark",
      "refresh-expired": "auto",
      callback: function (token) { tell({ type: "token", token: token }); },
      "expired-callback": function () { tell({ type: "expired" }); },
      "error-callback": function (code) { tell({ type: "error", code: String(code || "") }); },
      "before-interactive-callback": function () { tell({ type: "interactive" }); }
    });
    tell({ type: "ready" });
    return true;
  }

  var tries = 0;
  var timer = setInterval(function () {
    tries += 1;
    if (mount()) {
      clearInterval(timer);
    } else if (tries > 100) {
      clearInterval(timer);
      document.getElementById("failed").style.display = "block";
      tell({ type: "error", code: "load" });
    }
  }, 100);

  window.addEventListener("message", function (event) {
    var data = event.data;
    if (event.source !== window.parent || !data || data.source !== "redline-launcher") { return; }
    if (data.type === "reset" && window.turnstile && widgetId !== null) { window.turnstile.reset(widgetId); }
  });
})();
