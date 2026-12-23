"use strict";
// Tag filter for the catalogue: bar of tags on top, card tags clickable too; choice kept in #tag=.
// Runs after i18n.js, so its DOMContentLoaded and language-button handlers fire first.
document.addEventListener("DOMContentLoaded", () => {
  const bar = document.getElementById("tagbar");
  const cards = [...document.querySelectorAll(".card")];
  const keyOf = (el) => el.dataset.i18n || el.textContent.trim();
  const labels = new Map();
  const count = new Map();
  document.querySelectorAll(".card .tag").forEach((el) => {
    labels.set(keyOf(el), el);
    count.set(keyOf(el), (count.get(keyOf(el)) || 0) + 1);
  });
  const keys = [...labels.keys()].sort((a, b) => count.get(b) - count.get(a));
  let active = decodeURIComponent((location.hash.match(/^#tag=(.+)$/) || [])[1] || "");
  if (!labels.has(active)) active = "";

  const chip = (key, text) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "tag";
    b.textContent = text;
    b.setAttribute("aria-pressed", String(key === active));
    b.addEventListener("click", () => select(key === active ? "" : key));
    return b;
  };

  function render() {
    const name = document.createElement("span");
    name.className = "tagbar-label";
    name.textContent = t("tagFilterLabel");
    bar.setAttribute("aria-label", t("tagFilterLabel"));
    bar.replaceChildren(name, chip("", t("tagFilterAll")),
      ...keys.map((k) => chip(k, `${labels.get(k).textContent} (${count.get(k)})`)));
    cards.forEach((c) => {
      const tags = [...c.querySelectorAll(".tag")];
      c.hidden = active !== "" && !tags.some((el) => keyOf(el) === active);
      tags.forEach((el) => el.classList.toggle("tag--on", keyOf(el) === active));
    });
    document.querySelectorAll(".cards").forEach((grid) => {
      const empty = [...grid.children].every((c) => c.hidden);
      grid.hidden = empty;
      grid.previousElementSibling.hidden = empty;
    });
  }

  function select(key) {
    active = key;
    history.replaceState(null, "", key ? `#tag=${encodeURIComponent(key)}` : location.pathname + location.search);
    render();
  }

  document.querySelectorAll(".card .tag").forEach((el) => {
    el.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      select(keyOf(el) === active ? "" : keyOf(el));
      bar.scrollIntoView({ block: "nearest" });
    });
  });
  document.getElementById("langToggleBtn").addEventListener("click", render);
  render();
});
