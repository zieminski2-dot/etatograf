"use strict";

document.querySelectorAll("[data-evidence-periods]").forEach((section) => {
  const form = section.querySelector("[data-evidence-period-filter]");
  const from = form.elements.namedItem("from");
  const to = form.elements.namedItem("to");
  const status = form.querySelector("[data-period-status]");
  const rows = Array.from(section.querySelectorAll("tbody tr"), (row) => ({
    row,
    month: row.querySelector("time").dateTime,
  }));

  function filterPeriods() {
    const start = from.value;
    const end = to.value;
    const invalid = start && end && start > end;
    let visible = 0;

    for (const { row, month } of rows) {
      const inRange = !invalid && (!start || month >= start) && (!end || month <= end);
      row.hidden = !inRange;
      if (inRange) visible += 1;
    }

    if (invalid) status.textContent = "Wybierz datę końcową równą lub późniejszą od daty początkowej.";
    else if (!visible) status.textContent = "Brak odczytów dla wybranego okresu.";
    else status.textContent = `Widoczne miesiące (${visible} z ${rows.length})`;
  }

  form.addEventListener("submit", (event) => event.preventDefault());
  form.addEventListener("change", filterPeriods);
  form.addEventListener("reset", () => setTimeout(filterPeriods, 0));
  filterPeriods();
  form.hidden = false;
});
