(() => {
  try {
    const stored = localStorage.getItem("rt0705-theme");
    if (stored === "light" || stored === "dark") {
      document.documentElement.setAttribute("data-theme", stored);
    }
  } catch (_err) {
    /* ignore private mode */
  }
})();
