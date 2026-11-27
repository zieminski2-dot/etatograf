"use strict";

function normalizeEventQuery(value) {
  return value
    .toLocaleLowerCase("pl")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/ł/g, "l");
}

document.querySelectorAll("[data-event-filters]").forEach((form) => {
  const register = form.closest(".event-register");
  const rows = Array.from(register.querySelectorAll("tbody tr"));
  const status = form.querySelector('[role="status"]');
  const empty = register.querySelector("[data-event-empty]");
  const matchingFields = ["region", "sector", "stage", "kind"];
  let displayedOrder = "announced";
  const index = rows.map((row) => ({
    row,
    text: normalizeEventQuery(row.dataset.search + " " + row.textContent),
  }));

  function applyFilters() {
    const values = new FormData(form);
    const terms = normalizeEventQuery(values.get("query") || "").trim().split(/\s+/);
    const from = values.get("from");
    const to = values.get("to");
    const order = values.get("order") || "announced";
    if (order !== displayedOrder && rows.length) {
      const key = order === "updated" ? "date" : "announced";
      const body = rows[0].parentElement;
      [...rows].sort((a,b) => b.dataset[key].localeCompare(a.dataset[key])).forEach(row => body.append(row));
      displayedOrder = order;
    }
    let visible = 0;

    index.forEach(({ row, text }) => {
      const matches = terms.every((term) => text.includes(term))
        && matchingFields.every((name) => !values.get(name) || row.dataset[name] === values.get(name))
        && (!from || row.dataset.date >= from)
        && (!to || row.dataset.date <= to);
      row.hidden = !matches;
      if (matches) visible += 1;
    });

    empty.hidden = visible !== 0;
    status.textContent = `Widoczne zdarzenia: ${visible} z ${rows.length}`;
  }

  form.addEventListener("submit", (event) => event.preventDefault());
  form.addEventListener("input", applyFilters);
  form.addEventListener("reset", () => setTimeout(applyFilters, 0));
  applyFilters();
  form.hidden = false;
});
