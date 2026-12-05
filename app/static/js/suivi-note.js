(function () {
  function syncSuivi(form) {
    var vu = form.querySelector('[name="vu"]');
    var note = form.querySelector('[name="note"]');
    if (!vu || !note) {
      return;
    }
    var enabled = vu.checked;
    note.disabled = !enabled;
    if (!enabled) {
      note.value = "";
    }
  }

  function init() {
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-suivi-form]"),
      function (form) {
        var vu = form.querySelector('[name="vu"]');
        if (!vu) {
          return;
        }
        syncSuivi(form);
        vu.addEventListener("change", function () {
          syncSuivi(form);
        });
      }
    );
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
