"use strict";

document.querySelectorAll("[data-county-comparison]").forEach(async (section) => {
  const form = section.querySelector("form");
  const controls = [form.elements.namedItem("left"), form.elements.namedItem("right")];
  const output = section.querySelector("[data-county-output]");
  const status = section.querySelector('[role="status"]');
  const headings = Array.from(output.querySelectorAll("[data-county-heading]"));
  const metrics = Array.from(output.querySelectorAll("tbody tr"));
  const archive = window.EtatografWageHistory;
  const period = form.elements.namedItem("period");
  let version = 0;

  try {
    const response = await fetch("/eksport/place-gminy.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    const counties = new Map(data.counties.map((row) => [row[0], row]));
    const index = await archive.loadFile("index");
    for (const month of [...index.months].reverse()) {
      period.add(new Option(archive.monthName(month.period), month.period));
    }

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

    async function updateComparison() {
      const current = ++version;
      const records = controls.map(select => counties.get(select.value));
      const month = index.months.findIndex(entry => entry.period === period.value);
      output.hidden = true;
      status.textContent = "Wczytywanie porównania…";
      try {
        const regions = await Promise.all(records.map(row => archive.loadFile(row[0].slice(0, 2))));
        if (current !== version) return;
        for (const [side, row] of records.entries()) {
          headings[side].textContent = row[1];
          const values = regions[side][row[0]]?.[month];
          for (const metric of metrics) {
            const field = index.fields.indexOf(metric.dataset.measure);
            metric.cells[side + 1].textContent = archive.money(values?.[field]);
          }
        }
        output.querySelector("caption").textContent = "Miesięczne wynagrodzenie brutto · " + archive.monthName(period.value);
        output.querySelector("[data-county-source]").href = index.months[month].page;
        output.hidden = false;
        status.textContent = "";
      } catch {
        if (current === version) status.textContent = "Nie udało się wczytać danych dla wybranych powiatów.";
      }
    }

    form.addEventListener("change", updateComparison);
    form.addEventListener("submit", event => event.preventDefault());
    form.hidden = false;
    await updateComparison();
  } catch {
    status.textContent = "Nie udało się wczytać danych dla powiatów. Poniżej jest dostępne porównanie dla Poznania.";
  }
});
