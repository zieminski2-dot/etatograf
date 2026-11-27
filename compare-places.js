"use strict";

document.querySelectorAll("[data-county-comparison]").forEach(async (section) => {
  const form = section.querySelector("form");
  const controls = [form.elements.namedItem("left"), form.elements.namedItem("right")];
  const output = section.querySelector("[data-county-output]");
  const status = section.querySelector('[role="status"]');
  const headings = Array.from(output.querySelectorAll("[data-county-heading]"));
  const metrics = Array.from(output.querySelectorAll("tbody tr"));
  const currency = new Intl.NumberFormat("pl-PL", { style: "currency", currency: "PLN", useGrouping: "always" });

  try {
    const response = await fetch("/eksport/place-gminy.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    const counties = new Map(data.counties.map((row) => [row[0], row]));
    const columns = new Map(data.columns.map((name, index) => [name, index]));

    for (const select of controls) {
      const groups = new Map();
      for (const [code, name, region] of counties.values()) {
        if (!groups.has(region)) {
          const group = document.createElement("optgroup");
          group.label = data.voivodeships[region];
          select.append(group);
          groups.set(region, group);
        }
        groups.get(region).append(new Option(name, code));
      }
      select.value = select.dataset.default;
    }

    function updateComparison() {
      const records = controls.map((select) => counties.get(select.value));
      for (const [index, record] of records.entries()) {
        headings[index].textContent = record[1];
        for (const row of metrics) {
          const value = record[columns.get(row.dataset.measure)];
          row.cells[index + 1].textContent = Number.isFinite(value) ? currency.format(value) : "Brak danych";
        }
      }
      status.textContent = "Zaktualizowano porównanie.";
    }

    form.addEventListener("change", updateComparison);
    form.addEventListener("submit", (event) => event.preventDefault());
    updateComparison();
    form.hidden = false;
    output.hidden = false;
  } catch {
    status.textContent = "Nie udało się wczytać danych dla powiatów. Poniżej jest dostępne porównanie dla Poznania.";
  }
});
