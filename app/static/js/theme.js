(() => {
  const storageKey = "rt0705-theme";
  const root = document.documentElement;
  const button = document.getElementById("theme-toggle");

  function currentTheme() {
    return root.getAttribute("data-theme") === "light" ? "light" : "dark";
  }

  function applyTheme(theme) {
    const next = theme === "light" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try {
      localStorage.setItem(storageKey, next);
    } catch (_err) {
      /* ignore quota / private mode */
    }
    if (button) {
      const isDark = next === "dark";
      button.setAttribute("aria-pressed", String(isDark));
      button.textContent = isDark ? "Thème clair" : "Thème sombre";
    }
  }

  if (button) {
    button.addEventListener("click", () => {
      applyTheme(currentTheme() === "dark" ? "light" : "dark");
    });
    applyTheme(currentTheme());
  }
})();
