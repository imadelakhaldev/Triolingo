// Starter JavaScript for Bootstrap theme switching
(function () {
    "use strict";

    const getStoredTheme = function () {
        return localStorage.getItem("theme");
    };

    const setStoredTheme = function (theme) {
        localStorage.setItem("theme", theme);
    };

    const forcedTheme = document.documentElement.getAttribute("data-bss-forced-theme");

    const getPreferredTheme = function () {
        if (forcedTheme) {
            return forcedTheme;
        }

        const storedTheme = getStoredTheme();
        if (storedTheme) {
            return storedTheme;
        }

        const pageTheme = document.documentElement.getAttribute("data-bs-theme");
        if (pageTheme) {
            return pageTheme;
        }

        return window.matchMedia("(prefers-color-scheme: dark)").matches
            ? "dark"
            : "light";
    };

    const setTheme = function (theme) {
        if (
            theme === "auto" &&
            window.matchMedia("(prefers-color-scheme: dark)").matches
        ) {
            document.documentElement.setAttribute("data-bs-theme", "dark");
        } else {
            document.documentElement.setAttribute("data-bs-theme", theme);
        }
    };

    const showActiveTheme = function (theme) {
        const themeSwitchers = Array.prototype.slice.call(
            document.querySelectorAll(".theme-switcher")
        );

        if (!themeSwitchers.length) {
            return;
        }

        document.querySelectorAll("[data-bs-theme-value]").forEach(function (element) {
            element.classList.remove("active");
            element.setAttribute("aria-pressed", "false");
        });

        themeSwitchers.forEach(function (themeSwitcher) {
            const btnToActivate = themeSwitcher.querySelector(
                '[data-bs-theme-value="' + theme + '"]'
            );

            if (btnToActivate) {
                btnToActivate.classList.add("active");
                btnToActivate.setAttribute("aria-pressed", "true");
            }
        });
    };

    setTheme(getPreferredTheme());

    window.matchMedia("(prefers-color-scheme: dark)").addEventListener(
        "change",
        function () {
            const storedTheme = getStoredTheme();

            if (storedTheme !== "light" && storedTheme !== "dark") {
                setTheme(getPreferredTheme());
            }
        }
    );

    window.addEventListener("DOMContentLoaded", function () {
        showActiveTheme(getPreferredTheme());

        document
            .querySelectorAll("[data-bs-theme-value]")
            .forEach(function (toggle) {
                toggle.addEventListener("click", function (event) {
                    event.preventDefault();

                    const theme = toggle.getAttribute("data-bs-theme-value");

                    setStoredTheme(theme);
                    setTheme(theme);
                    showActiveTheme(theme);
                });
            });
    });
})();