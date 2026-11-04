// Wiki search: filters the page list that is already in the HTML, so it works with no server.
(() => {
  const input = document.getElementById("wiki-search");
  if (!input) return;
  const cards = [...document.querySelectorAll("#wiki-all .card")];
  const groups = [...document.querySelectorAll("#wiki-all [data-group]")];
  const cats = document.getElementById("wiki-cats");
  const empty = document.querySelector(".search__empty");

  input.addEventListener("input", () => {
    const words = input.value.toLowerCase().replace(/_/g, " ").split(/\s+/).filter(Boolean);
    let shown = 0;
    cards.forEach((card) => {
      const hay = (card.dataset.search + " " + card.textContent.toLowerCase()).replace(/_/g, " ");
      const hit = words.every((w) => hay.includes(w));
      card.hidden = !hit;
      if (hit) shown++;
    });
    groups.forEach((g) => (g.hidden = !g.querySelector(".card:not([hidden])")));
    cats.hidden = words.length > 0;
    empty.hidden = shown > 0;
  });
})();
