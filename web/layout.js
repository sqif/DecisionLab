// Tabs along the top: "Try a change" shows the river and its tools; the other
// four show one section at a time, using the whole width, so nothing piles up
// into a long list.

(function () {
  "use strict";

  const TABS = [
    ["try", "Try a change"],
    ["m-matters", "What matters most"],
    ["m-even", "Break-even"],
    ["m-compare", "Compare options"],
    ["m-working", "Assumptions"],
  ];

  const stage = document.getElementById("stage");
  const dock = document.getElementById("dock");
  const bar = document.createElement("nav");
  bar.id = "views";
  bar.setAttribute("aria-label", "Views");
  bar.innerHTML = TABS.map(([id, name]) => "<button type='button' data-v='" + id + "'>" + name + "</button>").join("");
  stage.prepend(bar);

  function show(view) {
    stage.dataset.view = view === "try" ? "try" : "section";
    for (const button of bar.children) button.setAttribute("aria-pressed", button.dataset.v === view);
    for (const [id] of TABS.slice(1)) document.getElementById(id).open = id === view;
    dock.scrollTop = 0;
  }
  bar.onclick = (e) => {
    if (e.target.dataset.v) show(e.target.dataset.v);
  };
  show("try");
})();
