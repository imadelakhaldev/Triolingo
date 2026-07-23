// Starter JavaScript for Bootstrap toast notifications
(function () {
    "use strict";

    const toastEl = document.getElementById("alert-toast");

    if (!toastEl) return;

    const alertEl = toastEl.querySelector(".alert");
    const messageEl = toastEl.querySelector(".content");
    const progressBar = toastEl.querySelector(".progress-bar");

    toastEl.addEventListener("shown.bs.toast", function () {
        const delay = bootstrap.Toast.getInstance(toastEl)._config.delay;

        progressBar.style.transition = "none";
        progressBar.style.width = "100%";

        // Force reflow
        progressBar.offsetWidth;

        requestAnimationFrame(function () {
            progressBar.style.transition = `width ${delay}ms linear`;
            progressBar.style.width = "0%";
        });
    });

    toastEl.addEventListener("hidden.bs.toast", function () {
        progressBar.style.transition = "none";
        progressBar.style.width = "100%";
    });

    window.showToast = function (message, color = "primary", delay = 3000) {
        messageEl.textContent = message;

        alertEl.className =
            "alert alert-important m-0 rounded-0 rounded-top alert-" + color;

        // progressBar.className = "progress-bar bg-" + color;

        const existing = bootstrap.Toast.getInstance(toastEl);
        if (existing) {
            existing.dispose();
        }

        const toast = new bootstrap.Toast(toastEl, {
            autohide: true,
            delay: delay
        });

        toast.show();
    };
})();

// Usage
// showToast("Saved successfully!");
// showToast("Selection is required", "danger");
// showToast("Export complete", "info", 5000);