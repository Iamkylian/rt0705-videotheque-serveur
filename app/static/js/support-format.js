(function () {
  function syncPair(pair) {
    var typeSelect = pair.querySelector("[data-support-type]");
    var formatSelect = pair.querySelector("[data-support-format]");
    if (!typeSelect || !formatSelect) {
      return;
    }

    var selectedType = typeSelect.value;
    var previous = formatSelect.value;
    var firstVisible = null;
    var keepPrevious = false;

    Array.prototype.forEach.call(formatSelect.options, function (option) {
      var optionType = option.getAttribute("data-type");
      var visible = optionType === selectedType;
      option.hidden = !visible;
      option.disabled = !visible;
      if (visible) {
        if (!firstVisible) {
          firstVisible = option;
        }
        if (option.value === previous) {
          keepPrevious = true;
        }
      }
    });

    if (keepPrevious) {
      formatSelect.value = previous;
    } else if (firstVisible) {
      formatSelect.value = firstVisible.value;
    }
  }

  function init() {
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-support-pair]"),
      function (pair) {
        var typeSelect = pair.querySelector("[data-support-type]");
        if (!typeSelect) {
          return;
        }
        syncPair(pair);
        typeSelect.addEventListener("change", function () {
          syncPair(pair);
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
