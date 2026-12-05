(function () {
  function panels() {
    return document.querySelectorAll("[data-support-panel]");
  }

  function closeAll() {
    Array.prototype.forEach.call(panels(), function (panel) {
      panel.hidden = true;
    });
  }

  function openPanel(name) {
    closeAll();
    var panel = document.querySelector(
      '[data-support-panel="' + name + '"]'
    );
    if (panel) {
      panel.hidden = false;
      panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }

  function init() {
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-support-open]"),
      function (btn) {
        btn.addEventListener("click", function () {
          openPanel(btn.getAttribute("data-support-open"));
        });
      }
    );

    Array.prototype.forEach.call(
      document.querySelectorAll("[data-support-close]"),
      function (btn) {
        btn.addEventListener("click", function () {
          closeAll();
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
