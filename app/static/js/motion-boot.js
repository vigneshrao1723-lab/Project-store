/* Runs in <head>, before first paint, to decide whether the one-time intro loader should play.
   It only adds a class to <html>; the loader is hidden by CSS unless that class is present, and a CSS animation
   hides it again after 2s even if no other script ever runs. The flag is set now, not when the loader ends, so a
   broken motion.js can show the loader at most once per session. Storage that is blocked or unavailable, and
   prefers-reduced-motion, both mean no loader. */
(function () {
  document.documentElement.classList.add("js");      // lets the stylesheet hide the controls that only exist for people without the script
  try {
    var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!calm && !window.sessionStorage.getItem("ps-intro")) {
      window.sessionStorage.setItem("ps-intro", "1");
      document.documentElement.classList.add("intro-run");
    }
    // Toasts sit outside the page flow once fx-ui.js runs; claim that now so the flash message never pushes <main> down (fx-ui.js removes it if toasts are switched off).
    if (!calm) document.documentElement.classList.add("fx-ui");
  } catch (e) { /* no storage, no loader */ }
})();
// The cookie notice (v1.4): once dismissed it stays hidden, decided here so it never flashes. localStorage only
// remembers the dismissal on this device; it is listed in the Cookie Policy.
(function () {
  try { if (window.localStorage.getItem("ps-cookie-note") === "ok") document.documentElement.classList.add("cookie-ok"); } catch (e) { /* storage blocked: the notice shows */ }
})();
