// Tabs along the top. The river stays where it is; only the panel beside it
// changes: the tools for trying a change, or one of the other four sections.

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

  // "Full screen" puts the river away and lists everything down one page.
  const corner = document.createElement("div");
  corner.id = "corner";
  corner.innerHTML = "<button type='button' id='full'></button>";
  dock.prepend(corner);
  const full = corner.firstChild;
  let current = "try";
  let whole = false;

  function show(view) {
    current = view;
    stage.dataset.view = whole ? "all" : view === "try" ? "try" : "section";
    stage.toggleAttribute("data-full", whole);
    for (const button of bar.children) button.setAttribute("aria-pressed", button.dataset.v === view);
    for (const [id] of TABS.slice(1)) {
      const section = document.getElementById(id);
      section.open = whole || id === view;
      section.firstElementChild.tabIndex = whole ? -1 : 0;
    }
    full.textContent = whole ? "✕ Close full screen" : "⛶ Full screen";
    dock.scrollTop = 0;
  }

  // On a phone the whole page scrolls, so bring the chosen view into sight.
  function reveal() {
    const narrow = matchMedia("(max-width: 819px)").matches;
    stage.scrollTop = narrow && !whole && current !== "try" ? dock.offsetTop - bar.offsetHeight : 0;
  }
  bar.onclick = (e) => {
    if (!e.target.dataset.v) return;
    show(e.target.dataset.v);
    reveal();
  };
  full.onclick = () => {
    whole = !whole;
    show(current);
    reveal();
    window.dispatchEvent(new Event("resize")); // the river measures itself again
  };
  show("try");
})();
