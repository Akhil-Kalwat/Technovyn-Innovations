(function () {
  const THEME_KEY = "technovyn_theme";
  const savedTheme = localStorage.getItem(THEME_KEY) || "light";
  document.documentElement.setAttribute("data-theme", savedTheme);

  function syncThemeButton() {
    const btn = document.getElementById("theme-toggle");
    if (!btn) return;
    const current = document.documentElement.getAttribute("data-theme");
    btn.textContent = current === "dark" ? "Bright Mode" : "Dark Mode";
  }

  document.addEventListener("DOMContentLoaded", function () {
    syncThemeButton();

    const themeBtn = document.getElementById("theme-toggle");
    if (themeBtn) {
      themeBtn.addEventListener("click", function () {
        const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", next);
        localStorage.setItem(THEME_KEY, next);
        syncThemeButton();
      });
    }

    const heroBox = document.getElementById("hero-floating-visual");
    if (heroBox) {
      const triggerTouch = () => {
        heroBox.classList.add("is-touched");
        clearTimeout(heroBox._touchTimer);
        heroBox._touchTimer = setTimeout(() => heroBox.classList.remove("is-touched"), 700);
      };
      heroBox.addEventListener("pointerdown", triggerTouch);
      heroBox.addEventListener("touchstart", triggerTouch, { passive: true });
      heroBox.addEventListener("pointermove", function (e) {
        const rect = heroBox.getBoundingClientRect();
        const dx = ((e.clientX - rect.left) / rect.width - 0.5) * 10;
        const dy = ((e.clientY - rect.top) / rect.height - 0.5) * -10;
        heroBox.style.transform = `translateY(-6px) rotateX(${dy.toFixed(1)}deg) rotateY(${dx.toFixed(1)}deg) scale(1.03)`;
      });
      heroBox.addEventListener("pointerleave", function () {
        heroBox.style.transform = "";
      });
    }

    const params = new URLSearchParams(window.location.search);
    const hash = window.location.hash.replace("#", "");
    const typeSelect = document.getElementById("inquiry-type");
    const formTitle = document.getElementById("form-heading");
    if (typeSelect) {
      if (params.get("type") === "feedback" || hash === "feedback") {
        typeSelect.value = "feedback";
        if (formTitle) formTitle.textContent = "Share Client Feedback";
      } else if (params.get("type") === "demo") {
        typeSelect.value = "demo";
        if (formTitle) formTitle.textContent = "Book a Live Demo";
      }
    }

    const form = document.getElementById("contact-form");
    const statusEl = document.getElementById("form-status");
    if (form && statusEl) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        const mode = typeSelect ? typeSelect.value : "general";
        statusEl.textContent = mode === "feedback"
          ? "Thank you! Your feedback has been recorded for review."
          : "Thank you! Our Technovyn hospitality team will reach out shortly.";
        form.reset();
      });
    }
  });
})();
