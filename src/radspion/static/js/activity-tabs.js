/**
 * Field Activity: switch the Recent Clearances / Recent Missions tabs.
 * Click or Left / Right arrow keys; the section's data-tab tells the CSS
 * where to open the panel's top edge under the selected tab.
 */
(function () {
  "use strict";

  var section = document.querySelector(".activity-feeds");
  if (!section) {
    return;
  }

  var tabs = Array.prototype.slice.call(section.querySelectorAll("[role='tab']"));

  function select(tab) {
    tabs.forEach(function (t) {
      var on = t === tab;
      t.setAttribute("aria-selected", String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
    });
    section.setAttribute("data-tab", tab.getAttribute("data-tab"));
  }

  tabs.forEach(function (tab, i) {
    tab.addEventListener("click", function () {
      select(tab);
    });
    tab.addEventListener("keydown", function (e) {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") {
        return;
      }
      var step = e.key === "ArrowRight" ? 1 : tabs.length - 1;
      var next = tabs[(i + step) % tabs.length];
      select(next);
      next.focus();
    });
  });
})();
