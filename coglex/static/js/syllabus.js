(function () {
  "use strict";

  /**
   * Pre-warm microphone permission while still inside the iOS user-gesture stack.
   * The click on "Start Lesson" IS a valid gesture — we just need to call
   * getUserMedia here, before the page navigates away and the gesture is lost.
   *
   * Once the OS has cached the permission grant for this domain, the call
   * page's own getUserMedia resolves instantly with no prompt or lag.
   */
  document.querySelectorAll('a[href*="/ongoing/"]').forEach((link) => {
    link.addEventListener("click", async (e) => {
      e.preventDefault();
      const href = link.href;

      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach((t) => t.stop()); // permission cached — release immediately
      } catch (_) {
        // Denied or unavailable — navigate anyway, ongoing.js will handle the failure
      }

      window.location.href = href;
    });
  });

})();