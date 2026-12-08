(() => {
  const form = document.querySelector("[data-filters-autosubmit]");
  if (!form) {
    return;
  }

  form.querySelectorAll("select").forEach((select) => {
    select.addEventListener("change", () => {
      if (typeof form.requestSubmit === "function") {
        form.requestSubmit();
      } else {
        form.submit();
      }
    });
  });
})();
