// A second layout to try: the four extra sections as tabs at the side, one at a
// time, instead of a long list underneath. Only when the address ends in
// ?layout=tabs (or through tabs.html). The usual page is left as it is.

(function () {
  "use strict";

  if (new URLSearchParams(location.search).get("layout") !== "tabs") return;

  const TABS = [
    ["try", "Try a change"],
    ["m-matters", "What matters most"],
    ["m-even", "Break-even"],
    ["m-compare", "Compare options"],
    ["m-working", "Assumptions and working"],
  ];

  const dock = document.getElementById("dock");
  const main = document.createElement("div");
  main.id = "main";
  main.append(...dock.children);

  const rail = document.createElement("nav");
  rail.id = "rail";
  rail.setAttribute("aria-label", "Views");
  rail.innerHTML = TABS.map(([id, name]) => "<button type='button' data-v='" + id + "'>" + name + "</button>").join("");
  dock.append(rail, main);
  document.getElementById("stage").classList.add("side");

  function show(view) {
    dock.dataset.view = view === "try" ? "try" : "section";
    for (const button of rail.children) button.setAttribute("aria-pressed", button.dataset.v === view);
    for (const [id] of TABS.slice(1)) document.getElementById(id).open = id === view;
    dock.scrollTop = 0;
  }
  rail.onclick = (e) => {
    if (e.target.dataset.v) show(e.target.dataset.v);
  };
  show("try");
})();
